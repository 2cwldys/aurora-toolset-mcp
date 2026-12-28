// Somebody draws a trigger and an encounter on the ground of a hall, corner by corner, in a real browser without a window. What can't be is said at once, the encounter gets another outline and other spots, the
// trigger is copied, and all of it is undone. It tells what they saw, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, mouse, begin } = atHand({ call, run, shot }, 'with_corners');
  const says = () => run("return $('name').hidden ? '' : $('name').innerText");
  const hint = () => run("return $('hint').hidden ? '' : $('hint').innerText");
  const lies = () => run("const { read } = await import('./page/small.js'); return (await read('look', 'area:hall')).marks.filter(({ kind }) => ['trigger', 'encounter'].includes(kind)).map(({ kind, name, round, spots }) => ({ kind, name, round, spots }))");
  const state = async () => ({ lies: await lies(), undo: await run("return $('undo').disabled ? '' : $('undo').title"), told: await run("return $('notice').classList.contains('on') ? $('notice').innerText : ''"),
    held: await run("return document.documentElement.dataset.held ?? ''"), title: await run("return document.querySelector('#right h2')?.innerText ?? ''") });
  const out = {};

  await begin(url);
  out.first = await state();
  const asked = (key) => run(`return performance.getEntriesByType('resource').filter((one) => one.name.includes('/read/ready/${encodeURIComponent(key)}')).length`);
  await until("document.documentElement.dataset.ahead === 'area:hall'"); // nobody does anything, so what the first change needs is got ready
  out.ahead = { hall: await asked('area:hall') };
  await press('p');
  await until("document.querySelector('#palette .row')");
  await calm();
  const take = async (words, key) => {
    await run(`$('search').value = '${words}'; $('search').dispatchEvent(new Event('input'))`);
    await run(`document.querySelector('#palette [data-key="${key}"]').click()`);
    await until(`document.documentElement.dataset.inhand === '${key}'`);
  };
  const [left, top, wide, high] = await run("const at = $('view').getBoundingClientRect(); return [at.left, at.top, at.width, at.height]");
  const at = (u, v) => [Math.round(left + wide * u), Math.round(top + high * v)];
  /** A click there -> [x, y] that stood at the mouse */
  const click = async (spot) => {
    await mouse('mouseMoved', spot);
    const words = await says();
    await mouse('mousePressed', spot);
    await mouse('mouseReleased', spot);
    return (words.match(/-?\d+\.\d/g) ?? [NaN]).map(Number); // "Corner 3: 12.4, 8.1"
  };
  const slowly = async (some) => { const spots = []; for (const spot of some) spots.push(await click(spot)); return spots; };
  const [a, b, c, d] = [at(0.28, 0.45), at(0.5, 0.45), at(0.46, 0.58), at(0.3, 0.6)]; // on the floor of the hall, as the camera sees it at first

  await take('generic', 'put:trigger/newgeneric');
  out.hint = await hint();
  out.corners = await slowly([a, b, c, d]);
  await press('Backspace');
  await mouse('mouseMoved', d);
  out.back = await says();
  await click(d);
  await mouse('mouseMoved', a);
  out.close = await says();
  await shot('with_corners_trigger');
  await worked(() => click(a));
  out.trigger = await state();

  await run("performance.clearResourceTimings(); document.querySelector('#right').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))"); // somebody holds a button down and turns the picture
  await take('wolves', 'put:encounter/nw_wolves');
  await sleep(1500);
  out.ahead.held = await asked('encounter:nw_wolves');
  await run("document.querySelector('#right').dispatchEvent(new PointerEvent('pointerup', { bubbles: true }))");
  await until("document.documentElement.dataset.ahead === 'area:hall encounter:nw_wolves'");
  Object.assign(out.ahead, { wolves: await asked('encounter:nw_wolves'), again: await asked('area:hall') });
  await run("window.programs = 0; const { linkProgram } = WebGL2RenderingContext.prototype; WebGL2RenderingContext.prototype.linkProgram = function (...those) { window.programs += 1; return linkProgram.apply(this, those); }"); // each costs the graphics card a tenth of a second
  await slowly([a, c, b]);
  await mouse('mouseMoved', d);
  out.crosses = await says();
  await click(d);
  await press('Enter');
  out.wrong = await state();
  await press('Escape');
  out.empty = await state();
  await slowly([a, b, c]);
  await press('Enter');
  out.asks = await hint();
  out.come = await click(at(0.32, 0.63));
  await shot('with_corners_encounter');
  await worked(() => press('Enter'));
  out.encounter = await state();
  out.ahead.programs = await run('await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))); return window.programs');
  await press('Escape');
  out.free = await state();

  const anew = async () => { await run("document.querySelector('#does [data-does=anew]').click()"); await until("document.documentElement.dataset.held"); };
  await anew();
  await press('Enter');
  out.other = await click(at(0.42, 0.6));
  await worked(() => press('Enter'));
  out.spots = await state();
  await anew();
  await slowly([a, b]);
  await mouse('mouseMoved', d);
  await mouse('mousePressed', d);
  await mouse('mouseReleased', d);
  await mouse('mousePressed', d, { clickCount: 2 });
  await mouse('mouseReleased', d, { clickCount: 2 });
  await until("$('hint').innerText.startsWith('Now click')");
  await worked(() => press('Enter'));
  out.shape = await state();

  await run("document.querySelector('#signs button[title^=\"Trigger: New Generic\"]').click()");
  await until("document.querySelector('#right h2')?.innerText.includes('Generic')");
  await calm();
  await run("document.querySelector('#does [data-does=copy]').click()");
  await until('document.documentElement.dataset.inhand');
  await worked(() => click(at(0.32, 0.63)));
  out.copied = await state();
  await press('Escape');
  for (let n = 0; n < 5; n += 1) await worked(() => run("$('undo').click()"));
  out.undone = await state();
  return out;
});
