// Somebody looks for a file among all that there are, sees a picture and a model of the game, reads a script of a hak and opens a table from there. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, press, begin } = atHand({ call, run, shot }, 'with_allfiles');
  const out = {};
  const button = (words, where = '#ask') => run(`const one = [...document.querySelectorAll('${where} button')].find((one) => one.innerText === '${words}' && !one.disabled); if (!one) throw new Error('no button ${words}'); one.click();`);
  const rows = () => run("return [...document.querySelectorAll('#ask .pick button')].map((one) => one.innerText.replace(/\\s+/g, ' ').trim())");
  const has = (name) => `document.querySelector('#ask .pick [data-value="${name}"]')`;
  const find = (words) => run(`const find = document.querySelector('#ask [type=search]'); find.value = '${words}'; find.dispatchEvent(new Event('input'))`);
  const open = async (name) => { await run(`${has(name)}.click()`); await until(`document.querySelector('.onefile h3')?.innerText === '${name}'`); };
  const words = () => run("return document.querySelector('.onefile').innerText");
  const drawn = async () => { // whether something is to be seen in it, and it isn't one colour
    await until("document.querySelector('.onefile canvas')");
    return run("const its = document.querySelector('.onefile canvas'), dots = its.getContext('2d').getImageData(0, 0, its.width, its.height).data, seen = new Set(); for (let n = 0; n < dots.length; n += 404) if (dots[n - n % 4 + 3] > 60) seen.add(dots.slice(n - n % 4, n - n % 4 + 3).join()); return seen.size");
  };
  const files = async () => { await button('Haks', '#kit'); await until("$('ask').open && document.querySelector('.haks.mine > div')"); await button('All files'); await until("document.querySelector('.allfiles .pick button')"); };
  const kind = async (name) => { // what is there is counted anew with each search
    await until(`[...document.querySelectorAll('#ask select option')].some((one) => one.value === '${name}')`);
    await run(`const kinds = document.querySelector('#ask select'); kinds.value = '${name}'; kinds.dispatchEvent(new Event('change'))`);
  };
  await begin(process.argv[5]);

  await files();
  out.first = (await rows())[0];
  out.kinds = await run("return [...document.querySelectorAll('#ask select option')].map((one) => one.innerText)");
  await find('song OAK'); // every word counts, and capitals don't: "oak" alone finds each cloak
  await until(`${has('oak_song.nss')} && document.querySelectorAll('#ask .pick button').length < 9`);
  out.oak = await rows();
  await open('oak_song.nss');
  out.song = await words();
  await find('plc_chest1');
  await until(has('plc_chest1.mdl'));
  await open('plc_chest1.mdl');
  out.model = [await words(), await drawn()];
  await shot('with_allfiles_1');
  await find('');
  await kind('Pictures');
  await until("document.querySelector('#ask .pick button span').innerText.startsWith('picture')");
  await open(await run("return document.querySelector('#ask .pick button').dataset.value"));
  out.picture = await drawn();
  await shot('with_allfiles_2');
  out.fits = await run("const its = document.querySelector('#ask').getBoundingClientRect(); return its.left >= 0 && its.right <= innerWidth && its.bottom <= innerHeight && document.querySelector('#ask').scrollHeight <= document.querySelector('#ask').clientHeight + 1");
  await kind('Sounds and music');
  await until("document.querySelector('#ask .pick button span')?.innerText.startsWith('sound')");
  await open(await run("return document.querySelector('#ask .pick button').dataset.value"));
  await until("document.querySelector('.onefile .voices button')");
  out.sound = true;

  await button('Close');
  await files(); // as it was when it was shut
  out.kept = await run("return document.querySelector('#ask select').value");
  await kind('Tables');
  await until(has('lamps.2da'));
  await open('lamps.2da');
  await button('Open the table');
  await until("document.documentElement.dataset.shown === 'table:lamps' && document.querySelector('.grid .cells')");
  await calm();
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  await press('Escape');
  return out;
});
