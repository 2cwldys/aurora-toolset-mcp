// Somebody says what may lie in a chest: two things, one of them more often, how many at once and some gold. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, opens, worked, begin } = atHand({ call, run, shot }, 'with_chances');
  const out = {}, chest = 'thing:hall/placeable/0', box = "document.querySelector('#right .chances')";
  await begin(process.argv[5]);
  await run(`if (!document.querySelector('#tree [data-key="${chest}"]')) document.querySelector('#tree [data-key="in:hall/placeable"]').click()`);
  await until(`document.querySelector('#tree [data-key="${chest}"]')`);
  await opens(chest);
  const front = async () => {
    await run(`for (const tab of document.querySelectorAll('#right .tabs button')) { tab.click(); if (${box}) break; }`);
    await until(box);
    await run(`${box}.scrollIntoView({ block: 'center' })`);
  };
  const rows = () => run(`return [...${box}.querySelectorAll('.row')].map((one) => [one.querySelector('span')?.innerText ?? one.firstChild.textContent, one.querySelector('i')?.innerText ?? '', Number(one.querySelector('input').value)])`);
  const add = async (words) => {
    await run(`[...${box}.querySelectorAll('button')].find((one) => one.innerText === 'Add').click()`);
    await until("$('ask').open && document.querySelector('#ask .picks button:not(.hear)')");
    await run(`const find = document.querySelector('#ask [type=search]'); if (find) { find.value = '${words}'; find.dispatchEvent(new Event('input')); }`);
    await until("document.querySelector('#ask .picks button:not(.hear)')");
    await worked(() => run("document.querySelector('#ask .picks button:not(.hear)').click()"));
    await until(`${box}?.querySelector('.row')`);
    await calm();
  };
  const says = (words, value) => worked(() => run(`const it = [...${box}.querySelectorAll('input')].find((one) => one.getAttribute('aria-label').startsWith('${words}')); it.value = ${value}; it.dispatchEvent(new Event('change', { bubbles: true }))`));
  await front();
  out.none = await rows();
  await add('dagger');
  out.one = await rows();
  await add('sword');
  await says('How often', 3);
  await says('How many', 2);
  await says('Gold', 50);
  await until(`${box}?.querySelectorAll('.row').length === 6`);
  await calm();
  out.all = await rows();
  await run(`${box}.scrollIntoView({ block: 'center' })`);
  await shot('with_chances_all');
  out.undo = await run("return $('undo').title");
  await worked(() => run(`for (const [words, value] of [['How often', 4], ['Gold', 70], ['How many', 3], ['Gold', 50], ['How often', 5]]) {
    const it = [...${box}.querySelectorAll('input')].find((one) => one.getAttribute('aria-label').startsWith(words)); it.value = value; it.dispatchEvent(new Event('change')); }`)); // quicker than the first is written
  await calm();
  out.quick = await rows();
  await worked(() => run(`${box}.querySelector('.away').click()`));
  await calm();
  out.less = await rows();
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  return out;
});
