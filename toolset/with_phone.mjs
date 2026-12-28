// Somebody builds in the window with their fingers, on a screen as narrow as a phone, in a real browser without a window: the tree, the picture and the settings one after the other, a chest, a pool, stairs and a
// trigger, two fingers that turn the picture, and all of it is undone. On each page every button is measured. In the end the same window is wide. It tells what they saw, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand, withFingers } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, begin, screen } = atHand({ call, run, shot }, 'with_phone');
  const { fingers, touch, tap, part, pages, measured, to } = withFingers({ call, run, shot }, { until, calm }, 'with_phone');
  const line = (from, to, n) => from.map((one, k) => Math.round(one + ((to[k] - one) * n) / 8));
  /** Each finger goes from here to there. before: what is done while they are still down */
  const swipe = async (ways, before) => {
    for (let n = 1; n <= ways.length; n += 1) await fingers('touchStart', ...ways.slice(0, n).map(([from]) => from));
    for (let n = 1; n <= 8; n += 1) await fingers('touchMove', ...ways.map(([from, to]) => line(from, to, n)));
    await before?.();
    await fingers('touchEnd');
    await sleep(700); // the picture glides on for a moment
  };
  const undo = () => run("return $('undo').disabled ? '' : $('undo').title");
  const state = async () => ({ part: await part(), undo: await undo(), hint: await run("return $('hint').hidden ? '' : $('hint').innerText"), there: await run("return $('there').hidden ? '' : $('there').innerText"),
    buttons: await run("return [...$('fingers').querySelectorAll('button')].filter((one) => one.checkVisibility()).map((one) => one.innerText)"), ready: await run("return !$('fingers').querySelector('[data-does=put]').disabled") });
  const out = { pages };

  await begin(url, true);
  await measured('area');
  await tap('#all');
  await until("document.querySelector('#first .rows button')");
  await measured('first');
  await run("[...document.querySelectorAll('#first .rows button')].find((one) => one.innerText.startsWith('yard')).dataset.yard = ''");
  await tap('[data-yard]');
  await until("document.documentElement.dataset.shown === 'area:hall' && !$('desk').hidden");
  await calm();
  out.signs = await run(`const missed = []; // a sign is small and met all the same, 18 pixels beside its middle
    for (const one of document.querySelectorAll('#signs button')) {
      const { left, top, width, height } = one.getBoundingClientRect(), [x, y] = [left + width / 2 + 18, top + height / 2];
      if (one.checkVisibility() && x > 20 && x < innerWidth - 4 && !document.elementFromPoint(x, y)?.closest('#signs button, #tools, #does, #parts')) missed.push(one.title);
    }
    return missed;`);

  await to('left');
  await measured('tree');
  const rows = () => run("return document.querySelectorAll('#tree .row').length");
  const all = await rows();
  await tap('#tree [data-key="area:hall"] .fold');
  const fewer = await rows();
  await tap('#tree [data-key="area:hall"] .fold');
  out.folded = { part: await part(), fewer: fewer < all, again: await rows() === all };
  await tap('#tree [data-key="in:hall/placeable"]');
  await tap('#tree [data-key="thing:hall/placeable/0"]');
  await until("document.body.dataset.part === 'middle' && document.querySelector('#right h2')?.textContent");
  await calm();
  out.thing = { part: await part(), title: await run("return document.querySelector('#right h2').textContent"), names: await run("return [...document.querySelectorAll('#parts i')].map((one) => one.textContent)") };
  await measured('chosen');
  await to('right');
  await measured('settings');
  // The tabs Raw and Used are read by themselves, a moment later than the others
  for (let n = 1; n < await run("return document.querySelectorAll('#right .tabs button').length"); n += 1) { await tap(`#right .tabs button:nth-child(${n + 1})`); await until("document.querySelector({ Raw: '#right .raws summary', Used: '#right .used' }[document.querySelector('#right .tabs [aria-selected=true]').innerText] ?? '#right')"); await measured(`settings_${n}`); }
  await to('left');
  await tap('#tree [data-key=module]');
  await until("document.body.dataset.part === 'right'");
  out.module = await part();
  await measured('module');
  for (const kind of ['talk', 'script', 'quest']) {
    await to('left');
    if (!await run(`return Boolean(document.querySelector('#tree [data-key^="${kind}:"]'))`)) await tap(`#tree [data-key=${kind}s] .fold`);
    if (!await run(`return Boolean(document.querySelector('#tree [data-key^="${kind}:"]'))`)) continue; // this module has none
    await tap(`#tree [data-key^="${kind}:"]`);
    await until("document.body.dataset.part === 'middle'");
    await measured(kind);
  }
  await to('left');
  await tap('#tree [data-key="area:hall"] > span:last-of-type');
  await until("document.documentElement.dataset.shown === 'area:hall'");
  await calm();

  /** Takes it from the palette into the hand */
  const take = async (words, key) => {
    await to('left');
    if (await run("return $('palette').hidden")) await tap('[data-side=palette]');
    await until("document.querySelector('#palette .row')");
    await calm();
    await run(`$('search').value = '${words}'; $('search').dispatchEvent(new Event('input'))`);
    if (!pages.palette) await measured('palette');
    await tap(`#palette [data-key^="${key}"]`);
    await until('document.documentElement.dataset.inhand');
    await calm();
  };
  const [left, top, wide, high] = await run("const at = $('view').getBoundingClientRect(); return [at.left, at.top, at.width, at.height]");
  const at = (u, v) => [Math.round(left + wide * u), Math.round(top + high * v)];
  /** What of the ground lies there -> [x, y] in meters */
  const ground = async (spot) => { await touch(spot); return (await run("return $('there').innerText")).match(/-?\d+\.\d/g)?.map(Number) ?? [NaN, NaN]; };
  /** How far and in which direction the ground goes from one spot of the screen to the other */
  const seen = async () => {
    const [[a, b], [c, d]] = [await ground(at(0.38, 0.5)), await ground(at(0.62, 0.5))];
    return { at: [a, b], far: Math.hypot(c - a, d - b), way: (Math.atan2(d - b, c - a) * 180) / Math.PI };
  };

  await take('chest', 'put:placeable/plc_chest1');
  out.held = await state();
  const before = await seen();
  out.shown = await state();
  await shot('with_phone_ghost');
  await swipe([[at(0.4, 0.45), at(0.42, 0.4)], [at(0.6, 0.5), at(0.82, 0.56)]]);
  const near = await seen();
  out.pinched = [Math.abs(((near.way - before.way + 540) % 360) - 180), before.far / near.far];
  await swipe([[at(0.5, 0.5), at(0.62, 0.5)]]);
  const there = await seen();
  out.went = [near.far / there.far, Math.hypot(there.at[0] - near.at[0], there.at[1] - near.at[1]) / near.far]; // the finger went half as far as the two spots are apart
  out.looked = await undo();
  const spot = at(0.5, 0.5);
  await touch(spot);
  await tap('#fingers [data-does=right]');
  await worked(() => tap('#fingers [data-does=put]'));
  out.put = await state();
  await tap('#fingers [data-does=stop]');

  const place = () => run("const { read } = await import('./page/small.js'); const { tabs } = await read('settings', document.querySelector('#tree [aria-selected=true]').dataset.key); return tabs.flatMap(({ fields }) => fields).filter(({ name, label }) => ['X', 'Y'].includes(name ?? label)).map(({ now }) => now)");
  await worked(() => swipe([[spot, at(0.42, 0.54)]], () => shot('with_phone_moves')));
  out.moved = await undo();
  const was = await place();
  await fingers('touchStart', at(0.42, 0.54));
  for (let n = 1; n <= 4; n += 1) await fingers('touchMove', line(at(0.42, 0.54), at(0.5, 0.6), n));
  await fingers('touchStart', at(0.46, 0.57), at(0.7, 0.4));
  await fingers('touchMove', at(0.46, 0.6), at(0.72, 0.44));
  await fingers('touchEnd');
  await sleep(700);
  await calm();
  out.second = { undo: await undo(), was, at: await place() };
  await tap('#home');
  await sleep(700);

  const chests = () => run("const { read } = await import('./page/small.js'); return (await read('module')).areas.find(({ code }) => code === 'hall').things.filter(([kind]) => kind === 'placeable').length");
  const had = await chests();
  await take('chest', 'put:placeable/plc_chest1');
  await tap('#fingers [data-does=whole]');
  await fingers('touchStart', at(0.3, 0.52));
  for (let n = 1; n <= 4; n += 1) await fingers('touchMove', line(at(0.3, 0.52), at(0.6, 0.48), n));
  await fingers('touchStart', at(0.45, 0.5), at(0.7, 0.4));
  await fingers('touchEnd');
  await sleep(700);
  await calm();
  out.strewn = { second: await chests() - had };
  await tap('#home'); // two fingers have turned it
  await sleep(700);
  await touch(at(0.4, 0.5));
  await sleep(300);
  out.strewn.tap = { more: await chests() - had, ...await state() };
  await worked(() => swipe([[at(0.3, 0.52), at(0.6, 0.47)]], async () => { out.strewn.said = await run("await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))); return $('there').innerText"); await shot('with_phone_strewn'); }));
  Object.assign(out.strewn, { many: await chests() - had, undo: await undo(), there: (await state()).there });
  await worked(() => tap('#undo'));
  await tap('#fingers [data-does=stop]');

  await take('water', 'put:ground/');
  out.brush = await state();
  await fingers('touchStart', at(0.4, 0.5));
  await fingers('touchMove', at(0.45, 0.52));
  await fingers('touchStart', at(0.45, 0.52), at(0.7, 0.4));
  await fingers('touchEnd');
  await sleep(700);
  await calm();
  out.unpainted = await undo();
  await tap('#fingers [data-does=whole]');
  await worked(() => swipe([[at(0.42, 0.5), at(0.56, 0.56)]], () => shot('with_phone_paints')));
  out.pool = await undo();
  await tap('#fingers [data-does=stop]');

  await take('stairs', 'put:ground/building/');
  for (const [u, v] of [0.3, 0.4, 0.5, 0.6, 0.7].flatMap((v) => [0.2, 0.35, 0.5, 0.65, 0.8].map((u) => [u, v]))) { // the first spot with room for it
    await touch(at(u, v));
    if (await run("return /: tile \\d+, \\d+$/.test($('there').innerText)")) break;
  }
  out.stairs = { there: (await state()).there };
  await shot('with_phone_building');
  await worked(() => tap('#fingers [data-does=put]'));
  out.stairs.undo = await undo();
  await tap('#fingers [data-does=stop]');

  await take('generic', 'put:trigger/newgeneric');
  out.corners = await state();
  for (const one of [at(0.4, 0.46), at(0.6, 0.46), at(0.58, 0.56), at(0.36, 0.54)]) { await touch(one); await sleep(450); } // no two of them are a double tap
  await tap('#fingers [data-does=back]');
  await shot('with_phone_corners');
  await worked(() => tap('#fingers [data-does=done]'));
  out.trigger = { undo: await undo(), corners: await run("const { read } = await import('./page/small.js'); return (await read('look', 'area:hall')).marks.filter(({ kind }) => kind === 'trigger').at(-1).round.length") };
  await tap('#fingers [data-does=stop]');

  await to('left');
  await tap('[data-side=tree]');
  await tap('#check');
  await until("!$('found').hidden && document.body.dataset.part === 'middle'");
  await measured('check');
  await tap('#shut');
  await to('left');
  await tap('#hand');
  await until("$('ask').open");
  await measured('hand');
  await tap('#ask .answers button');
  await until("!$('ask').open");
  for (let n = 0; n < 9 && await undo(); n += 1) await worked(() => tap('#undo'));
  out.undone = await undo();

  // the picture is only drawn while one sees it, and a slow one leaves the page time for everything else. slow: so many ms for each picture, as without a graphics card
  await run(`const proto = WebGL2RenderingContext.prototype; window.drew = { pictures: 0, slow: 0, spent: 0 };
    for (const name of ['drawElements', 'drawArrays']) { const real = proto[name]; let last = -1;
      proto[name] = function (...given) { const now = document.timeline.currentTime; if (now !== last) { last = now; drew.pictures += 1; for (const until = performance.now() + drew.slow; performance.now() < until;); drew.spent += drew.slow; } return real.apply(this, given); }; }`);
  const drawn = async (slow, ms) => { await run(`Object.assign(drew, { pictures: 0, slow: ${slow}, spent: 0, from: performance.now() })`); await sleep(ms); return run('return [drew.pictures, drew.spent / (performance.now() - drew.from)]'); };
  await to('left');
  await calm();
  await sleep(300); // what was begun is done
  out.unseen = (await drawn(0, 700))[0];
  await to('middle');
  await sleep(300);
  out.seen = (await drawn(0, 1500))[0];
  out.slow = await drawn(150, 3000);
  await run('drew.slow = 0');

  await screen(false);
  await run("document.querySelector('[data-side=palette]').click()"); // it stands at the left all the time, there is no bar to change with
  await until("document.querySelector('#palette .row')");
  await calm();
  await run("$('search').value = 'chest'; $('search').dispatchEvent(new Event('input')); document.querySelector('#palette [data-key=\"put:placeable/plc_chest1\"]').click()");
  await until('document.documentElement.dataset.inhand');
  out.wide = await run(`const box = (id) => { const { left, top, width, height } = $(id).getBoundingClientRect(); return [left, top, width, height].map(Math.round); };
    return { left: box('left'), middle: box('middle'), right: box('right'), bar: box('bar'), parts: $('parts').checkVisibility(), fingers: $('fingers').checkVisibility(), hint: $('hint').innerText };`);
  await shot('with_phone_wide');
  await press('Escape');
  return out;
}, 300);
