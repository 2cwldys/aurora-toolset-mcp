// The tab "Used": where something is used elsewhere, and a click that goes there. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, opens, begin } = atHand({ call, run, shot }, 'with_used');
  const out = {};
  const rows = () => run("return [...document.querySelectorAll('#right .used > button')].map((one) => [...one.children].map((part) => part.innerText))");
  const click = (who) => run(`[...document.querySelectorAll('#right .used > button')].find((one) => one.innerText.startsWith('${who}')).click()`);
  await begin(process.argv[5]);
  await run(`document.querySelector('#tree [data-key="in:hall/creature"]').click()`);
  await opens('thing:hall/creature/0', 'Used');
  await until("document.querySelector('#right .used > button')");
  out.tag = await rows();
  await shot('with_used');
  await click('finds');
  await until("$('right').dataset.of === 'script:finds.nss'");
  await until("(() => { const box = document.querySelector('#read textarea'); return box && box.selectionEnd > box.selectionStart; })()"); // a text that was just put in has its caret at the end, and nothing is marked yet
  out.line = await run("const box = document.querySelector('#read textarea'); return box.value.slice(box.selectionStart, box.selectionEnd).trim()");
  for (const one of ['talks', 'quests']) await run(`document.querySelector('#tree [data-key="${one}"]').click()`);
  await opens('talk:talk.dlg', 'Used');
  await until("document.querySelector('#right .used > button')");
  out.talk = await rows();
  await click('Ada');
  await until("$('right').dataset.of !== 'talk:talk.dlg'");
  out.there = await run("return $('right').dataset.of");
  await opens('quest:RATS', 'Used');
  await until("document.querySelector('#right .used .note')");
  out.quest = await run("return document.querySelector('#right .used .note').innerText");
  return out;
});
