// The tab "Raw": every value as it stands in its file, what is in a list, and a value that doesn't fit. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, opens, begin, worked } = atHand({ call, run, shot }, 'with_raw');
  const out = {};
  const box = (label) => `document.querySelector('#right .raws [data-label="${label}"]')`;
  const fold = (path) => `document.querySelector('#right .raws [data-raw="${path}"]')`;
  const type = async (label, words) => {
    await run(`const one = ${box(label)}; one.scrollIntoView({ block: 'center' }); one.focus(); one.select()`);
    await call('Input.insertText', { text: words });
  };
  await begin(process.argv[5]);
  await run(`document.querySelector('#tree [data-key="in:hall/creature"]').click()`);
  await opens('thing:hall/creature/0', 'Raw');
  await until(box('hall.git/Creature List/0/Tag'));
  out.kind = await run(`return ${box('hall.git/Creature List/0/Tag')}.closest('label').innerText.split('\\n')`);
  await type('hall.git/Creature List/0/Tag', 'ADA_RAW');
  await worked(() => run(`const next = [...document.querySelectorAll('#right .raws [data-label]')], at = next.indexOf(document.activeElement); next[at + 1].focus()`)); // as with the key Tab
  await until(`${box('hall.git/Creature List/0/Tag')}?.value === 'ADA_RAW'`);
  out.undo = await run("return $('undo').title");
  out.open = await run("return document.querySelector('#right .tabs [aria-selected=true]').innerText");

  // A field that isn't there yet, and away again
  await run("const form = document.querySelector('#right .raws form'); form.parentElement.open = true; const [name, kind, value] = form.elements; name.value = 'Brave'; kind.value = 'int'; value.value = '7'");
  await shot('with_raw_new');
  await worked(() => run("document.querySelector('#right .raws form').requestSubmit()"));
  await until(`${box('hall.git/Creature List/0/Brave')}?.value === '7'`);
  await shot('with_raw');
  await type('hall.git/Creature List/0/Brave', 'much');
  await worked(() => run('document.activeElement.blur()'));
  await until("$('notice').classList.contains('on')");
  out.wrong = await run("return $('notice').innerText");
  out.stays = await run(`return ${box('hall.git/Creature List/0/Brave')}.value`);
  await worked(() => run(`${box('hall.git/Creature List/0/Brave')}.closest('p').querySelector('.away').click()`));
  await until(`!${box('hall.git/Creature List/0/Brave')} && ${box('hall.git/Creature List/0/Tag')}`);
  out.chosen = await run("return $('right').dataset.of");

  // An area has two files, and its lists open one in the other
  await opens('area:hall', 'Raw');
  await until(fold('hall.git/Creature List'));
  out.files = await run("return [...document.querySelectorAll('#right .raws h3')].map((one) => one.innerText)");
  await run(`${fold('hall.git/Creature List')}.click()`);
  await until(fold('hall.git/Creature List/0'));
  out.first = await run(`return ${fold('hall.git/Creature List/0')}.innerText.replace(/\\s+/g, ' ')`);
  await run(`${fold('hall.git/Creature List/0')}.click()`);
  await until(box('hall.git/Creature List/0/Tag'));
  out.deep = await run(`return ${box('hall.git/Creature List/0/Tag')}.value`);
  await shot('with_raw_area');
  await run(`${fold('hall.git/Creature List')}.click()`);
  await until(`!${fold('hall.git/Creature List/0')}`);
  return out;
});
