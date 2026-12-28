// Beside a script that hangs somewhere: one of the game is read and copied, one that nobody has written yet is begun, and a name that is taken writes nothing over. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const CHEST = 'thing:hall/placeable/0';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, begin } = atHand({ call, run, shot }, 'with_foreign');
  const out = {};
  const field = (label) => `document.querySelector('.fields [data-label="${label}"]')`;
  const beside = (label) => `${field(label)}.parentElement.querySelector('button')`;
  const scripts = async () => {
    await run(`document.querySelector('[data-key="${CHEST}"]').click()`);
    await until("[...document.querySelectorAll('.tabs button')].some((one) => one.textContent === 'Scripts')");
    await calm();
    await run("[...document.querySelectorAll('.tabs button')].find((one) => one.textContent === 'Scripts').click()");
    await until(field('OnOpen'));
  };
  const types = async (label, words) => {
    await run(`const box = ${field(label)}; box.focus(); box.select()`);
    await call('Input.insertText', { text: words });
    await worked(async () => { for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key: 'Enter', windowsVirtualKeyCode: 13 }); });
  };
  const answer = (words) => run(`[...document.querySelectorAll('#ask .answers button')].find((one) => one.innerText === '${words}').click()`);
  const asked = (words) => until(`$('ask').open && document.querySelector('#ask h2').innerText === '${words}'`);
  const stands = (label) => run(`return [${field(label)}.value, ${beside(label)}.innerText]`);
  await begin(process.argv[5]);
  await run("document.querySelector('[data-key=\"in:hall/placeable\"]').click()");
  await scripts();
  await types('OnOpen', 'nw_lid');
  out.button = (await stands('OnOpen'))[1];
  await run(`${beside('OnOpen')}.click()`);
  await asked('nw_lid');
  out.read = await run("return $('ask').innerText.replace(/\\n\\n+/g, '\\n')");
  await shot('with_foreign_1');
  await answer('Make my own copy');
  await asked('My own copy');
  out.offers = await run("return document.querySelector('#ask [name=name]').value");
  await answer('Make it');
  await until("document.documentElement.dataset.shown === 'script:my_lid.nss'");
  await calm();
  out.shown = await run('return document.documentElement.dataset.shown');
  out.copy = await run("return document.querySelector('#read textarea').value");
  await scripts();
  out.hangs = await stands('OnOpen');
  await types('OnClose', 'not_yet');
  await run(`${beside('OnClose')}.click()`);
  await asked('A new script');
  out.begins = await run("return document.querySelector('#ask [name=name]').value");
  await answer('Begin it');
  await until("document.documentElement.dataset.shown === 'script:not_yet.nss'");
  out.begun = await run('return document.documentElement.dataset.shown');
  await scripts();
  out.still = await stands('OnClose');
  await run(`${beside('OnLock')}.click()`);
  await asked('A new script');
  await run("document.querySelector('#ask [name=name]').value = 'Not_yet'");
  await answer('Begin it');
  await until("$('notice').classList.contains('bad')");
  out.taken = await run("return $('notice').textContent");
  return out;
});
