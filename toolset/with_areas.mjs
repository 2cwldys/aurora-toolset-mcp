// A whole area once more under another name, and away with it, and the same with a blueprint: with the buttons under its name and with the keys. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, begin } = atHand({ call, run, shot }, 'with_areas');
  const state = () => run(`const { read } = await import('./page/small.js'), module = await read('module');
    return { at: document.querySelector('#tree [aria-selected=true]')?.dataset.key, undo: $('undo').disabled ? '' : $('undo').title, areas: module.areas.map(({ code, title, things }) => [code, title, things.length]),
      people: (module.blueprints.creature ?? []).map(([file, title]) => [file, title]), told: $('notice').classList.contains('on') ? $('notice').textContent : '' }`);
  const button = (words) => run(`[...document.querySelectorAll('#right .acts button')].find((one) => one.innerText === '${words}').click()`);
  const named = async (name) => { // the dialog asks for a name, and offers one
    await until("$('ask').open && document.querySelector('#ask [name=name]')");
    const offered = await run("return [document.querySelector('#ask h2').innerText, document.querySelector('#ask [name=name]').value]");
    await run(`document.querySelector('#ask [name=name]').value = '${name}'`);
    await worked(() => run("document.querySelector('#ask .first').click()"));
    return offered;
  };
  const choose = async (key, ...open) => {
    for (const one of open) await run(`document.querySelector('#tree [data-key="${one}"]').click()`);
    await run(`document.querySelector('#tree [data-key="${key}"]').click()`);
    await calm();
    await until(`document.querySelector('#right .acts') && document.querySelector('#right h2').innerText`);
  };
  const out = {};

  await begin(url);
  out.begins = await state();
  await choose('area:hall');
  await until("document.querySelector('#right h2').innerText === 'Hall'");
  await button('Copy');
  out.offered = await named('North Hall');
  await until("document.documentElement.dataset.shown === 'area:north_hall'");
  await calm();
  out.copied = await state();
  await shot('with_areas_copied');

  await until("document.querySelector('#right h2').innerText === 'North Hall'");
  await run("$('tree').focus()");
  await press('Delete');
  await until("$('ask').open");
  out.asked = await run("return $('ask').innerText");
  await shot('with_areas_asked');
  await worked(() => run("document.querySelector('#ask .first').click()"));
  await until("document.documentElement.dataset.shown === 'area:hall'");
  await calm();
  out.gone = await state();

  await choose('blueprint:ada.utc', 'prints', 'prints:creature');
  await until("document.querySelector('#right h2').innerText === 'Ada'");
  await button('Copy');
  out.like = await named('Eda');
  out.second = await state();
  await until("document.querySelector('#right h2').innerText === 'Eda'");
  await shot('with_areas_blueprint');
  await worked(() => button('Take away'));
  out.less = await state();

  await choose('thing:hall/creature/0', 'area:hall', 'in:hall/creature'); // one that stands there becomes a blueprint
  await until("document.querySelector('#right h2').innerText === 'Ada' && document.querySelector('#right .acts').innerText.includes('Into the palette')");
  await shot('with_areas_stands');
  await button('Into the palette');
  out.turned = await named('Captain Ada');
  out.captain = await state();

  for (let n = 0; n < 5; n += 1) await worked(() => run("$('undo').click()"));
  out.undone = await state();
  return out;
});
