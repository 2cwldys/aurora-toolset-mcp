// What can be made, in pictures: from the first page before any module is open, and from the File window, where a sentence goes into the box below the palette. In a real browser without a window, see
// test_by_hand.py
import { drive, goes } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, begin, screen } = atHand({ call, run, shot }, 'with_gallery');
  const out = {}, cards = "[...document.querySelectorAll('#ask .gallery button:not([hidden])')]";
  const press = (words, where = '#ask .answers') => run(`[...document.querySelectorAll('${where} button')].find((one) => one.innerText === '${words}').click()`);
  const drawn = "[...document.querySelectorAll('#ask img')].every((one) => one.complete && one.naturalWidth)";
  const seen = () => run(`return { title: document.querySelector('#ask h2').innerText, says: [...document.querySelectorAll('#ask .speeches li')].map((one) => [...one.children].map((part) => part.innerText)),
    link: document.querySelector('#ask a')?.href, wide: document.querySelector('#ask').scrollWidth <= document.querySelector('#ask').clientWidth }`);
  await screen(false);
  await goes(call)(url);
  await until("document.querySelector('#first .can')");
  out.about = await run("return [document.querySelector('#first .about').innerText, document.querySelectorAll('#first .about a').length]");
  await shot('with_gallery_first');
  await run("document.querySelector('#first .can').click()");
  await until(`${cards}.length`);
  await until(drawn);
  out.first = await run(`return ${cards}.map((one) => [...one.children].map((part) => part.innerText))`);
  await run("document.querySelector('#ask .gallery button').click()");
  await until("document.querySelector('#ask .speeches li')");
  out.before = await seen(); // no module is open, so there is no box for a sentence
  await press('Close');

  await begin(url);
  await run("$('file').click()");
  await until("$('ask').open");
  await run("[...document.querySelectorAll('#ask .ways button')].find((one) => one.innerText.startsWith('What you can make')).click()");
  await until(`${cards}.length`);
  const search = async (words) => { await run(`const box = document.querySelector('#ask input'); box.value = '${words}'; box.dispatchEvent(new Event('input'))`); return run(`return [${cards}.map((one) => one.dataset.page), !document.querySelector('#ask .note').hidden]`); };
  out.found = [await search('NOBODY else'), await search('zebra'), await search('')];
  await until(drawn);
  await shot('with_gallery');
  await run("document.querySelector('#ask [data-page=people]').click()");
  await until("document.querySelector('#ask .speeches li')");
  await until(drawn);
  out.people = await seen();
  await shot('with_gallery_people');
  await press('Back');
  await until(`${cards}.length`);
  await run("document.querySelector('#ask [data-page=people]').click()");
  await until("document.querySelector('#ask .speeches li')");
  await press('Use it here', '#ask .speeches');
  await until("!$('ask').open && $('wish').value && document.activeElement === $('wish')");
  out.wish = await run("return [$('wish').value, !$('say').hidden]");

  await screen(true);
  await run("$('file').click()");
  await until("$('ask').open");
  await run("[...document.querySelectorAll('#ask .ways button')].find((one) => one.innerText.startsWith('What you can make')).click()");
  await until(`${cards}.length`);
  await until(drawn);
  await shot('with_gallery_phone');
  await run("document.querySelector('#ask [data-page=people]').click()");
  await until("document.querySelector('#ask .speeches li')");
  await until(drawn);
  out.phone = (await seen()).wide;
  await shot('with_gallery_phone_people');
  return out;
});
