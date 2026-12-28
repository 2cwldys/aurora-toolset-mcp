// The same screen as in with_phone.mjs, and what lies over it there: the bar with all that one can put, the File window and those behind it, the haks, what the picture shows, and what one can listen to. Then
// somebody picks several things with their finger, keeps them as a set and puts it into the area. On each page every button is measured. It tells what they saw, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand, withFingers } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const NAME = 'with_phone_windows';
  const { until, calm, worked, begin } = atHand({ call, run, shot }, NAME);
  const { fingers, touch, tap, part, pages, measured, to } = withFingers({ call, run, shot }, { until, calm }, NAME);
  const out = { pages };
  /** The button that is called so, wherever it is */
  const button = async (words, where = '#ask') => {
    await run(`for (const one of document.querySelectorAll('[data-tapped]')) delete one.dataset.tapped;
      const its = [...document.querySelectorAll('${where} button')].find((one) => (one.querySelector('b') ?? one).innerText === ${JSON.stringify(words)});
      if (its) its.dataset.tapped = ''`);
    await tap('[data-tapped]');
  };
  const search = (words) => run(`$('search').value = '${words}'; $('search').dispatchEvent(new Event('input'))`);
  await begin(process.argv[5], true);

  // the bar
  const bar = await run("const { left, top, width, height } = $('kit').getBoundingClientRect(); return { left, top, width, height, all: $('kit').scrollWidth }");
  out.bar = { goes: bar.all > bar.width, high: Math.round(bar.height) };
  await fingers('touchStart', [320, bar.top + 25]);
  for (let n = 1; n <= 8; n += 1) await fingers('touchMove', [320 - n * 30, bar.top + 25]);
  await fingers('touchEnd');
  await sleep(500);
  out.bar.went = await run("return $('kit').scrollLeft > 0");
  out.kinds = {};
  for (const kind of ['placeable', 'creature', 'ground']) {
    await to('middle');
    await tap(`#kit [data-kit=${kind}]`);
    await until(`document.body.dataset.part === 'left' && document.querySelector('#kit [data-kit=${kind}][aria-pressed=true]') && document.querySelector('#palette .row')`);
    await calm();
    out.kinds[kind] = await run("return $('search').placeholder");
  }
  await measured('ground');
  await to('middle');
  await tap('#kit [data-kit=start]');
  await until("document.documentElement.dataset.inhand === 'put:start'");
  out.start = await run("return [...$('fingers').querySelectorAll('button')].filter((one) => one.checkVisibility()).map((one) => one.innerText)");
  await tap('#fingers [data-does=stop]');

  // the windows
  const file = async (words) => {
    await tap('#file');
    await until("$('ask').open && document.querySelector('.ways')");
    if (!words) return;
    await button(words);
    await until(`$('ask').open && $('ask').querySelector('h2').innerText === ${JSON.stringify(words)}`);
  };
  await file();
  await measured('file');
  await button('Close');
  for (const [name, words] of [['another', 'Save under another name'], ['earlier', 'How it was earlier'], ['bring', 'Bring in an .erf'], ['give', 'Give away as an .erf'], ['pack', 'Pack it for players']]) {
    await file(words);
    await measured(name);
    await button('Back');
    await until("document.querySelector('.ways')");
    await button('Close');
    await until("!$('ask').open");
  }
  await button('Haks', '#kit');
  await until("$('ask').open && document.querySelector('#ask .haks')");
  await measured('haks');
  await button('Cancel');
  await until("!$('ask').open");
  await button('New area', '#kit');
  await until("$('ask').open");
  await measured('new_area');
  await button('Not now');
  await until("!$('ask').open");
  await tap('#layered');
  await until("!$('layers').hidden");
  await measured('layers');
  out.layers = await run("const { top, bottom } = $('layers').getBoundingClientRect(), stage = $('stage').getBoundingClientRect(); return top >= stage.top && bottom <= stage.bottom");
  await tap('#layers [data-kind=placeable]');
  out.hidden = await run("return $('layered').innerText");
  await tap('#layers [data-kind=placeable]');
  await button('Map', '#layers');
  await until("$('ask').open && document.querySelector('#ask img.plan')?.complete");
  await measured('map');
  await button('Close');
  await until("!$('ask').open");

  // how far it is
  await tap('#layered');
  await button('Measure a way', '#layers');
  await until("document.documentElement.dataset.held === 'ruler'");
  const said = () => run("return $('there').hidden ? '' : $('there').innerText");
  const buttons = () => run("return [...$('fingers').querySelectorAll('button')].filter((one) => one.checkVisibility()).map((one) => one.innerText)");
  out.way = { buttons: await buttons(), hint: await run("return $('hint').innerText"), said: [] };
  const [x, y, w, h] = await run("const { left, top, width, height } = $('view').getBoundingClientRect(); return [left, top, width, height]");
  for (const [u, v] of [[0.35, 0.5], [0.6, 0.48], [0.38, 0.56]]) { await touch([Math.round(x + w * u), Math.round(y + h * v)]); await sleep(450); out.way.said.push(await said()); }
  await measured('way');
  await tap('#fingers [data-does=back]');
  out.way.said.push(await said());
  await tap('#fingers [data-does=stop]');

  // one of their own
  await tap('#kit [data-kit=door]');
  await until("!$('own').hidden && document.body.dataset.part === 'left'");
  await measured('doors');
  await tap('#own');
  await until("$('ask').open && document.querySelector('#ask form')");
  await measured('door');
  await button('Not now');
  await until("!$('ask').open");

  // to listen
  await run("window.heard = 0; HTMLMediaElement.prototype.play = function () { window.heard += 1; return Promise.resolve(); }; HTMLMediaElement.prototype.pause = () => {}");
  await to('middle');
  await tap('#kit [data-kit=sound]');
  await until("document.querySelector('#palette .row .hear')");
  await calm();
  await measured('sounds');
  await tap('#palette .row .hear');
  await until('window.heard === 1');
  out.heard = { part: await part(), hand: await run("return document.documentElement.dataset.held ?? ''") }; // to listen is not to take
  await tap('[data-side=tree]');
  await tap('#tree [data-key="area:hall"] > span:last-of-type');
  await until("document.body.dataset.part === 'middle'");
  await to('right');
  await button('Audio', '#right .tabs');
  await tap('#right [data-label="Music, Day"]');
  await until("$('ask').open && document.querySelector('.picks .hear')");
  await measured('music');
  await button('Close');
  await until("!$('ask').open");

  // several of them, and a set
  const many = () => run("return import('./page/small.js').then(({ read }) => read('module')).then(({ areas }) => areas.find(({ code }) => code === 'hall').things.filter(([kind]) => ['creature', 'placeable'].includes(kind)).length)");
  await to('left');
  if (!await run("return Boolean(document.querySelector('#tree [data-key^=\"in:hall/\"]'))")) await tap('#tree [data-key="area:hall"] .fold');
  for (const kind of ['creature', 'placeable']) if (!await run(`return Boolean(document.querySelector('#tree [data-key^="thing:hall/${kind}/"]'))`)) await tap(`#tree [data-key="in:hall/${kind}"]`);
  await tap('#left > .several');
  for (const closed = '#tree [data-key^="prints"][aria-expanded=false]'; await run(`return Boolean(document.querySelector('${closed}'))`);) await tap(closed);
  const prints = await run("return [...document.querySelectorAll('#tree [data-key^=\"blueprint:\"]')].map((one) => one.dataset.key)");
  for (const key of prints.slice(0, 2)) { await tap(`#tree [data-key="${key}"]`); await calm(); }
  out.prints = { part: await part(), head: await run("return document.querySelector('#right h2').textContent"), how: await run("return document.querySelector('#right p.word').textContent") };
  await to('right');
  await measured('bunch');
  await to('left');
  for (const key of ['thing:hall/creature/0', 'thing:hall/placeable/0', 'thing:hall/placeable/1']) { await tap(`#tree [data-key="${key}"]`); await calm(); }
  out.picked = { part: await part(), many: await run("return document.querySelectorAll('#right .many b').length") };
  await measured('several');
  await to('right');
  await measured('many');
  out.how = await run("return document.querySelector('#right p.word').innerText");
  const before = await many();
  await button('Keep as a set', '#right .acts');
  await until("$('ask').open && $('ask').querySelector('input[name=name]')");
  await run("$('ask').querySelector('input[name=name]').value = 'The yard'");
  await measured('keep');
  await button('Keep it');
  await until("!$('palette').hidden && $('notice').innerText.includes('Your sets')");
  await calm();
  await tap('#notice'); // it lies over buttons, and a tap puts it away
  await until("!$('notice').classList.contains('on')");
  await to('left');
  const its = '#palette [data-key="put:set/the_yard"]';
  if (!await run(`return Boolean(document.querySelector('${its}'))`)) await tap('#palette [data-key="put:set"]');
  await until(`document.querySelector('${its}')`);
  await measured('sets');
  await tap(its);
  await until("document.documentElement.dataset.inhand === 'put:set/the_yard'");
  out.held = { part: await part(), several: await run("return document.querySelector('.several').getAttribute('aria-pressed')") };
  await calm();
  const at = await run("const { left, top, width, height } = $('view').getBoundingClientRect(); return [left + width * 0.5, top + height * 0.52].map(Math.round)");
  await touch(at);
  await sleep(300);
  await shot(`${NAME}_set`);
  await worked(() => tap('#fingers [data-does=put]'));
  out.put = { more: await many() - before, undo: await run("return $('undo').title") };
  await tap('#fingers [data-does=stop]');
  await worked(() => tap('#undo'));
  out.undone = await many() - before;
  await to('left');
  await search('');
  await tap(`${its} .add`);
  await until("$('ask').open");
  await button('Yes, take it away');
  await until(`!document.querySelector('${its}')`);
  out.bad = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  return out;
}, 300);
