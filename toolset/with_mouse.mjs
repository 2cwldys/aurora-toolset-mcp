// Somebody furnishes a hall with the mouse, in a real browser without a window: two chests out of the palette, one of them is moved, turned, put there once more and taken away, and all of it is undone.
// It tells what they saw, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot, go, says }) => {
  const until = async (what, seconds = 60) => {
    for (const end = Date.now() + seconds * 1000; Date.now() < end; await sleep(50)) if (await run(`return Boolean(${what})`)) return;
    await shot('with_mouse_stuck');
    throw new Error(`never: ${what}. The page says: ${await says('work', 'notice', 'hint', 'undo')}`);
  };
  const calm = async () => { await sleep(50); await until("!$('work').classList.contains('busy')"); };
  const press = async (key, more = {}) => { for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key, ...more }); };
  const mouse = (type, [x, y], more = {}) => call('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' && !more.buttons ? 'none' : 'left', clickCount: 1, ...more });
  const click = async (at) => { await mouse('mouseMoved', at); await mouse('mousePressed', at); await mouse('mouseReleased', at); };
  const chests = () => run("return [...document.querySelectorAll('#tree .row')].filter((one) => one.dataset.key?.startsWith('thing:hall/placeable/')).length");
  const field = (label) => run(`return document.querySelector('.fields [data-label="${label}"]')?.value`);
  const state = async () => ({ undo: await run("return $('undo').disabled ? '' : $('undo').title"), chests: await chests(), at: await run("return document.querySelector('#tree [aria-selected=true]')?.dataset.key"),
    hint: await run("return $('hint').hidden ? '' : $('hint').innerText"), does: await run("return $('does').checkVisibility() ? [...$('does').children].filter((one) => one.checkVisibility()).map((one) => one.innerText) : []") });
  const stepped = async (words) => { await until(`$('undo').title.includes('${words}')`); await calm(); };
  const out = {};

  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  await go(url);
  await until("document.documentElement?.dataset.ready");
  await run("[...document.querySelectorAll('#first .rows button')].find((one) => one.innerText.startsWith('yard')).click()");
  await until("document.documentElement?.dataset.shown === 'area:hall'");
  await calm();
  await run("document.querySelector('[data-key=\"in:hall/placeable\"]').click()");
  out.begins = await state();

  await press('p');
  await until("document.querySelector('#palette .row')");
  await calm();
  out.kinds = await run("return [...document.querySelectorAll('#palette .row')].map((one) => one.querySelector('span:not(.fold)').innerText)");
  await run("$('search').value = 'chest'; $('search').dispatchEvent(new Event('input'))");
  await until(`document.querySelector('#palette .row[data-key="put:placeable/plc_chest1"] .small')`);
  out.picture = await run(`const { width, height, className } = document.querySelector('#palette .small');
    const dots = document.querySelector('#palette .small').getContext('2d').getImageData(0, 0, width, height).data;
    const full = [...dots.keys()].filter((n) => n % 4 === 3 && dots[n] > 200);
    const edge = full.filter((n) => { const [x, y] = [((n - 3) / 4) % width, Math.floor((n - 3) / 4 / width)]; return !x || !y || x === width - 1 || y === height - 1; });
    return { filled: full.length / width / height, edge: edge.length, bright: Math.max(...full.map((n) => dots[n - 3])) };`);
  out.told = await run(`const { Tree } = await import('./page/tree.js');
    const place = document.createElement('div');
    const barrel = (code, title = 'Barrel') => ({ key: 'put:placeable/' + code, title, code, icon: 'placeable', where: 'Containers' });
    const tree = new Tree(place, () => {});
    tree.fill([barrel('plc_barrel'), barrel('tm_barrel_2'), barrel('plc_keg', 'Keg')]);
    tree.search('e');
    return [...place.querySelectorAll('.row')].map((row) => [...row.children].map((one) => one.textContent).filter(Boolean).join(' '));`);
  await run("document.querySelector('#palette .row[data-key=\"put:placeable/plc_chest1\"]').click()");
  await until("document.documentElement?.dataset.inhand");
  const [left, top, wide, high] = await run("const at = $('view').getBoundingClientRect(); return [at.left, at.top, at.width, at.height]");
  const at = (x, y) => [Math.round(left + wide * x), Math.round(top + high * y)];
  await mouse('mouseMoved', at(0.05, 0.8));
  await sleep(200);
  out.nowhere = await run("return $('name').innerText");
  await mouse('mouseMoved', at(0.33, 0.6));
  await sleep(300);
  out.held = await state();
  out.marked = await run("return document.querySelector('#palette [aria-selected=true]')?.dataset.key");
  await shot('with_mouse_1');
  await click(at(0.33, 0.6)); // two of them, as quickly as one can click
  await click(at(0.42, 0.55));
  await until(`document.querySelectorAll('#tree [data-key^="thing:hall/placeable/"]').length === ${out.begins.chests + 2}`);
  await calm();
  await press('Escape');
  await run("document.querySelector('[data-side=tree]').click()");
  out.put = await state();
  await until("[...document.querySelectorAll('#right .tabs button')].some((one) => one.innerText === 'Location')");
  await run("[...document.querySelectorAll('#right .tabs button')].find((one) => one.innerText === 'Location').click()"); // where it stands is on this page, and it stays open
  out.stood = [await field('X'), await field('Y')];

  await mouse('mouseMoved', at(0.42, 0.55));
  await mouse('mousePressed', at(0.42, 0.55));
  for (let n = 1; n <= 8; n += 1) await mouse('mouseMoved', at(0.42 - n * 0.01, 0.55 - n * 0.005), { buttons: 1, button: 'left' });
  await shot('with_mouse_2');
  await mouse('mouseReleased', at(0.34, 0.51));
  await stepped('moved to');
  out.moved = await state();
  out.stands = [await field('X'), await field('Y')];

  out.faced = await field('Facing');
  for (let n = 0; n < 3; n += 1) await press(',');
  await stepped('turned to');
  out.turned = await state();
  out.faces = await field('Facing');

  await press('d', { modifiers: 2, windowsVirtualKeyCode: 68 });
  await until("document.documentElement?.dataset.inhand");
  await click(at(0.4, 0.62));
  await stepped('Another');
  await press('Escape');
  out.copied = await state();
  out.like = await field('Facing');
  await press('Delete', { windowsVirtualKeyCode: 46 });
  await stepped('taken away');
  out.away = await state();
  await shot('with_mouse_3');

  for (let n = 0; n < 6; n += 1) await press('z', { modifiers: 2, windowsVirtualKeyCode: 90 });
  await until("$('undo').disabled && $('redo').title");
  await calm();
  out.undone = await state();

  await run("document.querySelector('#tree .add').click()"); // a new area, with one of the two tilesets that this pretend game has
  await until("$('ask').open");
  out.asked = await run("return [[...$('ask').querySelectorAll('label > span')].map((one) => one.innerText), [...$('ask').querySelectorAll('optgroup')].map((one) => one.children.length > 0)]");
  await run(`const { name, tileset, width, height } = $('ask').querySelector('form').elements;
    Object.assign(name, { value: 'Green' }); Object.assign(tileset, { value: 'tkeep' }); Object.assign(width, { value: 4 }); Object.assign(height, { value: 3 });`);
  await shot('with_mouse_4');
  await run("$('ask').querySelector('.first').click()");
  await until("document.documentElement?.dataset.shown === 'area:green'");
  await calm();
  out.area = { ...await state(), said: await run("return $('said').innerText") };
  await press('z', { modifiers: 2, windowsVirtualKeyCode: 90 });
  await until("$('undo').disabled && !document.querySelector('#tree [data-key=\"area:green\"]')");
  await calm();
  out.unmade = await state();
  return out;
});
