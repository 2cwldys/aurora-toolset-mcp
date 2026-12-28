// Somebody makes a folder of their own in the palette, puts a blueprint into it with its Category, gives the folder another name and takes an empty one away. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, begin } = atHand({ call, run, shot }, 'with_folders');
  const out = {};
  const at = (key) => `document.querySelector('#palette [data-key="${key}"]')`;
  const words = (key) => run(`return ${at(key)}?.innerText.replace(/\\s+/g, ' ').trim() ?? ''`);
  const button = (one) => run(`[...document.querySelectorAll('#ask button')].find((each) => each.innerText === ${JSON.stringify(one)}).click()`);
  const answers = () => run("return [...document.querySelectorAll('#ask button')].map((one) => one.innerText)");
  const named = (name) => run(`$('ask').querySelector('input').value = ${JSON.stringify(name)}`);
  const undo = () => run("return $('undo').title");
  const more = async (key) => { await run(`${at(key)}.querySelector('.add').click()`); await until("$('ask').open"); };
  const fresh = async (name, how) => {
    await run(`${at('folder:placeable')}.click()`);
    await until("$('ask').open");
    await named(name);
    await worked(how);
  };
  await begin(process.argv[5]);
  await run("document.querySelector('#kit [data-kit=placeable]').click()");
  await until(at('folder:placeable'));
  await calm();
  await fresh('Shops > Chairs', () => button('Make it'));
  await until(at('put:placeable:Shops'));
  await calm();
  if (!await run(`return Boolean(${at('put:placeable:Shops > Chairs')})`)) await run(`${at('put:placeable:Shops')}.click()`);
  out.made = [await words('put:placeable:Shops > Chairs'), await undo()];
  await more('put:placeable:Shops > Chairs');
  out.empty = await answers();
  await shot('with_folders_1');
  await button('Cancel');

  await run("return import('./page/small.js').then(({ call }) => call('edit_blueprint', { name: 'my_chair', kind: 'placeable', copy_of: 'plc_chest1', values: { Category: 'Shops > Chairs' } }, { hand: 'made for this' }))"); // the palette shows it after the next step
  await fresh('Tables', () => run("$('ask').querySelector('input').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))"));
  await until(at('put:placeable:Tables'));
  await calm();
  out.holds = await words('put:placeable:Shops > Chairs');
  await more('put:placeable:Shops > Chairs');
  out.full = await answers();
  await named('Seats');
  await worked(() => button('Rename'));
  await until(at('put:placeable:Shops > Seats'));
  out.renamed = [await words('put:placeable:Shops > Seats'), await undo()];
  await calm();
  await shot('with_folders_2');
  await more('put:placeable:Tables');
  await worked(() => button('Take it away'));
  await until(`!${at('put:placeable:Tables')}`);
  out.gone = await undo();
  await worked(() => run("$('undo').click()"));
  out.back = await run("return import('./page/small.js').then(({ read }) => read('choices', 'palette of placeable')).then(({ own }) => own)");
  return out;
});
