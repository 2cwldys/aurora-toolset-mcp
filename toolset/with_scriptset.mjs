// Somebody hangs scripts on a chest, keeps them as a set, and gives all of them to another chest with one choice, takes it back, and tries a name that is taken. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, begin } = atHand({ call, run, shot }, 'with_scriptset');
  const out = {};
  const field = (label) => `document.querySelector('.fields [data-label="${label}"]')`;
  /** Its page, with the tab of its scripts in front */
  const goes = async (key) => {
    await run(`document.querySelector('[data-key="${key}"]').click()`);
    await until(`document.querySelector('#tree [aria-selected=true]')?.dataset.key === '${key}' && [...document.querySelectorAll('.tabs button')].some((one) => one.textContent === 'Scripts')`);
    await calm();
    await run("[...document.querySelectorAll('.tabs button')].find((one) => one.textContent === 'Scripts').click()");
    await until(field('OnOpen'));
  };
  const types = async (label, words) => {
    await run(`const box = ${field(label)}; box.focus(); box.select()`);
    await call('Input.insertText', { text: words });
    await worked(async () => { for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key: 'Enter', windowsVirtualKeyCode: 13 }); });
  };
  const hang = () => run(`return ['OnOpen', 'OnClose', 'OnHeartbeat'].map((label) => document.querySelector('.fields [data-label="' + label + '"]').value)`);
  await begin(process.argv[5]);
  await run("document.querySelector('[data-key=\"in:hall/placeable\"]').click()");
  out.chests = await run("return [...document.querySelectorAll('#tree .row')].map((one) => one.dataset.key).filter((key) => key?.startsWith('thing:hall/placeable/'))");
  const [one, other] = out.chests;
  await goes(other);
  await types('OnHeartbeat', 'old_habit');
  out.before = await hang();
  await goes(one);
  out.none = await run(`return Boolean(${field('Script Set')})`); // nobody kept one so far
  await types('OnOpen', 'chest_opens');
  await types('OnClose', 'chest_shuts');
  await types('Keep Script Set', 'Cellar chests');
  out.kept = await run("return $('notice').textContent");
  await goes(other);
  out.offers = await run(`return [...${field('Script Set')}.options].map((one) => one.text)`);
  await worked(() => run(`const box = ${field('Script Set')}; box.value = JSON.stringify('Cellar chests'); box.dispatchEvent(new Event('change'))`));
  out.given = await hang();
  out.lacks = await run("return $('notice').textContent");
  await run(`${field('Script Set')}.scrollIntoView({ block: 'center' })`);
  await shot('with_scriptset_1');
  await worked(() => run("$('undo').click()"));
  await until(`${field('OnHeartbeat')}?.value === 'old_habit'`);
  out.back = await hang();
  await types('Keep Script Set', 'cellar chests');
  await until("$('notice').classList.contains('bad')");
  out.taken = await run("return $('notice').textContent");
  await press('Escape');
  return out;
});
