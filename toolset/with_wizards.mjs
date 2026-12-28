// Somebody makes a person, an item, a placeable, a door, a waypoint, a shop, a sound, a trap and an encounter of their own from a few questions, puts them into the hall, and lets Ada open a shop. In a real browser without a window, see
// test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, mouse, begin } = atHand({ call, run, shot }, 'with_wizards');
  const out = { asks: {}, made: {}, lies: {}, its: {} };
  await begin(process.argv[5]);
  const [left, top, wide, high] = await run("const at = $('view').getBoundingClientRect(); return [at.left, at.top, at.width, at.height]");
  const at = (u, v) => [Math.round(left + wide * u), Math.round(top + high * v)];
  const click = async (spot) => { await mouse('mouseMoved', spot); await sleep(120); await mouse('mousePressed', spot); await mouse('mouseReleased', spot); };
  const undo = () => run("return $('undo').disabled ? '' : $('undo').title");
  const many = () => run("return import('./page/small.js').then(({ read }) => read('module')).then(({ areas }) => areas[0].things.reduce((all, [kind]) => ({ ...all, [kind]: (all[kind] ?? 0) + 1 }), {}))");
  /** Fills in what is asked. A tick is true or false */
  const fill = (given) => run(`const form = document.querySelector('#ask form'); for (const [name, value] of Object.entries(${JSON.stringify(given)})) if (typeof value === 'boolean') form.elements[name].checked = value; else form.elements[name].value = value; for (const one of form.elements) if (one.name) one.dispatchEvent(new Event('change', { bubbles: true })); return [...form.elements].filter((one) => one.name && !one.checkVisibility()).map((one) => one.name);`);
  const unasked = () => run("return [...document.querySelectorAll('#ask form [name]')].filter((one) => !one.checkVisibility()).map((one) => one.name)");
  const asked = async (kind) => {
    await run(`document.querySelector('#kit [data-kit=${kind}]').click()`);
    await until(`!document.getElementById('own').hidden && document.querySelector('#kit [data-kit=${kind}][aria-pressed=true]')`);
    await calm();
    const words = await run("return document.getElementById('own').innerText");
    await run("document.getElementById('own').click()");
    await until("$('ask').open && document.querySelector('#ask form')");
    out.asks[kind] = [words, await run("return $('ask').querySelector('h2').innerText"), await run("return [...document.querySelectorAll('#ask form [name]')].map((one) => one.name)"), await unasked()];
  };
  const escape = async () => { await run("document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))"); await until("!document.documentElement.dataset.held"); };
  const send = () => run("document.querySelector('#ask .answers .first').click()");
  out.first = await many();
  const spots = { creature: at(0.36, 0.5), item: at(0.5, 0.48), placeable: at(0.62, 0.5), waypoint: at(0.42, 0.52), merchant: at(0.56, 0.52), sound: at(0.48, 0.58) };
  for (const [kind, given] of Object.entries(JSON.parse(process.argv[6]))) {
    await asked(kind);
    if (kind === 'item') {
      out.found = {};
      for (const words of ['nothing like it', 'sword', '']) {
        await run(`const find = document.querySelector('#ask form [type=search]'); find.value = '${words}'; find.dispatchEvent(new Event('input'));`);
        out.found[words] = await run("const { like } = document.querySelector('#ask form').elements; return [like.value, like.size, like.checkValidity(), like.options.length, like.querySelectorAll('optgroup').length, like.selectedOptions[0].innerText]");
        if (words === 'sword') { await until("document.querySelector('#ask .likeness canvas')"); out.seen = await run("const { width, height } = document.querySelector('#ask .likeness canvas').getBoundingClientRect(); return width > 40 && width === height"); }
      }
    }
    await fill(given);
    await shot(`with_wizards_${kind}`);
    await worked(send);
    out.made[kind] = await undo();
    await until("document.documentElement.dataset.inhand?.startsWith('put:')");
    out.lies[kind] = await run('return document.documentElement.dataset.inhand');
    if (['creature', 'item', 'placeable'].includes(kind)) out.its[kind] = await run(`return import('./page/small.js').then(({ read }) => read('settings', 'blueprint:' + document.documentElement.dataset.inhand.split('/')[1] + '${{ creature: '.utc', item: '.uti', placeable: '.utp' }[kind]}')).then(({ tabs }) => Object.fromEntries(tabs.flatMap(({ fields }) => fields).filter(({ now }) => typeof now !== 'object').map(({ label, now }) => [label, now])))`);
    if (kind === 'item') { // it hangs at the mouse, and a second one shall begin as this one
      await run("document.getElementById('own').click()");
      await until("$('ask').open && document.querySelector('#ask form')");
      out.next = await run("return document.querySelector('#ask form').elements.like.value");
      await run("document.querySelector('#ask .answers button').click()");
      await until("!$('ask').open");
    }
    if (spots[kind]) {
      await worked(() => click(spots[kind]));
      out.lies[kind] = await undo();
    }
    await escape();
  }
  await asked('trigger');
  await fill({ name: 'At the altar', trap: true, find: '15', script: 'greet' });
  await shot('with_wizards_trigger');
  await worked(send);
  await until("document.documentElement.dataset.inhand === 'put:trigger/at_the_altar'");
  const corners = [at(0.3, 0.45), at(0.5, 0.45), at(0.46, 0.58), at(0.32, 0.6)];
  for (const spot of corners) await click(spot);
  await worked(() => run("document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }))"));
  out.trapped = await run("return import('./page/small.js').then(({ read }) => read('settings', 'thing:hall/trigger/1')).then(({ tabs }) => tabs.flatMap(({ fields }) => fields).filter(({ label, now }) => (label === 'OnEnter' && now === 'greet') || (label === 'Detection DC' && Number(now) === 15)).length)");
  out.trap = [await undo(), await run("return document.querySelector('#right h2')?.innerText ?? ''"), await run("return import('./page/small.js').then(({ read }) => read('module')).then(({ areas }) => areas[0].things.filter(([kind]) => kind === 'trigger').map((one) => JSON.stringify(one)))")];
  // who comes at the bridge, drawn: it is in the palette from now on. In words, it lies there at once
  await asked('encounter');
  await fill({ how: 'draw', name: 'By the road', those: 'Ada, Ada (single)', most: '3' });
  await shot('with_wizards_encounter');
  await worked(send);
  await until("document.documentElement.dataset.inhand === 'put:encounter/by_the_road'");
  out.pack = await undo();
  await escape();
  await asked('encounter');
  await fill({ how: 'say', who: 'forty krakens', where: 'at the chest' });
  await worked(send);
  out.nobody = [await run("return $('notice').innerText"), await undo()];
  out.words = await run("return import('./page/small.js').then(({ read }) => read('module')).then(({ blueprints }) => ['trigger', 'encounter'].map((kind) => blueprints[kind].map(([file, title]) => title)))");
  out.last = await many();
  await escape();
  // Ada opens a shop
  await run("document.querySelector('#sides [data-side=tree]').click()");
  const row = (key) => `document.querySelector('#tree [data-key="${key}"]')`;
  for (const [key, next] of [['area:hall', 'in:hall/creature'], ['in:hall/creature', 'thing:hall/creature/0']]) if (!await run(`return Boolean(${row(next)})`)) { await run(`${row(key)}.click()`); await until(row(next)); await calm(); }
  await run(`${row('thing:hall/creature/0')}.click()`);
  await until("[...document.querySelectorAll('#right .acts button')].some((one) => one.innerText === 'Open a shop')");
  await calm();
  await shot('with_wizards_ada');
  await run("window.sent = []; const own = window.fetch; window.fetch = (to, more) => { if (to === 'call') window.sent.push(JSON.parse(more.body)); return own(to, more); }; [...document.querySelectorAll('#right .acts button')].find((one) => one.innerText === 'Open a shop').click()");
  await until("$('ask').open && document.querySelector('#ask form')");
  await fill({ sells: 'weapons and armor', level: '5', dear: '20 percent cheaper', stolen: true });
  await shot('with_wizards_shop');
  await worked(send);
  out.shop = await run("return window.sent.map(({ tool, given }) => [tool, given])");
  return out;
});
