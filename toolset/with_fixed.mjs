// Somebody fixes a chest in place, can't drag it nor take it away any more, and lets it go again. In a real browser without a window, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, opens, mouse, begin, drawn } = atHand({ call, run, shot }, 'with_fixed');
  const out = {}, chest = 'thing:hall/placeable/0', row = `document.querySelector('#tree [data-key="${chest}"]')`;
  await begin(process.argv[5]);
  await run("document.querySelector('#tree [data-key=\"in:hall/placeable\"]').click()");
  const spot = () => run(`return import('./page/small.js').then(async ({ read }) => { const all = (await read('settings', '${chest}')).tabs.flatMap(({ fields }) => fields); return ['X', 'Y'].map((side) => all.find(({ label }) => label === side).now); })`);
  const notice = () => run("return $('notice').textContent");
  const menu = async (words) => {
    await calm();
    await run(`${row}.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, clientX: 200, clientY: 300 }))`);
    const button = `[...document.querySelectorAll('#can button')].find((one) => one.innerText.startsWith('${words}'))`;
    await until(button);
    if (words === 'Let it') await shot('with_fixed_menu');
    await worked(() => run(`${button}.click()`));
    await calm();
  };
  /** From where on the page the mouse has hold of the chest */
  const over = async () => {
    await run("document.activeElement?.blur()");
    await run("$('view').dispatchEvent(new KeyboardEvent('keydown', { key: 'f', bubbles: true }))");
    await until("!('flies' in document.documentElement.dataset)");
    await drawn();
    const [x, y] = await run("const { left, top, width, height } = $('view').getBoundingClientRect(); return [Math.round(left + width / 2), Math.round(top + height / 2)]");
    for (let far = 0; far < 120; far += 12) for (const [a, b] of [[0, far], [0, -far], [far, 0], [-far, 0]]) {
      await mouse('mouseMoved', [x + a, y + b]);
      await sleep(60);
      if (await run("return !$('name').hidden && $('name').textContent === 'Chest'")) return [x + a, y + b];
    }
    throw new Error("The chest isn't below the mouse");
  };
  const drag = async () => {
    const [x, y] = await over();
    await mouse('mousePressed', [x, y]);
    for (let n = 1; n <= 6; n += 1) await mouse('mouseMoved', [x + n * 15, y], { buttons: 1, button: 'left' });
    await mouse('mouseReleased', [x + 90, y]);
  };
  await opens(chest);
  out.begins = await spot();
  await menu('Fix it');
  out.listed = await run(`return ${row}.innerText.replace(/\\s+/g, ' ').trim()`);
  await drag();
  out.dragged = await notice();
  await calm();
  await run("$('notice').textContent = ''");
  await run("$('view').dispatchEvent(new KeyboardEvent('keydown', { key: ',', bubbles: true }))");
  out.turned = await notice();
  await run("$('notice').textContent = ''");
  await run("$('view').dispatchEvent(new KeyboardEvent('keydown', { key: 'Delete', bubbles: true }))");
  out.away = await notice();
  await sleep(300);
  await calm();
  out.stays = await spot();
  await menu('Let it');
  await worked(drag);
  await calm();
  out.moved = await spot();
  out.undo = await run("return $('undo').title");
  out.free = await run(`return ${row}.innerText.replace(/\\s+/g, ' ').trim()`);
  return out;
});
