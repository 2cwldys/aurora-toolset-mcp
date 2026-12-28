// Somebody gives a hall another tileset from the list, sees it, and takes it back. In the browser that this computer has. node with_tilesets.mjs BROWSER FOLDER PICTURES URL, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, begin, worked } = atHand({ call, run, shot }, 'with_tilesets');
  const out = {};
  const its = () => run("return document.querySelector('.fields [data-label=Tileset]').innerText.trim()");
  await begin(process.argv[5]);
  await run("document.querySelector('#tree [data-key=\"area:hall\"] span:not(.fold)').click()");
  await until("$('right').dataset.of === 'area:hall'");
  await calm();
  out.before = await its();
  await run("document.querySelector('.fields [data-label=Tileset]').click()");
  await until("$('ask').open && document.querySelector('#ask .picks button')");
  out.first = await run("return document.querySelector('#ask .picks button').innerText.split('\\n').map((part) => part.trim()).filter(Boolean)");
  await shot('with_tilesets_1');
  await worked(() => run("document.querySelector('#ask .picks button').click()"));
  await until("document.querySelector('.fields [data-label=Tileset]').innerText.trim() !== " + JSON.stringify(out.before));
  await calm();
  out.after = await its();
  out.undo = await run("return $('undo').title");
  out.things = await run("return document.querySelector('#tree [data-key=\"area:hall\"] i').innerText");
  await shot('with_tilesets_2');
  await worked(() => run("$('undo').click()"));
  await until("document.querySelector('.fields [data-label=Tileset]').innerText.trim() === " + JSON.stringify(out.before));
  out.back = await its();
  return out;
});
