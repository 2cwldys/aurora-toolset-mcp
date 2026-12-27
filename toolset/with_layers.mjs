// Somebody hides kinds of things, shows them again, puts a chest on a grid, turns it by a larger angle and goes to where players begin. In a real browser without a window, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, mouse, begin } = atHand({ call, run, shot }, 'with_layers');
  const out = {};
  await begin(process.argv[5]);
  const spotOf = (what) => run(`const at = ${what}.getBoundingClientRect(); return [at.left + at.width / 2, at.top + at.height / 2]`);
  const click = async (at) => { await mouse('mouseMoved', at); await mouse('mousePressed', at); await mouse('mouseReleased', at); await sleep(80); };
  const button = (words) => `[...document.querySelectorAll('#layers button')].find((one) => one.innerText === '${words}')`;
  const kind = (name) => `document.querySelector('#layers [data-kind="${name}"]')`;
  const signs = () => run("return [...document.querySelectorAll('#signs button')].filter((one) => one.checkVisibility()).map((one) => one.title.split(':')[0]).sort()");
  const all = async () => { // what Ctrl+A chooses is what one sees
    await run("$('view').focus()");
    for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key: 'a', modifiers: 2 });
    await until("document.querySelector('#right header p')?.innerText.includes('and')");
    await calm();
    const said = await run("return document.querySelector('#right header p').innerText");
    await press('Escape');
    await until("document.querySelector('#tree [aria-selected=true]')?.dataset.key === 'area:hall'");
    await calm();
    return said;
  };
  out.signs = await signs();
  out.all = await all();
  await click(await spotOf("$('layered')"));
  out.kinds = await run("return [...document.querySelectorAll('#layers .kinds label')].map((one) => one.innerText.replace(/\\s+/g, ' ').trim())");
  await shot('with_layers_1');
  await click(await spotOf(kind('placeable')));
  await click(await spotOf(kind('sound')));
  out.hidden = await run("return $('layered').innerText");
  await shot('with_layers_2');
  await run("$('layered').click()");
  out.less = [await signs(), await all()];
  await run("$('layered').click()");
  await click(await spotOf(button('Show all')));
  out.shown = await run("return $('layered').innerText");
  await click(await spotOf(button('5 m')));
  await click(await spotOf(button('45\u00b0')));
  await press('Escape');
  out.shut = await run("return $('layers').hidden");
  await run("document.querySelector('#kit [data-kit=placeable]').click()");
  await until("document.querySelector('#palette .row')");
  await calm();
  await run("$('search').value = 'chest'; $('search').dispatchEvent(new Event('input'))");
  await until(`document.querySelector('#palette .row[data-key="put:placeable/plc_chest1"]')`);
  await run(`document.querySelector('#palette .row[data-key="put:placeable/plc_chest1"]').click()`);
  await until('document.documentElement.dataset.inhand');
  const [left, top, wide, high] = await run("const at = $('view').getBoundingClientRect(); return [at.left, at.top, at.width, at.height]");
  const there = [Math.round(left + wide * 0.44), Math.round(top + high * 0.6)];
  await mouse('mouseMoved', there);
  await sleep(300);
  await shot('with_layers_3');
  await worked(() => click(there));
  await press('Escape');
  const values = () => run("const key = document.querySelector('#tree [aria-selected=true]').dataset.key; return import('./page/small.js').then(async ({ read }) => { const got = (await read('settings', key)).tabs.flatMap(({ fields }) => fields); return ['X', 'Y', 'Facing'].map((name) => got.find((one) => (one.name ?? one.label) === name)?.now); })");
  out.put = await values();
  await run("$('view').focus()");
  await worked(() => press(','));
  out.turned = await values();
  await run("$('layered').click()");
  await until("!('flies' in document.documentElement.dataset)");
  await run(`${button('Where players begin')}.click()`);
  await until("document.querySelector('#signs button[aria-pressed=true]')");
  await calm();
  out.begins = await run("return document.querySelector('#signs button[aria-pressed=true]').title");
  await run("$('layered').click()");
  await run('window.full = 0; document.documentElement.requestFullscreen = async () => { window.full += 1; };'); // a browser without a window grants none
  await click(await spotOf(button('Full screen')));
  out.full = await run('return window.full === 1');
  // walls that end at a meter: behind them lies the floor, and what is cut off is no ground for the mouse
  await run("$('home').click(); if ($('layers').hidden) $('layered').click()");
  const cut = (words) => run(`[...document.querySelectorAll('#layers [aria-label^="Cut off"] button')].find((one) => one.innerText === '${words}').click()`);
  const dark = () => run("const at = $('view'), small = document.createElement('canvas'); small.width = 160; small.height = 100; return new Promise((done) => requestAnimationFrame(() => { const pen = small.getContext('2d'); pen.drawImage(at, 0, 0, 160, 100); const all = pen.getImageData(0, 0, 160, 100).data; let many = 0; for (let n = 0; n < all.length; n += 4) many += all[n] + all[n + 1] + all[n + 2] < 12 && all[n + 3] > 200; done(many); }))");
  out.cut = [await dark()];
  await cut('1 m');
  await sleep(200);
  out.cut.push(await dark(), await run("return $('layered').innerText"));
  await run("$('layered').click()");
  await shot('with_layers_cut');
  await run("$('layered').click()");
  await cut('Nothing');
  await sleep(200);
  out.cut.push(await dark(), await run("return $('layered').innerText"));
  await run("$('layered').click()");
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  // how far it is, corner by corner, and the hall from above
  await run("if ($('layers').hidden) $('layered').click()");
  await click(await spotOf(button('5 m')));
  await click(await spotOf(button('Measure a way')));
  await until("document.documentElement.dataset.inhand === 'ruler'");
  const said = () => run("return $('name').hidden ? '' : $('name').innerText");
  const undone = await run("return $('undo').title"), was = await run("return document.querySelector('#right h2').innerText");
  // while the mouse lies still the camera flies to where players begin: what stands at the mouse goes along
  const still = "!('flies' in document.documentElement.dataset)", whole = async () => { await until(still); await run("$('home').click()"); };
  await whole();
  await mouse('mouseMoved', [Math.round(left + wide * 0.5), Math.round(top + high * 0.41)]); // there the mark of the place is, once the camera has landed
  await until("$('name').innerText.startsWith('Begins here')");
  const far = await said();
  await run("$('near').click()");
  await until(`${still} && !$('name').hidden && $('name').innerText !== ${JSON.stringify(far)}`);
  out.landed = await said();
  await whole();
  out.way = [];
  let words = await said();
  const others = async (act) => { await act(); await until(`!$('name').hidden && $('name').innerText !== ${JSON.stringify(words)}`); words = await said(); }; // a slow browser needs its time for each of them
  for (const spot of [[0.35, 0.5], [0.55, 0.5], [0.5, 0.62]].map(([u, v]) => [Math.round(left + wide * u), Math.round(top + high * v)])) {
    await others(() => mouse('mouseMoved', spot));
    out.way.push(words);
    await others(async () => { await mouse('mousePressed', spot); await mouse('mouseReleased', spot); });
  }
  await shot('with_layers_ruler');
  await press('Escape');
  const sign = await spotOf("document.querySelector('#signs button[title^=Merchant]')"); // a corner may lie on somebody's sign
  await click(await spotOf("$('layered')"));
  await click(await spotOf(button('Measure a way')));
  await click(sign);
  await sleep(300);
  await press('Escape');
  out.after = [await run("return document.documentElement.dataset.held ?? ''"), await run("return $('undo').title") === undone, await run("return document.querySelector('#right h2').innerText") === was];
  await run("if ($('layers').hidden) $('layered').click()");
  await run(`${button('Map')}.click()`);
  await until("document.querySelector('#ask img.plan')?.naturalWidth");
  await shot('with_layers_map');
  out.map = await run(`const it = document.querySelector('#ask img.plan'), page = document.createElement('canvas'); [page.width, page.height] = [it.naturalWidth, it.naturalHeight]; const pen = page.getContext('2d'); pen.drawImage(it, 0, 0);
    const { data } = pen.getImageData(0, 0, page.width, page.height); let lit = 0; for (let n = 0; n < data.length; n += 4) lit += data[n] + data[n + 1] + data[n + 2] > 40; return [page.width, page.height, lit / (data.length / 4), document.querySelector('#ask h2').innerText]`);
  await run("[...document.querySelectorAll('#ask .answers button')].find((one) => one.innerText === 'Close').click()");
  return out;
});
