// Somebody raises a chest with Alt and the mouse, lets it down again, and does the same with buttons and keys, also for two at once. In a real browser without a window, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const ALT = 1; // what the browser calls it

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, opens, mouse, begin, drawn } = atHand({ call, run, shot }, 'with_heights');
  const out = {};
  await begin(process.argv[5]);
  const high = (key) => run(`return import('./page/small.js').then(async ({ read }) => (await read('settings', '${key}')).tabs.flatMap(({ fields }) => fields).find(({ label }) => label === 'Z').now)`);
  const undo = () => run("return $('undo').title");
  await run("document.querySelector('#tree [data-key=\"in:hall/placeable\"]').click()");
  const [one, two, ada] = ['thing:hall/placeable/0', 'thing:hall/placeable/1', 'thing:hall/creature/0'];
  /** Where on the page the mouse is over what is chosen, and nothing else is before it */
  const over = async (name = 'Chest') => {
    await run("document.activeElement?.blur()");
    await run("$('view').dispatchEvent(new KeyboardEvent('keydown', { key: 'f', bubbles: true }))");
    await until("!('flies' in document.documentElement.dataset)");
    await drawn();
    const [x, y] = await run("const { left, top, width, height } = $('view').getBoundingClientRect(); return [Math.round(left + width / 2), Math.round(top + height / 2)]");
    for (let far = 0; far < 120; far += 12) for (const [a, b] of [[0, far], [0, -far], [far, 0], [-far, 0]]) {
      await mouse('mouseMoved', [x + a, y + b]);
      await sleep(60);
      if (await run(`return !$('name').hidden && $('name').textContent === '${name}'`)) return [x + a, y + b];
    }
    await shot('with_heights_stuck');
    throw new Error(`${name} isn't below the mouse`);
  };
  const drag = async ([x, y], up, more = {}) => {
    await mouse('mousePressed', [x, y], { modifiers: ALT });
    for (let n = 1; n <= 6; n += 1) await mouse('mouseMoved', [x, Math.round(y - (up * n) / 6)], { buttons: 1, button: 'left', modifiers: ALT });
    if (more.shot) await shot(more.shot);
    const words = await run("return $('name').hidden ? '' : $('name').textContent");
    await mouse('mouseReleased', [x, y - up], { modifiers: ALT });
    return words;
  };
  await opens(one);
  out.first = await high(one);
  out.buttons = await run("return [...$('does').children].filter((button) => button.checkVisibility()).map((button) => button.innerText)");
  const at = await over();
  await worked(async () => { out.says = await drag(at, 60, { shot: 'with_heights_up' }); });
  Object.assign(out, { up: await high(one), undo: await undo() });
  const press = (name, times) => run(`for (let n = 0; n < ${times}; n += 1) $('does').querySelector('[data-does=${name}]').click()`);
  await worked(() => press('higher', 3));
  out.pressed = await high(one);
  await worked(async () => { for (let n = 0; n < 2; n += 1) for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key: 'PageDown', code: 'PageDown', modifiers: ALT }); });
  out.keys = await high(one);
  const again = await over();
  const pixel = 60 / out.up; // about so many for a meter, and near the ground it settles by itself
  await worked(async () => { out.down = await drag(again, -Math.round(pixel * out.keys)); });
  out.ground = await high(one);
  out.settled = await undo();
  await run(`document.querySelector('#tree [data-key="${two}"]').dispatchEvent(new MouseEvent('click', { bubbles: true, ctrlKey: true }))`);
  await until("document.querySelector('#right .many')");
  await calm();
  const was = await high(two);
  await worked(() => press('higher', 5));
  Object.assign(out, { both: [await high(one), await high(two) - was], together: await undo() });
  await run("document.querySelector('#tree [data-key=\"in:hall/creature\"]').click()");
  await opens(ada);
  out.hers = await run("return [...$('does').children].filter((button) => button.checkVisibility()).map((button) => button.innerText)");
  await drag(await over('Ada'), 40);
  out.said = await run("return $('notice').textContent");
  return out;
});
