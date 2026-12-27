// Somebody chooses two things, moves, turns and copies them together, takes the new ones away and undoes it all. Then a frame. In a real browser without a window: it tells what they saw, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, begin } = atHand({ call, run, shot }, 'with_many');
  const mouse = (type, [x, y], more = {}) => call('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' && !more.buttons ? 'none' : 'left', clickCount: 1, ...more });
  const press = async (key, more = {}) => { for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key, ...more }); };
  const drag = async (from, to, more = {}) => {
    await mouse('mouseMoved', from);
    await mouse('mousePressed', from, more);
    for (let n = 1; n <= 8; n += 1) await mouse('mouseMoved', from.map((one, k) => Math.round(one + ((to[k] - one) * n) / 8)), { buttons: 1, button: 'left', ...more });
    if (more.shot) await shot(more.shot);
    await mouse('mouseReleased', to, more);
  };
  const where = (key) => run(`return import('./page/small.js').then(async ({ read }) => { const got = (await read('settings', '${key}')).tabs.flatMap(({ fields }) => fields); return ['X', 'Y', 'Facing'].map((name) => Number(got.find((one) => (one.name ?? one.label) === name)?.now)); })`);
  const keys = () => run("return [...document.querySelectorAll('#tree [data-key^=\"thing:hall/placeable/\"]')].map((one) => one.dataset.key)");
  const state = async () => {
    const those = await keys(), all = [];
    for (const key of those) all.push(await where(key));
    return { many: those.length, at: all.map((one) => one.slice(0, 2)), undo: await run("return $('undo').disabled ? '' : $('undo').title"), chosen: await run("return [...document.querySelectorAll('#tree [aria-selected=true]')].map((one) => one.dataset.key)"),
      head: await run("return document.querySelector('#right header')?.innerText.replace(/\\s+/g, ' ')"), does: await run("return $('does').checkVisibility() ? [...$('does').children].filter((one) => one.checkVisibility()).map((one) => one.innerText) : []") };
  };
  const row = (key, more = '') => run(`document.querySelector('#tree [data-key="${key}"]').dispatchEvent(new MouseEvent('click', { bubbles: true${more} }))`);
  const stepped = async (words) => { await until(`$('undo').title.includes('${words}')`); await calm(); };
  const [one, two] = ['thing:hall/placeable/0', 'thing:hall/placeable/1'];
  const out = {};
  await begin(process.argv[5]);
  await run("document.querySelector('#tree [data-key=\"in:hall/placeable\"]').click()");
  out.begins = await state();
  await row(one);
  await calm();
  await row(two, ', ctrlKey: true');
  await until("document.querySelector('#right .many')");
  await calm();
  await press('Home');
  await sleep(400);
  out.two = await state();
  await shot('with_many_1');
  /** Where on the page the mouse is over a thing that is called so */
  const seen = async (name) => {
    for (let y = 350; y < 460; y += 5) for (let x = 540; x < 720; x += 7) {
      await mouse('mouseMoved', [x, y]);
      if (await run(`return new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(() => done(!$('name').hidden && $('name').textContent === ${JSON.stringify(name)}))))`)) return [x, y];
    }
    throw new Error(`${name} is nowhere to be seen`);
  };
  out.named = await run("return [...document.querySelectorAll('#right .many b')].map((one) => one.innerText)");
  const at = await seen(out.named[0]);
  await drag(at, [at[0] - 60, at[1] + 40], { shot: 'with_many_2' });
  await stepped('moved');
  out.moved = await state();
  const faces = async () => [(await where(one))[2], (await where(two))[2]];
  out.faces = [await faces()];
  for (let n = 0; n < 12; n += 1) await press(',');
  await stepped('turned by 180');
  out.turned = await state();
  out.faces.push(await faces());

  await press('d', { modifiers: 2, windowsVirtualKeyCode: 68 });
  await until("document.documentElement?.dataset.inhand === 'thing:many'");
  const free = [480, 420];
  await mouse('mouseMoved', free);
  await sleep(200);
  await shot('with_many_3');
  await mouse('mousePressed', free);
  await mouse('mouseReleased', free);
  await stepped('Another');
  await press('Escape');
  out.copied = await state();
  await press('Delete');
  await stepped('taken away');
  out.away = await state();
  for (let n = 0; n < 4; n += 1) { const before = await run("return $('undo').title"); await run("$('undo').click()"); await until(`$('undo').title !== ${JSON.stringify(before)} || $('undo').disabled`); await calm(); }
  out.back = await state();

  await drag([420, 330], [740, 470], { modifiers: 8, shot: 'with_many_4' });
  await until("document.querySelector('#right .many')");
  await calm();
  const named = () => run("return [...document.querySelectorAll('#right .many b')].map((one) => one.innerText)");
  out.framed = await named();
  await shot('with_many_5');
  await press('.');
  await stepped('turned by 345');
  out.mixed = { undo: await run("return $('undo').title"), chosen: await named(), said: await run("return $('notice').classList.contains('on') ? $('notice').innerText : ''") };
  await run("$('undo').click()");
  await until("$('undo').disabled");
  await calm();
  await press('Escape');
  await until("!document.querySelector('#right .many')");
  await calm();
  out.freed = await state();
  await press('a', { modifiers: 2, windowsVirtualKeyCode: 65 });
  await until("document.querySelector('#right .many')");
  await calm();
  out.all = await named();
  out.everything = await run("return import('./page/small.js').then(({ read }) => read('module')).then(({ areas }) => areas.find(({ code }) => code === 'hall').things.length)");
  return out;
});
