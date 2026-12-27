// Somebody works in the window of the toolset, in a real browser without a window: they open a module, find a chest, give it another name, take that back, look what is wrong, and hand it over.
// It tells what they saw, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  /** What never comes is said with what the page says itself */
  const until = async (what, seconds = 60) => {
    for (const end = Date.now() + seconds * 1000; Date.now() < end; await sleep(50)) if (await run(`return Boolean(${what})`)) return;
    await shot('by_hand_stuck');
    throw new Error(`never: ${what}. The page says: ${await run("return [$('work'), $('notice'), $('ask')].map((one) => one.innerText).join(' / ')")}`);
  };
  const press = async (key, more = {}) => { for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key, ...more }); };
  const calm = async () => { await sleep(50); await until("!$('work').classList.contains('busy')"); };
  const click = async (what) => { await run(`const one = ${what}; if (!one) throw new Error('it is not there'); one.click()`); await calm(); };
  const row = (words) => `[...document.querySelectorAll('#tree .row')].find((one) => one.innerText.includes('${words}'))`;
  const chosen = () => run(`const row = document.querySelector('#tree [aria-selected=true]'), [at, of] = [row, $('tree')].map((one) => one?.getBoundingClientRect());
    return row && { key: row.dataset.key, name: row.innerText.trim(), seen: at.top >= of.top - 1 && at.bottom <= of.bottom + 1 }`);
  const search = (words) => run(`$('search').value = '${words}'; $('search').dispatchEvent(new Event('input')); return [...document.querySelectorAll('#tree .row')].map((one) => one.innerText.trim().split(/\\s*\\n\\s*/))`);
  const steps = () => run("return ['undo', 'redo'].map((id) => $(id).disabled ? '' : $(id).title)");
  const asked = () => run("return $('ask').open ? $('ask').innerText.replace(/\\s*\\n\\s*/g, '\\n') : ''");
  const out = {};

  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  await call('Page.navigate', { url });
  await until("document.documentElement.dataset.ready");
  out.modules = await run("return [...document.querySelectorAll('#first .rows b')].map((one) => one.firstChild.textContent)");
  await click("[...document.querySelectorAll('#first .rows button')].find((one) => one.innerText.startsWith('yard'))");
  await until("document.documentElement.dataset.shown === 'area:hall'");
  await calm();
  out.begins = { chosen: await chosen(), steps: await steps(), wide: await run("return document.documentElement.scrollWidth <= innerWidth") };
  await shot('by_hand_1');

  out.hits = await search('chest');
  await click(row('Chest'));
  await until("document.querySelector('.fields [data-label=\"Name\"]')?.value === 'Chest'"); // else, on a busy computer, the name goes to the hall, whose fields are still there
  await search(''); // the row stays in sight among all the others
  out.found = await chosen();
  const write = async (label, words) => {
    await run(`const one = document.querySelector('.fields [data-label="${label}"]'); one.focus(); one.select()`);
    await call('Input.insertText', { text: words });
  };
  await write('Name', 'The iron chest');
  await press('Enter', { windowsVirtualKeyCode: 13 });
  await until("$('undo').title.includes('iron')");
  await calm();
  out.named = { chosen: await chosen(), steps: await steps(), held: await run("return document.activeElement?.dataset.label ?? ''") };
  await write('Name', 'The oak chest'); // and while that is written, they are at the next field already
  await write('Tag', 'OAK');
  await until("$('undo').title.includes('oak')");
  await calm();
  out.typing = { chosen: await chosen(), held: await run("return `${document.activeElement?.dataset.label}: ${document.activeElement?.value}`") };
  await press('Enter', { windowsVirtualKeyCode: 13 });
  await until("$('undo').title.includes('OAK')");
  await calm();
  await run("$('tree').focus()");
  for (const what of ['oak', 'iron']) {
    await press('z', { modifiers: 2, windowsVirtualKeyCode: 90 });
    await until(`$('undo').title.includes('${what}')`);
    await calm();
  }
  await press('z', { modifiers: 2, windowsVirtualKeyCode: 90 });
  await until("!$('redo').disabled");
  await calm();
  out.undone = { chosen: await chosen(), steps: await steps() };
  await press('y', { modifiers: 2, windowsVirtualKeyCode: 89 });
  await until("!$('undo').disabled");
  await calm();
  out.again = await chosen();

  await press('F9', { windowsVirtualKeyCode: 120 });
  await until("document.documentElement.dataset.checked");
  out.faults = await run("return [...$('faults').children].map((part) => [...part.children].map((one) => one.innerText.trim().replace(/\\s*\\n\\s*/g, ' | ')))");
  await click("[...document.querySelectorAll('#faults button')].find((one) => one.innerText.includes('is empty'))");
  out.led = await chosen();
  await shot('by_hand_2');

  await click("$('hand')");
  out.hand = await asked();
  await click("document.querySelector('#ask .first')");
  await until("$('ask').open && document.querySelector('#ask h2').textContent.startsWith('Into')");
  out.question = await asked();
  await click("document.querySelector('#ask .first')");
  await until("$('ask').open && document.querySelector('#ask h2').textContent.endsWith('has it')");
  out.done = await asked();
  await press('Escape', { windowsVirtualKeyCode: 27 });
  await until("!$('ask').open");
  return out;
});
