// Somebody builds in the window with their fingers, on a screen as narrow as a phone, in a real browser without a window: the tree, the picture and the settings one after the other, a chest, a pool, stairs and a
// trigger, two fingers that turn the picture, and all of it is undone. On each page every button is measured. In the end the same window is wide. It tells what they saw, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, begin, screen } = atHand({ call, run, shot }, 'with_phone');
  const fingers = (type, ...points) => call('Input.dispatchTouchEvent', { type, touchPoints: points.map(([x, y], id) => ({ x, y, id })) });
  const touch = async (at) => { await fingers('touchStart', at); await fingers('touchEnd'); };
  /** Somebody taps on what they see. It has to be that which lies on top there */
  const tap = async (what) => {
    const at = await run(`const one = [...document.querySelectorAll(${JSON.stringify(what)})].find((one) => one.checkVisibility({ visibilityProperty: true }));
      if (!one) return 'is not to be seen';
      one.scrollIntoView({ block: 'nearest' });
      const { left, top, width, height } = one.getBoundingClientRect(), [x, y] = [left + width / 2, top + height / 2], on = document.elementFromPoint(x, y);
      return one.contains(on) ? [x, y] : 'lies below ' + (on?.id || on?.className || on?.tagName);`);
    if (typeof at === 'string') { await shot('with_phone_stuck'); throw new Error(`${what} ${at}`); }
    await touch(at);
  };
  const line = (from, to, n) => from.map((one, k) => Math.round(one + ((to[k] - one) * n) / 8));
  /** Each finger goes from here to there. before: what is done while they are still down */
  const swipe = async (ways, before) => {
    for (let n = 1; n <= ways.length; n += 1) await fingers('touchStart', ...ways.slice(0, n).map(([from]) => from));
    for (let n = 1; n <= 8; n += 1) await fingers('touchMove', ...ways.map(([from, to]) => line(from, to, n)));
    await before?.();
    await fingers('touchEnd');
    await sleep(700); // the picture glides on for a moment
  };
  const part = () => run('return document.body.dataset.part');
  const undo = () => run("return $('undo').disabled ? '' : $('undo').title");
  const state = async () => ({ part: await part(), undo: await undo(), hint: await run("return $('hint').hidden ? '' : $('hint').innerText"), there: await run("return $('there').hidden ? '' : $('there').innerText"),
    buttons: await run("return [...$('fingers').querySelectorAll('button')].filter((one) => one.checkVisibility()).map((one) => one.innerText)"), ready: await run("return !$('fingers').querySelector('[data-does=put]').disabled") });
  const pages = {};
  /** What a finger would miss on this page, and what goes beyond the edge of the screen */
  const measured = async (name) => {
    await calm();
    pages[name] = { part: await part(), faults: await run(`const wide = innerWidth, faults = [];
      const named = (one) => one.tagName + ' ' + (one.id || one.className || '') + ' ' + (one.innerText || one.title || one.name || '').slice(0, 30);
      if (document.documentElement.scrollWidth > wide || wide !== 390) faults.push('the page is ' + document.documentElement.scrollWidth + ' wide on ' + wide);
      for (const one of document.querySelectorAll('body *')) {
        if (!one.checkVisibility({ visibilityProperty: true }) || one.closest('svg')?.contains(one) && one.tagName !== 'svg') continue;
        const { left, right, width, height } = one.getBoundingClientRect();
        if (!width || !height) continue;
        const written = one.closest('pre, .code, #signs');
        if (!written && (right > wide + 1 || left < -1)) faults.push('beyond the edge: ' + named(one) + ' ' + Math.round(left) + ' to ' + Math.round(right));
        if (!written && one.scrollWidth > one.clientWidth + 1 && ['auto', 'scroll'].includes(getComputedStyle(one).overflowX)) faults.push('scrolls sideways: ' + named(one));
        const met = one.matches('button, select, summary, input, .row[data-key]') && !one.matches('#signs *') && !(one.type === 'checkbox' && one.closest('label'));
        if (met && (width < 43.5 || height < 43.5)) faults.push('too small: ' + named(one) + ' ' + Math.round(width) + ' x ' + Math.round(height));
      }
      return faults.slice(0, 12);`) };
    await shot(`with_phone_${name}`);
  };
  const to = async (name) => { await tap(`#parts [data-part=${name}]`); await until(`document.body.dataset.part === '${name}'`); };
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
  for (let n = 1; n < await run("return document.querySelectorAll('#right .tabs button').length"); n += 1) { await tap(`#right .tabs button:nth-child(${n + 1})`); await measured(`settings_${n}`); }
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
  out.went = [near.far / there.far, Math.hypot(there.at[0] - near.at[0], there.at[1] - near.at[1])];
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
  for (const one of [at(0.4, 0.46), at(0.6, 0.46), at(0.58, 0.56), at(0.3, 0.7)]) { await touch(one); await sleep(450); } // no two of them are a double tap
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
  await press('Escape');
  await until("!$('ask').open");
  for (let n = 0; n < 9 && await undo(); n += 1) await worked(() => tap('#undo'));
  out.undone = await undo();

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
