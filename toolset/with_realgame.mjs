// The module in the real game: the button behind "Hand over" and behind "File". The game here is a small program that writes down how it was started. In a real browser without a window, see test_by_hand.py
import { writeFile } from 'node:fs/promises';
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5], folder = process.argv[3];

drive(async ({ call, run, shot }) => {
  const { until, begin, screen } = atHand({ call, run, shot }, 'with_realgame');
  const out = {};
  const press = async (words) => { const its = `[...document.querySelectorAll('#ask button')].find((one) => (one.querySelector('b') ?? one).innerText === '${words}')`; await until(its); await run(`${its}.click()`); };
  const asks = async (title) => { await until(`document.querySelector('#ask h2')?.innerText === '${title}'`); return run("return $('ask').innerText"); };
  const told = async () => { await until("$('notice').innerText.startsWith('The game starts')"); return run("const said = $('notice').innerText; $('notice').innerText = ''; return said"); };
  await begin(url);
  await run("$('hand').click()");
  out.hand = await asks('Hand over');
  await press('Play it in the game');
  out.asks = await asks('Play it in the game');
  await shot('with_realgame');
  await press('Back');
  await asks('Hand over');
  await press('Play it in the game');
  await asks('Play it in the game');
  await press('Play it');
  out.first = await told();
  await run("$('file').click()");
  await press('Play it in the game');
  await asks('Play it in the game');
  await screen(true);
  out.phone = await run("return $('ask').scrollWidth <= $('ask').clientWidth");
  await shot('with_realgame_phone');
  await screen(false);
  await press('Choose a character');
  out.second = await told();
  // The game goes through it by itself. That of the test has no window, so its answer gets a picture on its way here
  await run(`const { fetch } = window; window.fetch = async (...its) => {
    const got = await fetch(...its);
    if (!String(its[1]?.body).includes('"how":"check"')) return got;
    const all = await got.json(), drawn = Object.assign(document.createElement('canvas'), { width: 1688, height: 700 }), pen = drawn.getContext('2d');
    window.walked = all.pictures.length;
    pen.fillStyle = '#31506b'; pen.fillRect(0, 0, 1688, 700);
    return new Response(JSON.stringify({ ...all, pictures: [drawn.toDataURL('image/jpeg')] }));
  }`);
  const tests = async (title) => {
    await run("$('file').click()");
    await press('Play it in the game');
    await press('Test it for me');
    await until("$('work').innerText.startsWith('The game goes through')");
    await asks(title);
    await until("document.querySelector('#ask .walked')?.naturalWidth === 1688");
    return run(`const list = (its) => [...document.querySelectorAll('#ask ' + its + ' li')].map((one) => one.innerText), box = $('ask'), sheet = document.querySelector('#ask .walked').getBoundingClientRect();
      return { said: box.innerText, wrong: list('.wrong'), well: list('.well'), own: walked, fits: box.scrollWidth <= box.clientWidth && sheet.width > box.clientWidth * 0.8 && sheet.right <= box.getBoundingClientRect().right }`);
  };
  out.tests = await tests('All of it is there');
  await shot('with_realgame_tests');
  await screen(true);
  out.small = await run("return $('ask').scrollWidth <= $('ask').clientWidth && document.querySelector('#ask .answers').getBoundingClientRect().height > 0");
  await shot('with_realgame_tests_phone');
  await screen(false);
  await press('Good');
  await writeFile(`${folder}/breaks.txt`, 'yes'); // from now on the game ends before it is through
  out.breaks = await tests('The game found something');
  await shot('with_realgame_breaks');
  await press('Back');
  await asks('Play it in the game');
  return out;
});
