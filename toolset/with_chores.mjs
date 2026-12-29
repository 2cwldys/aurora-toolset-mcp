// What Ada does all day is chosen from a list in the window of our toolset: only what fits the deed is asked, "Do it" is one step with Undo, and the window knows what she does when it is opened again. With "phone" the
// same with fingers on a phone that is held upright. In the browser that this computer has. node with_chores.mjs BROWSER FOLDER PICTURES URL [phone], see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand, withFingers } from './at_hand.mjs';

const ADA = 'thing:hall/creature/0';
drive(async ({ call, run, shot }) => {
  const phone = process.argv[6] === 'phone', name = phone ? 'with_chores_phone' : 'with_chores';
  const hand = atHand({ call, run, shot }, name), { until, worked, opens, begin } = hand;
  const { opened, button, measured, pages, to } = withFingers({ call, run, shot }, hand, name);
  const press = phone ? button : async (words, where = '#ask') => run(`[...document.querySelectorAll('${where} button')].find((one) => one.innerText === ${JSON.stringify(words)}).click()`);
  const undo = () => run("return $('undo').disabled ? '' : $('undo').title");
  const choose = (box, value) => run(`const one = document.querySelector('#ask [name="${box}"]'); one.value = ${JSON.stringify(value)}; if (one.value !== ${JSON.stringify(value)}) throw new Error('${box} has no ' + ${JSON.stringify(value)}); one.dispatchEvent(new Event('change'));`);
  const asks = () => run("return [...document.querySelectorAll('#ask form [name]')].filter((one) => one.checkVisibility()).map((one) => one.name)");
  const stands = () => run("return Object.fromEntries([...document.querySelectorAll('#ask select')].filter((one) => one.checkVisibility()).map((one) => [one.name, one.value]))");
  const open = async () => { await press('What they do', '#right'); await until("$('ask').open && document.querySelector('#ask [name=day]')"); };
  const out = { asked: {} };

  await begin(process.argv[5], phone);
  if (phone) await to('left');
  if (!await run(`return Boolean(document.querySelector('#tree [data-key="${ADA}"]'))`)) await run("document.querySelector('#tree [data-key=\"in:hall/creature\"]').click()");
  if (phone) {
    await until(`document.querySelector('#tree [data-key="${ADA}"]')`);
    await opened(ADA);
    await to('right');
  } else await opens(ADA);
  await open();
  out.title = await run("return $('ask').querySelector('h2').innerText");
  out.first = await stands();
  out.headings = await run("return [...document.querySelectorAll('#ask [name=day] optgroup')].map((one) => one.label)");
  for (const deed of ['patrol', 'sit', 'own:hammer', 'work']) { await choose('day', deed); out.asked[deed] = await asks(); }
  await press('Not now');
  await until("!$('ask').open");
  out.left = await undo();
  await open();
  await choose('day', 'work');
  await choose('place', 'chest');
  await choose('night', 'sleep');
  out.asked.night = await asks();
  if (phone) await measured('chores'); else await shot(name);
  await worked(() => press('Do it'));
  out.undo = await undo();
  out.told = await run("return $('notice').classList.contains('on') ? $('notice').innerText : ''");
  await open();
  out.again = await stands();
  await choose('day', 'sit');
  await worked(() => press('Do it'));
  out.missed = await run("return $('notice').classList.contains('on') ? $('notice').innerText : ''"); // there is no seat in this hall
  return { ...out, pages };
});
