// Several people build on one module: Anna names a folder that all of them reach, sees in the tree that Ben is at the hall, works there, too, finds both in the list, and is done again. In the browser that
// this computer has. node with_crew.mjs BROWSER FOLDER PICTURES URL SHARED, where Ben.txt lies already, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, begin, tab, worked } = atHand({ call, run, shot }, 'with_crew');
  const out = {};
  const button = (words, where = '#ask') => run(`[...document.querySelectorAll('${where} button')].find((one) => (one.querySelector('b') ?? one).innerText === ${JSON.stringify(words)}).click()`);
  const asks = (title) => until(`$('ask').open && $('ask').querySelector('h2').innerText === ${JSON.stringify(title)}`);
  const tags = () => run("return [...document.querySelectorAll('#tree .crew')].map((one) => [one.closest('.row').dataset.key, one.innerText, one.title, one.matches('.mine')])");
  const acts = () => run("return [...document.querySelectorAll('#right .acts button')].map((one) => one.innerText)");
  const rows = () => run("return [...document.querySelectorAll('#ask .haks > div')].map((one) => one.innerText.split('\\n').map((part) => part.trim()).filter(Boolean))");

  await begin(process.argv[5]);
  await run("document.querySelector('#tree [data-key=\"area:hall\"] span:not(.fold)').click()");
  await until("$('right').dataset.of === 'area:hall'");
  await calm();
  out.alone = [await tags(), await acts()];

  await run("$('file').click()");
  await until("$('ask').open && document.querySelector('.ways')");
  await button('Who works where');
  await asks('Who works where');
  await run(`const [place, name] = document.querySelectorAll('#ask .named input'); place.value = ${JSON.stringify(process.argv[6])}; name.value = 'Anna';`);
  await shot('with_crew_1');
  await button('Keep it');
  await until("$('ask').open && [...document.querySelectorAll('#ask button')].some((one) => one.innerText === 'Always this folder')");
  await button('Only now');
  await until("$('ask').open && document.querySelector('#ask .haks')");
  await calm();
  out.first = await rows();
  await button('Good');
  await until("document.querySelector('#tree .crew')");
  await until("[...document.querySelectorAll('#right .acts button')].some((one) => one.innerText === 'I work here')");
  out.ben = await tags();

  await button('I work here', '#right .acts');
  await asks('Somebody is at Hall already');
  out.asked = await run("return $('ask').innerText");
  await shot('with_crew_2');
  await button('I work there, too');
  await until("[...document.querySelectorAll('#right .acts button')].some((one) => one.innerText === 'I am done here')");
  await calm();
  out.both = await tags();
  await shot('with_crew_3');

  await tab('Advanced'); // she changes something there, and hears whose area it is
  await worked(() => run("{ const box = document.querySelector('.fields [data-label=Tag]'); box.value = 'GREAT_HALL'; box.dispatchEvent(new Event('change')); }"));
  out.told = await run("return $('notice').innerText");
  await calm();
  out.changed = await run("return $('undo').title");

  await run("$('file').click()");
  await until("$('ask').open && document.querySelector('.ways')");
  await button('Who works where');
  await until("$('ask').open && document.querySelector('#ask .haks')");
  out.list = await rows();
  await shot('with_crew_4');
  await button('I am done');
  await until("document.querySelectorAll('#ask .haks > div').length === 2");
  await calm();
  out.done = [await rows(), await tags()];
  await button('Good');
  out.undo = await run("return $('undo').title");
  return out;
});
