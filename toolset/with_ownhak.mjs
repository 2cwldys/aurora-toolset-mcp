// Somebody makes a hak out of files of their own, takes one of them out again, and copies a file out of the hak of somebody else. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, begin } = atHand({ call, run, shot }, 'with_ownhak');
  const out = {};
  const button = (words, where = '#ask') => run(`const one = [...document.querySelectorAll('${where} button')].find((one) => one.innerText === '${words}' && !one.disabled); if (!one) throw new Error('No button ${words}'); one.click()`);
  const open = async () => { await button('Haks', '#kit'); await until("$('ask').open && document.querySelector('.haks.mine > div')"); };
  const rows = (where) => run(`return [...document.querySelectorAll('#ask ${where} b')].map((one) => one.parentNode.innerText.replace(/\\s+/g, ' ').trim())`);
  const mine = () => run("const { read } = await import('./page/small.js'); return (await read('choices', 'haks')).rows.map(([name]) => name)");
  /** Files fall onto the place for them, as from a folder of the computer */
  const drop = (files) => run(`const all = new DataTransfer(); for (const [name, words] of ${JSON.stringify(files)}) all.items.add(new File([words], name)); document.querySelector('#ask .drop').dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: all }))`);
  await begin(process.argv[5]);

  await open();
  await button('New hak');
  await until("$('ask').open && document.querySelector('#ask .drop')");
  out.first = await run("return [document.querySelector('#ask .named input').value, document.querySelector('#ask .answers .first').disabled]");
  await drop([['MyLamp.2da', '2DA V2.0\r\n\r\n   Label\r\n0  Brass\r\n'], ['hello.nss', 'void main() {}\n'], ['a_name_that_is_too_long.tga', 'x'], ['pack.zip', 'x'], ['Thumbs.db', 'x'], ['hello.nss', 'void main() { }\n']]);
  await until("document.querySelectorAll('#ask .haks b').length === 5");
  out.dropped = await rows('.haks');
  await shot('with_ownhak_drop');
  const first = (name) => run(`const box = document.querySelector('#ask .named input'); box.value = '${name}'; box.dispatchEvent(new Event('input')); return document.querySelector('#ask .answers .first').disabled`);
  out.names = [await first('a_name_that_is_too_long'), await first('my-hak'), await first('yard_own')];
  await worked(() => button('Put 2 files in'));
  await until("$('ask').open && document.querySelector('#ask .held [data-value=\"mylamp.2da\"]')");
  out.made = [await run("return document.querySelector('#ask h2').innerText"), await rows('.held'), await mine()];

  await run("document.querySelector('#ask .held input[aria-label=\"Take hello.nss\"]').click()");
  await worked(() => button('Take out: 1 file'));
  await until("$('ask').open && document.querySelector('#ask .held') && !document.querySelector('#ask .held [data-value=\"hello.nss\"]')");
  out.less = await rows('.held');
  out.said = await run("return $('notice').textContent");
  await button('Close');

  await open();
  await run("document.querySelector('#ask .haks.mine [data-hak=oak] button').click()");
  await until("document.querySelector('#ask .held [data-value=\"lamps.2da\"]')");
  out.others = await run("return [...document.querySelectorAll('#ask .acts button')].map((one) => [one.innerText, one.disabled])");
  await run("document.querySelector('#ask .held input[aria-label=\"Take lamps.2da\"]').click()");
  await shot('with_ownhak_look');
  await button('Copy into a hak of my own: 1 file');
  await until("$('ask').open && document.querySelector('#ask .named input')");
  out.asks = await run("return document.querySelector('#ask .named input').value");
  out.copies = [await first('my hak'), await first(out.asks)];
  await worked(() => button('Copy them'));
  await until("$('ask').open && document.querySelector('#ask .held [data-value=\"lamps.2da\"]')");
  out.both = [await run("return document.querySelector('#ask h2').innerText"), await rows('.held'), await mine()];
  await button('Put files in');
  await until("$('ask').open && document.querySelector('#ask .drop')");
  await drop([['mill.mdl', process.argv[6]]]);
  await until("document.querySelectorAll('#ask .haks b').length === 1");
  await worked(() => button('Put 1 file in'));
  await until("$('ask').open && document.querySelector('#ask .held [data-value=\"mill.mdl\"]')");
  out.models = [await run("return [...document.querySelectorAll('#ask .acts button')].map((one) => one.innerText)")];
  await shot('with_ownhak_models');
  await worked(() => button('Make 1 model ready'));
  await until("$('ask').open && document.querySelector('#ask .held [data-value=\"mill.mdl\"]')");
  out.models.push(await run("return [...document.querySelectorAll('#ask .acts button')].map((one) => one.innerText)"), await run("return $('notice').textContent"));
  await run("document.querySelector('#ask .held [data-value=\"mylamp.2da\"]').click()"); // a table of one's own opens from here
  await until("document.documentElement.dataset.shown === 'table:mylamp' && document.querySelector('.grid .cells')");
  await calm();
  return out;
});
