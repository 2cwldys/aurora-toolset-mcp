// Several whole areas are chosen at the left with Ctrl and get one setting together, and so do several blueprints, which are then taken away. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, begin } = atHand({ call, run, shot }, 'with_together');
  const row = (key) => `document.querySelector('#tree [data-key="${key}"]')`;
  const click = async (key, more = '') => {
    await until(row(key));
    await run(`${row(key)}.dispatchEvent(new MouseEvent('click', { bubbles: true${more} }))`);
    await calm();
  };
  const copy = async (title, name) => {
    await until(`document.querySelector('#right h2')?.innerText === '${title}' && document.querySelector('#right .acts')`);
    await run("[...document.querySelectorAll('#right .acts button')].find((one) => one.innerText === 'Copy').click()");
    await until("$('ask').open && document.querySelector('#ask [name=name]')");
    await run(`document.querySelector('#ask [name=name]').value = '${name}'`);
    await worked(() => run("document.querySelector('#ask .first').click()"));
    await until(`document.querySelector('#right h2')?.innerText === '${name}'`);
  };
  const seen = async () => run("return { chosen: [...document.querySelectorAll('#tree [aria-selected=true]')].map((one) => one.dataset.key), head: document.querySelector('#right header').innerText.replace(/\\s+/g, ' '), who: [...document.querySelectorAll('#right .many b')].map((one) => one.innerText), undo: $('undo').title }");
  const now = (label, ...keys) => run(`const { read } = await import('./page/small.js'), all = []; for (const key of ${JSON.stringify(keys)}) all.push((await read('settings', key)).tabs.flatMap(({ fields }) => fields).find((one) => one.label === '${label}').now); return all`);
  const set = async (label, value) => { // on whichever tab it is
    const input = `document.querySelector('.field input#f_${label.replace(/\W+/g, '_')}, [data-label="${label}"] input, input[data-label="${label}"]')`;
    for (const tab of await run("return [...document.querySelectorAll('.tabs button')].map((one) => one.innerText)")) {
      await run(`[...document.querySelectorAll('.tabs button')].find((one) => one.innerText === '${tab}').click()`);
      if (await run(`return Boolean(${input})`)) break;
    }
    await until(input);
    await worked(() => run(value === true ? `${input}.click()` : `{ const at = ${input}; at.value = '${value}'; at.dispatchEvent(new Event('change')); }`));
  };
  const out = {};
  await begin(process.argv[5]);
  await click('area:hall');
  await copy('Hall', 'North Hall');
  out.told = await run("return $('notice').innerText");
  await click('area:hall', ', ctrlKey: true');
  await until("document.querySelector('#right h2')?.innerText === '2 chosen' && document.querySelector('.tabs')");
  out.areas = await seen();
  await shot('with_together_areas');
  await set('No Rest', true);
  out.rest = await now('No Rest', 'area:hall', 'area:north_hall');
  out.still = await seen();
  await worked(() => run("$('undo').click()"));
  out.undone = await now('No Rest', 'area:hall', 'area:north_hall');

  await click('prints');
  await click('prints:creature');
  await click('blueprint:ada.utc');
  const ada = await run("return document.querySelector('#right h2').innerText");
  await copy(ada, 'Bea');
  await click('blueprint:ada.utc', ', shiftKey: true');
  await until("document.querySelector('#right h2')?.innerText === '2 chosen' && document.querySelector('.tabs')");
  out.prints = await seen();
  await set('Tag', 'GUEST');
  out.quiet = await run("return $('notice').classList.contains('on') ? $('notice').innerText : ''");
  out.tags = await now('Tag', 'blueprint:ada.utc', 'blueprint:bea.utc');
  await shot('with_together_prints');
  await run("document.querySelector('#right .many div button:last-child').click()"); // one of them is left out, and comes back
  await until("document.querySelector('#right h2')?.innerText !== '2 chosen'");
  out.one = (await seen()).chosen;
  await click(out.one[0] === 'blueprint:ada.utc' ? 'blueprint:bea.utc' : 'blueprint:ada.utc', ', ctrlKey: true');
  await until("document.querySelector('#right h2')?.innerText === '2 chosen' && document.querySelector('.tabs')");
  await run("$('tree').focus()");
  await press('Delete'); // the key is for one thing: several are taken away with their button
  await calm();
  out.kept = await run("return import('./page/small.js').then(({ read }) => read('module')).then((module) => module.blueprints.creature.length)");
  await worked(() => run("[...document.querySelectorAll('#right .acts button')].find((one) => one.innerText === 'Take all away').click()"));
  out.left = await run("return import('./page/small.js').then(({ read }) => read('module')).then((module) => (module.blueprints.creature ?? []).length)");
  out.away = (await seen()).undo;
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  return out;
});
