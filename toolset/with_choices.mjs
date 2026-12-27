// Somebody gives a person a feat, an ability and a sword, and an item a power, each from a list, and takes them away again. In a real browser without a window, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, begin } = atHand({ call, run, shot }, 'with_choices');
  const out = {};
  await begin(process.argv[5]);
  const row = (key) => run(`document.querySelector('#tree [data-key="${key}"]').click()`);
  const tab = async (name) => { await calm(); await run(`[...document.querySelectorAll('.tabs button')].find((one) => one.innerText === '${name}').click()`); };
  const lines = (label) => run(`return [...document.querySelectorAll('.fields .field')].find((one) => one.querySelector('[data-label="${label}"]')).querySelectorAll('.row').length ? [...[...document.querySelectorAll('.fields .field')].find((one) => one.querySelector('[data-label="${label}"]')).querySelectorAll('.row')].map((one) => one.innerText.replace(/\\s+/g, ' ').trim()) : []`);
  /** The page draws the field anew a moment after the work is done */
  const soon = async (label, words, there = true) => {
    for (let n = 0; n < 200 && (await lines(label)).join('|').includes(words) !== there; n += 1) await sleep(50);
    return lines(label);
  };
  const within = (label, what) => run(`[...document.querySelectorAll('.fields .field')].find((one) => one.querySelector('[data-label="${label}"]')).querySelector('${what}').click()`);
  /** Types a part of the name into the search of the list and takes the first one */
  const take = async (words) => {
    await until("$('ask').open && document.querySelector('#ask .picks button')");
    const title = await run("return document.querySelector('#ask h2').innerText");
    await run(`{ const box = document.querySelector('#ask input[type=search]'); box.value = '${words}'; box.dispatchEvent(new Event('input')); }`);
    await run("document.querySelector('#ask .picks button').click()");
    return title;
  };
  await run("if (!document.querySelector('#tree [data-key^=\"thing:hall/creature/\"]')) document.querySelector('#tree [data-key=\"in:hall/creature\"]').click()");
  await row('thing:hall/creature/0');
  await until("document.querySelector('.tabs button')");
  await tab('Feats and Spells');
  out.feats = [await lines('Feats')];
  await within('Feats', '.more');
  await worked(() => take('cleave'));
  out.feats.push(await soon('Feats', 'Cleave'));
  out.undo = await run("return $('undo').title");
  await within('Feats', '.away[aria-label="Take away Cleave"]');
  out.feats.push(await soon('Feats', 'Cleave', false));
  out.casts = [];
  for (let n = 0; n < 2; n += 1) {
    await within('Special Abilities', '.more');
    await worked(() => take('acid'));
    out.casts.push(await soon('Special Abilities', `${n + 1} a day`));
  }
  await shot('with_choices_1');
  await tab('Inventory');
  out.wears = [await lines('Wears')];
  await within('Wears', '.row .choose');
  out.asked = '';
  await worked(async () => { out.asked = await take('longsword'); });
  out.wears.push(await soon('Wears', 'Longsword'));
  await shot('with_choices_2');
  await worked(() => within('Wears', '.away[aria-label="Take away Right hand"]'));
  out.wears.push(await soon('Wears', 'Longsword', false));
  for (const key of ['prints', 'prints:item']) if (!await run("return Boolean(document.querySelector('#tree [data-key$=\".uti\"]'))")) await row(key);
  await row(await run("return document.querySelector('#tree [data-key$=\".uti\"]').dataset.key")); // what Ada wears, whatever it is called
  await calm();
  await tab('Properties');
  out.powers = [await lines('Properties')];
  await within('Properties', '.more');
  out.steps = [await take('cold')];
  await worked(async () => { await until("document.querySelector('#ask h2')?.innerText.includes('how much')"); out.steps.push(await take('1d6')); });
  out.powers.push(await soon('Properties', '1d6'));
  await within('Properties', '.more');
  await worked(() => take('haste'));
  out.powers.push(await soon('Properties', 'Haste'));
  await shot('with_choices_3');
  await worked(() => within('Properties', '.away'));
  out.powers.push(await soon('Properties', '1d6', false));
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  return out;
});
