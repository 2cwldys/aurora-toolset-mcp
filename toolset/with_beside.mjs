// Two areas beside each other: what is chosen in either has its settings at the right, a chest is copied from one into the other and one of the palette is put into the second, the two change places, and
// one of them goes. In the browser that this computer has. node with_beside.mjs BROWSER FOLDER PICTURES URL, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, begin, worked, opens, mouse } = atHand({ call, run, shot }, 'with_beside');
  const out = {}, frame = "document.querySelector('#beside iframe')", inside = `${frame}?.contentDocument`;
  const button = (words, where = '#right .acts') => `[...document.querySelectorAll('${where} button')].find((one) => one.innerText === '${words}')`;
  const press = (key, ctrl) => run(`document.body.dispatchEvent(new KeyboardEvent('keydown', { key: '${key}', ctrlKey: ${Boolean(ctrl)}, bubbles: true }))`);
  const many = async () => Object.fromEntries(await run("const { areas } = await import('./page/small.js').then(({ read }) => read('module')); return areas.map(({ code, things }) => [code, things.filter(([kind]) => kind === 'placeable').length])"));
  const state = () => run(`const its = ${inside}; return { left: $('title').innerText, right: its?.getElementById('title').innerText ?? '', settings: document.querySelector('#right h2').innerText,
    here: $('does').checkVisibility(), there: its?.getElementById('does').checkVisibility() ?? false }`);
  const both = async (left, right) => {
    await until(`document.documentElement.dataset.shown === '${left}' && ${inside}?.documentElement?.dataset.shown === '${right}' && ${inside}.documentElement.dataset.ready`);
    await calm();
  };
  const middle = (where, more = [0.5, 0.6]) => run(`const at = ${where === 'left' ? "$('view')" : frame}.getBoundingClientRect(); return [Math.round(at.left + at.width * ${more[0]}), Math.round(at.top + at.height * ${more[1]})]`);
  const click = async (at) => { for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await mouse(type, at); };
  await begin(process.argv[5]);
  await opens('area:hall');
  await until(button('Another beside it'));
  await run(`${button('Another beside it')}.click()`);
  await until("$('notice').innerText.includes('no other area')");
  await run(`${button('Copy')}.click()`);
  await until("$('ask').open && document.querySelector('#ask [name=name]')");
  await run("document.querySelector('#ask [name=name]').value = 'North Hall'");
  await worked(() => run("document.querySelector('#ask .first').click()"));
  await until(`document.querySelector('#right h2').innerText === 'North Hall' && ${button('Another beside it')}`);
  await run(`${button('Another beside it')}.click()`);
  await both('area:north_hall', 'area:hall');
  out.two = await state();
  out.list = await run("return [...document.querySelectorAll('#beside option')].map((one) => one.innerText + (one.selected ? ' *' : ''))");
  out.many = await many();
  await shot('with_beside_1');

  await run("document.querySelector('#tree [data-key=\"in:hall/placeable\"]')?.click()");
  const chest = await run("return [...document.querySelectorAll('#tree [data-key^=\"thing:hall/placeable/\"]')][0]?.dataset.key ?? 'thing:hall/placeable/0'");
  await run(`${inside}.querySelector('#signs button').click()`); // something there, clicked in its picture
  await until("$('right').dataset.of?.startsWith('thing:hall/')");
  await calm();
  out.sign = await state();
  await opens('area:hall');
  out.whole = await state(); // chosen in the tree: it stands there already, so nothing changes in the middle
  if (!await run(`return Boolean(document.querySelector('#tree [data-key="${chest}"]'))`)) await run("document.querySelector('[data-key=\"in:hall/placeable\"]').click()");
  await opens(chest);
  await until(`${inside}.getElementById('does').checkVisibility()`);
  out.chest = await state();

  await press('c', true); // what stands at the right is kept, and put into the left one
  await until(`${inside}.getElementById('notice').innerText.includes('Ctrl+V')`);
  await press('v', true);
  await until("document.documentElement.dataset.inhand");
  await until(`${inside}.documentElement.dataset.inhand`);
  await worked(async () => click(await middle('left', [0.33, 0.45])));
  out.copied = await many();
  await press('Escape');
  await until(`!document.documentElement.dataset.held && !${inside}.documentElement.dataset.held`);

  await run("document.querySelector('[data-side=palette]').click()");
  await until("document.querySelector('#palette .row')");
  await run("$('search').value = 'chest'; $('search').dispatchEvent(new Event('input'))");
  await until("document.querySelector('#palette .row[data-key=\"put:placeable/plc_chest1\"]')");
  await run("document.querySelector('#palette .row[data-key=\"put:placeable/plc_chest1\"]').click()");
  await until(`${inside}.documentElement.dataset.inhand`);
  await worked(async () => click(await middle('right', [0.35, 0.5]))); // ground from near as from far: whether the picture has flown to the chest by now is a matter of how quick it is
  await until("$('right').dataset.of?.startsWith('thing:hall/placeable/')"); // the new one is chosen
  out.put = await many();
  await shot('with_beside_2');
  await press('Escape');
  await until(`!document.documentElement.dataset.held && !${inside}.documentElement.dataset.held`);
  await run("document.querySelector('[data-side=tree]').click()");
  await worked(() => run("$('undo').click()"));
  out.undone = await many();

  await run(`${button('Swap', '#beside')}.click()`);
  await both('area:hall', 'area:north_hall');
  out.swapped = await state();
  await run(`${button('Close', '#beside')}.click()`);
  await until(`!${frame}`);
  await calm();
  out.one = await state();
  out.wide = await run("return Math.round($('view').clientWidth / $('middle').clientWidth * 100)");
  return out;
});
