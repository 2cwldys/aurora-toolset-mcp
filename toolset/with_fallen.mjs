// The engine of the window dies while somebody only looks. The next one has the same module, is made ready again, and what one does goes on. In a real browser without a window, see test_by_hand.py
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const [folder, url] = [process.argv[3], process.argv[5]];

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, mouse, begin } = atHand({ call, run, shot }, 'with_fallen');
  const engine = () => Number(readFileSync(join(folder, 'data', 'engine.txt'), 'utf-8'));
  const asked = () => run("return performance.getEntriesByType('resource').filter((one) => one.name.includes('/read/ready/')).length");
  const out = {};
  await begin(url);
  await until("document.documentElement.dataset.ahead === 'area:hall'");
  const [was, before] = [engine(), await asked()];
  await run("delete document.documentElement.dataset.ahead");
  process.kill(was);
  await until("$('notice').innerText.startsWith('The engine has ended')");
  await until("document.documentElement.dataset.ahead === 'area:hall'"); // nobody has clicked anything
  out.engine = { another: engine() !== was, asked: await asked() > before, module: await run("return import('./page/small.js').then(({ read }) => read('module')).then(({ name }) => name)") };
  await shot('with_fallen');

  await press('p');
  await until("document.querySelector('#palette .row')");
  await run("$('search').value = 'chest'; $('search').dispatchEvent(new Event('input'))");
  await run("document.querySelector('#palette [data-key=\"put:placeable/plc_chest1\"]').click()");
  await until('document.documentElement.dataset.inhand');
  const spot = await run("const { left, top, width, height } = $('view').getBoundingClientRect(); return [left + width * 0.45, top + height * 0.5].map(Math.round)");
  await mouse('mouseMoved', spot);
  await mouse('mousePressed', spot);
  await worked(() => mouse('mouseReleased', spot));
  await calm();
  out.undo = await run("return $('undo').title");
  return out;
});
