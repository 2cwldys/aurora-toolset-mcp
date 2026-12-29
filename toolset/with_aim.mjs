// Somebody without a mouse: something is taken out of the palette, put down, moved, a trigger drawn, the ground painted and several things chosen in a frame, all with keys alone, in a real browser without a
// window. Not one event of a mouse is sent before the last lines. It tells what they saw, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, mouse, begin } = atHand({ call, run, shot }, 'with_aim');
  const CODES = { ' ': 'Space' };
  const key = (type, name, modifiers = 0) => call('Input.dispatchKeyEvent', { type, key: name, code: CODES[name] ?? (name.length > 1 ? name : `Key${name.toUpperCase()}`), modifiers });
  const down = (name, modifiers) => key('keyDown', name, modifiers), up = (name, modifiers) => key('keyUp', name, modifiers);
  const press = async (name, times = 1, modifiers = 0) => { for (let n = 0; n < times; n += 1) { await down(name, modifiers); await up(name, modifiers); } };
  const says = () => run("return $('name').hidden ? '' : $('name').innerText");
  /** Where the cross lies, as it stands beside it: "Chest: 12.5, 8.0" */
  const at = async () => ((await says()).match(/-?\d+\.?\d*/g) ?? []).slice(-2).map(Number);
  const state = () => run(`const { read } = await import('./page/small.js'), all = await read('look', 'area:hall'), those = (await read('settings', 'area:hall')).title;
    return { undo: $('undo').disabled ? '' : $('undo').title, held: document.documentElement.dataset.held ?? '', focus: document.activeElement.id, hint: $('hint').hidden ? '' : $('hint').innerText, says: $('name').hidden ? '' : $('name').innerText,
      title: document.querySelector('#right h2')?.innerText ?? '', things: [...document.querySelectorAll('#tree [data-key^="thing:hall/"]')].length, marks: all.marks.filter(({ kind }) => kind === 'trigger').map(({ round }) => round.map(([x, y]) => [x, y])), those }`);
  const spot = (its) => run(`return import('./page/small.js').then(async ({ read }) => { const got = (await read('settings', '${its}')).tabs.flatMap(({ fields }) => fields); return ['X', 'Y'].map((name) => Number(got.find(({ label }) => label === name).now)); })`);
  const out = {};
  await begin(process.argv[5]);
  await run("window.mice = 0; for (const one of ['mousemove', 'mousedown', 'pointermove', 'pointerdown']) addEventListener(one, () => { window.mice += 1; }, true)");
  await run("document.querySelector('#tree [data-key=\"in:hall/placeable\"]').click()");

  // out of the palette: a word in the search, down into the list, Enter
  await press('p');
  await until("document.querySelector('#palette .row')");
  await calm();
  await press('/');
  await call('Input.insertText', { text: 'chest' });
  await press('ArrowDown');
  for (let n = 0; n < 12 && !await run("return /^put:placeable\\//.test(document.querySelector('#palette .at')?.dataset.key ?? '')"); n += 1) await press('ArrowDown');
  out.row = await run("return document.querySelector('#palette .at')?.dataset.key ?? ''");
  await press('Enter');
  await until(`document.documentElement.dataset.inhand === '${out.row}'`);
  await until("$('view').matches(':focus') && /\\d, /.test($('name').innerText)");
  out.taken = await state();
  out.first = await at();
  await press('ArrowRight', 3);
  out.right = await at();
  await press('ArrowUp', 1, 8);
  out.far = await at();
  await press('ArrowDown', 2, 2);
  out.fine = await at();
  await press(',', 3);
  await shot('with_aim_put');
  await worked(() => press('Enter'));
  out.put = await state();
  await press('ArrowUp', 1, 8);
  await down(' ', 8);
  await press('ArrowRight', 14, 8);
  await shot('with_aim_scatter');
  await worked(() => up(' ', 8));
  out.scatter = await state();
  await worked(() => run("$('undo').click()"));
  await press('Escape');
  out.free = await state();

  // what stands there is chosen and taken along with the space bar held down
  await press('p');
  await until("!$('tree').hidden");
  await calm();
  out.keys = await run("return [...document.querySelectorAll('#tree [data-key^=\"thing:hall/placeable/\"]')].map((one) => one.dataset.key)");
  out.new = out.keys.at(-1);
  out.stood = await spot(out.new);
  await press('m');
  out.cross = await state();
  await run(`const [x, y] = ${JSON.stringify(out.stood)}; window.goal = [x, y]`);
  /** The cross goes there step by step, as somebody would who reads what stands beside it. The camera looks north at first, so up is north */
  const goes = async ([x, y]) => {
    for (let n = 0; n < 60; n += 1) {
      const [a, b] = await at(), [east, north] = [x - a, y - b];
      const much = Math.max(Math.abs(east), Math.abs(north));
      if (much < 0.26) return;
      const some = Math.abs(east) > Math.abs(north) ? [east > 0 ? 'ArrowRight' : 'ArrowLeft', Math.abs(east)] : [north > 0 ? 'ArrowUp' : 'ArrowDown', Math.abs(north)];
      await press(some[0], 1, some[1] >= 2.5 ? 8 : 0);
    }
    throw new Error(`the cross never came to ${x}, ${y}: ${await says()}`);
  };
  await goes(out.stood);
  out.over = await says();
  await press(' ');
  await calm();
  await until(`document.querySelector('#tree [aria-selected=true]')?.dataset.key === '${out.new}'`);
  out.chosen = await state();
  await down(' ');
  await press('ArrowLeft', 4);
  await shot('with_aim_moved');
  await worked(() => up(' '));
  out.moved = { ...await state(), at: await spot(out.new) };
  await down(' ');
  await press('ArrowRight', 2);
  await press('Escape'); // they change their mind
  await up(' ');
  await calm();
  out.stays = { ...await state(), at: await spot(out.new) };
  await press('ArrowLeft', 2);
  await run("$('view').dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true }))"); // what a browser makes of Shift+F10
  await until("!$('can').hidden");
  out.menu = await run("return $('can').innerText.split('\\n')[0]");
  await press('Escape');
  await run("$('view').focus()");

  // Shift adds what is there to what is chosen. The other one is the merchant's neighbor, a chest that stands since the beginning
  out.other = await spot(out.keys[0]);
  await press('m');
  await press('m');
  await goes(out.other);
  await press(' ', 1, 8);
  await until("document.querySelectorAll('#right .many b').length === 2");
  out.both = true;
  await press('Escape');
  await run(`document.querySelector('#tree [data-key="${out.new}"]').click()`);
  await until(`$('right').dataset.of === '${out.new}'`);
  await calm();
  await run("$('view').focus()");

  // a frame around several: Shift and the space bar. The camera has arrived and looks from a corner, and as far to the right as down is a line on the screen then
  await until("!('flies' in document.documentElement.dataset)");
  await press('m'); // it goes away
  await press('m'); // and begins at what is chosen
  await press('ArrowLeft', 1, 8);
  await press('ArrowUp', 1, 8);
  const from = await at();
  await down(' ', 8);
  await press('ArrowRight', 22, 8);
  await press('ArrowDown', 22, 8);
  await shot('with_aim_frame');
  await up(' ', 8);
  await until("document.querySelectorAll('#right .many b').length > 2");
  out.frame = { from, to: await at(), chosen: await run("return [...document.querySelectorAll('#right .many b')].map((one) => one.innerText)") };
  await press('Escape');
  await press('Escape');

  // a trigger, corner by corner
  await press('p');
  await calm();
  await press('/');
  await call('Input.insertText', { text: 'generic' });
  await press('ArrowDown');
  for (let n = 0; n < 12 && !await run("return document.querySelector('#palette .at')?.dataset.key === 'put:trigger/newgeneric'"); n += 1) await press('ArrowDown');
  await press('Enter');
  await until("document.documentElement.dataset.inhand === 'put:trigger/newgeneric'");
  await until("/^Corner 1/.test($('name').innerText)");
  out.draws = await state();
  const corners = [];
  for (const [way, times] of [['ArrowUp', 0], ['ArrowRight', 4], ['ArrowDown', 4], ['ArrowLeft', 4]]) {
    await press(way, times);
    corners.push(await at());
    await press(' ');
  }
  out.corners = corners;
  await shot('with_aim_trigger');
  await worked(() => press('Enter'));
  out.trigger = await state();
  await press('Escape');
  out.palette = await run("return document.activeElement.closest('#palette') !== null");

  // the ground, a whole tile for each press
  await press('/');
  await run("$('search').select()");
  await call('Input.insertText', { text: 'water' });
  await press('ArrowDown');
  for (let n = 0; n < 12 && !await run("return document.querySelector('#palette .at')?.dataset.key === 'put:ground/paint/Water'"); n += 1) await press('ArrowDown');
  await press('Enter');
  await until("document.documentElement.dataset.inhand === 'put:ground/paint/Water'");
  await until("/^Water/.test($('name').innerText)"); // it is told with the next picture
  await until("!('flies' in document.documentElement.dataset)"); // while it turns, the arrows turn along
  out.tile = await says();
  await press('ArrowRight');
  out.next = await says();
  const cell = (words) => words.match(/\d+/g).map(Number);
  await down(' ');
  await press('ArrowLeft', 2);
  out.stroke = await says();
  out.cells = [out.tile, out.next, out.stroke].map(cell); // the camera has flown to the chest by now, so nobody knows where north is
  await shot('with_aim_ground');
  await worked(() => up(' '));
  out.ground = await state();
  await press('Escape');

  // how far it is from here to there
  await press('m');
  await run("$('layered').click()");
  await run("[...document.querySelectorAll('#layers button')].find((one) => one.innerText === 'Measure a way').click()");
  await until("document.documentElement.dataset.inhand === 'ruler'");
  await press(' ');
  await press('ArrowLeft', 6);
  out.way = await says();
  await press('Escape');
  // the camera is turned by a third of a circle or so, and up is still along the tiles
  await press('m');
  out.turned = [await at()];
  await press('ArrowUp', 2);
  out.turned.push(await at());
  await down('e');
  await until("document.documentElement.hasAttribute('data-flies')");
  const began = Date.now();
  await until(`Date.now() > ${began + 1400}`);
  await up('e');
  await until("!document.documentElement.hasAttribute('data-flies')");
  await run('return new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))');
  await press('ArrowUp', 2);
  out.turned.push(await at());
  await press('Escape');
  out.mice = await run('return window.mice');
  // and the mouse takes over as soon as it is moved
  await press('m');
  out.on = await state();
  const [x, y] = await run("const { left, top, width, height } = $('view').getBoundingClientRect(); return [left + width / 2, top + height / 3].map(Math.round)");
  await mouse('mouseMoved', [x, y]);
  await mouse('mouseMoved', [x + 40, y + 10]);
  out.off = await state();
  // a tile that is turned lies in the page as one of many copies, and where its floor looks is known all the same: a click on a wall goes to the floor behind it
  out.floor = await run(`const THREE = await import('three'), { looksTo } = await import('./view/world.js');
    const many = new THREE.InstancedMesh(new THREE.PlaneGeometry(4, 4), new THREE.MeshBasicMaterial(), 1);
    many.setMatrixAt(0, new THREE.Matrix4().makeRotationX(-Math.PI / 2));
    many.updateMatrixWorld();
    const [hit] = new THREE.Raycaster(new THREE.Vector3(1, 5, 1), new THREE.Vector3(0, -1, 0)).intersectObject(many);
    return Number(looksTo(hit).y.toFixed(3));`);
  return out;
});
