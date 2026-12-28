// The right mouse button on somebody, a chest, a sound, the bare ground and at the left: what stands there, and what a click on it does. In a real browser without a window, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, mouse, press, begin, drawn } = atHand({ call, run, shot }, 'with_rightclick');
  const out = {}, right = { button: 'right', buttons: 2 };
  await begin(process.argv[5]);
  const open = () => run("return !document.querySelector('#can').hidden");
  const can = () => run("return [...document.querySelectorAll('#can button')].map((one) => [...one.childNodes].map((part) => part.textContent).join(' ') + (one.getAttribute('aria-checked') === 'true' ? '*' : ''))");
  const undo = () => run("return $('undo').title");
  const click = async (at) => { await mouse('mouseMoved', at); await mouse('mousePressed', at, right); await mouse('mouseReleased', at, right); };
  const menu = async (at) => { await click(at); await until("!document.querySelector('#can').hidden"); return can(); };
  const pick = (words) => worked(() => run(`[...document.querySelectorAll('#can button')].find((one) => one.firstChild.textContent === '${words}').click()`));
  /** Where one sees it in the picture: the camera goes there first */
  const seen = async (key) => {
    await run(`for (const head of ['in:hall/${key.split('/')[0]}']) { const row = document.querySelector('#tree [data-key="' + head + '"]'); if (row && !document.querySelector('#tree [data-key="thing:hall/${key}"]')) row.click(); }`);
    await until(`document.querySelector('#tree [data-key="thing:hall/${key}"]')`);
    await run(`document.querySelector('#tree [data-key="thing:hall/${key}"]').click()`);
    await until("!document.documentElement.hasAttribute('data-flies')");
    await calm();
    await drawn(); // what is under the mouse goes by the last picture
    await until("!document.documentElement.hasAttribute('data-flies')");
    const [left, top, wide, high] = await run("const { left, top, width, height } = $('view').getBoundingClientRect(); return [left, top, width, height]");
    for (let n = 0; n < 60; n += 1) { // the bars below take some of the height, so it isn't exactly in the middle. Where its name appears at the mouse, there it is
      const at = [Math.round(left + wide / 2 + Math.cos(n) * n * 3), Math.round(top + high * 0.45 + Math.sin(n) * n * 3)];
      await mouse('mouseMoved', at);
      await sleep(60);
      if (await run("return !$('name').hidden")) return at;
    }
    throw new Error(`${key} is nowhere in the picture`);
  };
  out.ada = await menu(await seen('creature/0'));
  await shot('with_rightclick_ada');
  await run("[...document.querySelectorAll('#can button')][0].click()");
  await until("document.documentElement.dataset.shown.startsWith('talk:')");
  await calm();
  out.talks = await run('return document.documentElement.dataset.shown');

  const chest = await seen('placeable/0');
  out.fixed = await menu(chest); // for the game it is a picture then, and nobody opens it
  await press('Escape');
  await worked(() => run("document.querySelector('.fields [data-label=Static]').click()"));
  out.chest = await menu(chest);
  await shot('with_rightclick_chest');
  await pick('Open');
  out.does = [await undo()];
  out.does.push((await menu(chest)).filter((one) => /^(As usual|Open)/.test(one)));
  await pick('Lock it');
  out.does.push(await undo(), (await menu(chest)).find((one) => /ock it/.test(one)));
  await run("[...document.querySelectorAll('#can button')].find((one) => one.innerText === 'What lies in it').click()");
  out.bag = await run("const at = document.activeElement; return [at.closest('[data-label]')?.dataset.label, at.innerText]");

  await drawn();
  const sound = await run("const { left, top, width, height } = document.querySelector('#signs [title^=Sound]').getBoundingClientRect(); return [left + width / 2, top + height / 2]");
  out.sound = await menu(sound);
  await press('Escape');
  await seen('placeable/0');
  await run("$('view').focus()");
  for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key: 'c', modifiers: 2 });
  const at = await seen('creature/0');
  await mouse('mouseMoved', at);
  await mouse('mousePressed', at, right);
  for (let n = 1; n < 6; n += 1) await mouse('mouseMoved', [at[0] + n * 12, at[1]], right);
  await mouse('mouseReleased', [at[0] + 60, at[1]], right);
  await sleep(300);
  out.moved = [await open()];
  const bare = await run("const { left, top, width } = $('view').getBoundingClientRect(); return [left + width - 20, top + 20]");
  out.bare = await menu(bare);
  await shot('with_rightclick_bare');
  await run("[...document.querySelectorAll('#can button')][0].click()");
  await until('document.documentElement.dataset.held');
  out.held = await run('return document.documentElement.dataset.held');
  await click(bare);
  await sleep(200);
  out.moved.push(await open());
  await until('!document.documentElement.dataset.held');

  const row = await run("const { left, top } = document.querySelector('#tree [data-key=\"area:hall\"]').getBoundingClientRect(); return [left + 60, top + 10]");
  out.left = await menu(row);
  await press('Escape');
  await seen('creature/0');
  await run("$('view').focus(); $('view').dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, button: 0 }))");
  await until("!document.querySelector('#can').hidden");
  for (const key of ['ArrowDown', 'ArrowDown', 'ArrowDown']) await press(key);
  out.keys = [await run("return [...document.activeElement.childNodes].map((part) => part.textContent).join(' ')")];
  await press('Escape');
  out.keys.push(await open(), await run('return document.activeElement.id'));
  return out;
});
