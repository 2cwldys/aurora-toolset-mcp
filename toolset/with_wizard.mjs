// A script that somebody chooses from a list instead of writing it: it grows beside the choices, says what is still missing, and stands in the middle in the end, where it is tried. In a real browser without a
// window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, begin } = atHand({ call, run, shot }, 'with_wizard');
  const out = {};
  const code = () => run("return document.querySelector('#ask .grows').innerText");
  const says = () => run("return document.querySelector('#ask [role=status]').textContent");
  const ready = (open = true) => until(`document.querySelector('#ask .first').disabled !== ${open}`);
  const add = (part, piece) => run(`const add = [...document.querySelectorAll('#ask .pieces')].at(${part}).querySelector(':scope > select:last-child'); add.value = '${piece}'; add.dispatchEvent(new Event('change'))`);
  const put = (piece, n, value) => run(`const one = [...document.querySelectorAll('#ask .one')].find((row) => row.querySelector('b').innerText.includes('${piece}')), box = one.querySelectorAll('input, select')[${n}]; box.value = '${value}'; box.dispatchEvent(new Event('input'))`);
  const begun = async (name, value) => {
    await until("$('ask').open && document.querySelector('#ask [name=kind]')");
    await run(`document.querySelector('#ask [name=name]').value = '${name}'; document.querySelector('#ask [name=kind]').value = '${value}'; document.querySelector('#ask .first').click()`);
    await until("$('ask').open && document.querySelector('#ask .pieces')");
  };
  const made = async (name) => {
    await worked(() => run("document.querySelector('#ask .first').click()"));
    await until(`document.documentElement.dataset.shown === 'script:${name}.nss' && document.querySelector('#read .code textarea')`);
    await calm();
    return run("return [document.querySelector('#read .code textarea').value, [...document.querySelectorAll('#read .faults > *')].map((one) => one.innerText)]");
  };

  await begin(process.argv[5]);
  await run("document.querySelector('#tree [data-key=scripts] .add').click()");
  out.kinds = await (async () => { await until("document.querySelector('#ask [name=kind]')"); return run("return [...document.querySelectorAll('#ask [name=kind] optgroup')].map((one) => `${one.label}: ${[...one.children].map((each) => each.innerText).join(', ')}`)"); })();
  await begun('Reward', 'does');
  await until("document.querySelector('#ask [role=status]').textContent");
  out.empty = [await says(), await run("return document.querySelector('#ask .first').disabled")];
  await add(0, 'shop');
  await until("document.querySelector('#ask [role=status]').textContent.includes('lacks')");
  out.lacks = await says();
  await run("[...document.querySelectorAll('#ask .one button')].at(-1).click()"); // no shop after all
  await until("!document.querySelector('#ask .one')");
  await add(0, 'xp');
  await ready();
  await put('experience', 0, '75');
  await add(0, 'say');
  await ready(false);
  await put('says something', 0, 'Well done!');
  await add(1, 'gold');
  await add(1, 'night');
  await until("document.querySelector('#ask .grows').innerText.includes('GetIsNight')");
  out.both = await code();
  out.joined = await run("const joined = document.querySelectorAll('#ask .pieces')[1].querySelector(':scope > select'); const seen = !joined.hidden; joined.value = ''; joined.dispatchEvent(new Event('change')); return seen");
  await until("document.querySelector('#ask .grows').innerText.includes('||')");
  await run("const [when, once] = document.querySelectorAll('#ask .acts select'); when.value = 'use'; when.dispatchEvent(new Event('change')); once.value = 'player'; once.dispatchEvent(new Event('change'))");
  await until("document.querySelector('#ask .grows').innerText.includes('once_reward') && !document.querySelector('#ask .first').disabled");
  out.colored = await run("return document.querySelectorAll('#ask .grows .comment').length");
  await shot('with_wizard_1');
  out.reward = await made('reward');

  await run("document.querySelector('#tree [data-key=scripts] .add').click()");
  await begun('may_enter', 'asks');
  await add(0, 'class');
  await ready();
  await run("const tick = document.querySelector('#ask .one .tick input'); tick.checked = true; tick.dispatchEvent(new Event('change'))");
  await until("document.querySelector('#ask .grows').innerText.includes('!(')");
  await shot('with_wizard_2');
  out.may = await made('may_enter');
  return out;
});
