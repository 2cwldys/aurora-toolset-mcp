// Many chests with one stroke: Shift is held and the mouse drawn across the hall. In a real browser without a window, see test_by_hand.py
import { copyFileSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const [folder, url] = [process.argv[3], process.argv[5]];

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, mouse, begin } = atHand({ call, run, shot }, 'with_scatter');
  const out = {};
  const chests = () => run("return import('./page/small.js').then(({ read }) => read('module')).then(({ areas }) => areas.find(({ code }) => code === 'hall').things.filter(([kind]) => kind === 'placeable').length)");
  const undo = () => run("return $('undo').disabled ? '' : $('undo').title");
  await begin(url);
  const [left, top, wide, high] = await run("const at = $('view').getBoundingClientRect(); return [at.left, at.top, at.width, at.height]");
  const at = (x, y) => [Math.round(left + wide * x), Math.round(top + high * y)];
  const shift = { modifiers: 8 };
  /** From one place to the other with the button held, in some steps */
  const draw = async (...spots) => {
    await mouse('mouseMoved', spots[0], shift);
    await until("!$('name').hidden");
    await mouse('mousePressed', spots[0], shift);
    for (const spot of spots.slice(1)) await mouse('mouseMoved', spot, { buttons: 1, button: 'left', ...shift });
  };
  await press('p');
  await until("document.querySelector('#palette .row')");
  await run("$('search').value = 'chest'; $('search').dispatchEvent(new Event('input'))");
  await run("document.querySelector('#palette [data-key=\"put:placeable/plc_chest1\"]').click()");
  await until("document.documentElement.dataset.inhand");
  out.hint = await run("return $('hint').innerText");
  out.before = await chests();

  await draw(at(0.3, 0.55), at(0.5, 0.5)); // Esc before it is let go: nothing was done
  await press('Escape');
  await mouse('mouseReleased', at(0.5, 0.5), shift);
  await calm();
  out.stopped = [await chests() - out.before, await undo(), await run("return document.documentElement.dataset.held")];

  await draw(at(0.3, 0.6), at(0.42, 0.5), at(0.65, 0.47));
  out.said = await run("return $('name').innerText");
  await shot('with_scatter_drawn');
  await worked(() => mouse('mouseReleased', at(0.65, 0.47), shift));
  out.stroke = [await chests() - out.before, await undo(), await run("return $('notice').classList.contains('on') ? $('notice').innerText : ''")];
  out.held = await run("return document.documentElement.dataset.held");
  await shot('with_scatter_there');
  copyFileSync(join(readFileSync(join(folder, 'data', 'where.txt'), 'utf-8'), 'yard_agent.mod'), join(folder, 'strewn.mod'));

  const click = async (spot) => {
    await mouse('mouseMoved', spot);
    await mouse('mousePressed', spot);
    await worked(() => mouse('mouseReleased', spot));
  };
  const aside = at(0.4, 0.4); // beside the stroke: where one of those stands already no second one comes, and where they stand is up to chance
  await click(aside);
  out.where = await run("return $('name').innerText");
  out.click = [await chests() - out.before - out.stroke[0], await undo()];
  await click(aside);
  out.again = [await chests() - out.before - out.stroke[0] - 1, await run("return $('notice').classList.contains('on') ? $('notice').innerText : ''")];
  await mouse('mouseMoved', at(0.5, 0.42), shift);
  await mouse('mousePressed', at(0.5, 0.42), shift);
  await worked(() => mouse('mouseReleased', at(0.5, 0.42), shift)); // no stroke, only a click
  out.quiet = [await chests() - out.before - out.stroke[0] - 1, await undo()];
  await press('Escape');
  for (const _ of [1, 2, 3]) await worked(() => run("$('undo').click()"));
  out.undone = [await chests() - out.before, await undo()];
  return out;
});
