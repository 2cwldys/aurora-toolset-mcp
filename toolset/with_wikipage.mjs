// A page of the wiki is read in the window, one goes on to another and back, and its examples are tried in the module that is open. In a real browser without a window, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, begin, calm } = atHand({ call, run, shot }, 'with_wikipage');
  const out = {};
  const book = "document.querySelector('.findbox .book')";
  const at = () => run(`return ${book}.querySelector('.way b').textContent`);
  const press = (words, inside = book) => run(`const one = [...${inside}.querySelectorAll('button')].find((its) => its.textContent === '${words}'); if (!one) throw new Error('no button ${words}'); one.click()`);
  const answers = () => run("return [$('ask').querySelector('h2').textContent, $('ask').innerText]");
  await begin(process.argv[5]);
  await run("window.opened = []; window.open = (...what) => { window.opened.push(what[0]); return null; }");
  await run("[...document.querySelectorAll('button')].find((one) => one.innerText.trim() === 'Help').click()");
  await until("document.activeElement?.closest('.findbox')");
  await call('Input.insertText', { text: 'tavern' });
  await until("document.querySelector('.findbox .finder a')");
  await run("document.querySelector('.findbox .finder a').click()");
  await until(`${book}?.querySelector('article h1')`);
  await until(`${book}.querySelector('img').naturalWidth > 0`);
  out.page = await run(`const page = ${book}.querySelector('article');
    return { title: document.title, heads: [...page.querySelectorAll('h1, h2')].map((one) => [one.dataset.part, one.textContent]), first: page.querySelector('p').innerText, cells: [...page.querySelectorAll('td')].map((one) => one.innerText),
      list: [...page.querySelectorAll('ol > li')].length, inner: [...page.querySelectorAll('ol li li')].map((one) => one.textContent), quote: page.querySelector('blockquote').innerText.trim(), closed: page.querySelector('details').open,
      bad: [page.querySelectorAll('script, [onerror], [id]').length, [...page.querySelectorAll('a')].find((one) => one.textContent === 'no').getAttribute('href')],
      links: [...page.querySelectorAll('p a')].slice(0, 3).map((one) => [one.textContent, one.getAttribute('href'), one.target]), buttons: [...page.querySelectorAll('button')].map((one) => one.textContent),
      picture: page.querySelector('img').alt, wide: document.querySelector('.findbox').scrollWidth <= document.querySelector('.findbox').clientWidth }`);
  await shot('with_wikipage');
  await run(`[...${book}.querySelectorAll('article a')].find((one) => one.textContent === 'harbor').click()`);
  await until(`${book}.querySelector('.way b').textContent.startsWith('Ships')`);
  out.part = await run(`const its = ${book}.querySelector('[data-part=boats]').getBoundingClientRect(), box = ${book}.querySelector('.leaf').getBoundingClientRect(); return its.top >= box.top - 1 && its.bottom <= box.bottom + 1`);
  await press('Back');
  out.back = await at();
  await press('Back');
  out.search = await run("return [document.querySelector('.findbox').classList.contains('reads'), document.activeElement.value]");
  await run("document.querySelector('.findbox .finder a').click()");
  await until(`${book}.querySelector('article h1')?.textContent.startsWith('A tavern')`);

  await run(`${book}.querySelector('pre + .does').click()`); // what only looks says it at once
  await until("$('ask').open");
  out.asks = [...await answers(), await run("return [...$('ask').querySelectorAll('select, input')].map((one) => [one.name, one.value, one.options?.length ?? 0])")];
  await run("$('ask').querySelector('button.first').click()");
  await until("$('ask').open && $('ask').querySelector('.answer')");
  await calm();
  out.looked = await answers();
  await shot('with_wikipage_answer');
  await run("$('ask').querySelector('button.first').click()");

  await run(`${book}.querySelector('li .does').click()`); // what is new is shown first
  await until("$('ask').open && $('ask').querySelector('[name=who]')");
  await run("$('ask').querySelector('[name=who]').value = 'a cook with red hair'");
  await run("$('ask').querySelector('button.first').click()");
  await until("!$('shown').hidden || $('ask').open");
  await calm();
  out.shown = [await run("return $('shown').hidden"), await run("return document.querySelector('.findbox').open"), await run("return [...document.querySelectorAll('#tree .row')].length")];
  await sleep(200);
  out.front = await run("const { x, y, width, height } = $('tools').getBoundingClientRect(); return [document.elementFromPoint(x + width / 2, y + height / 2).id, $('notice').classList.contains('on') ? getComputedStyle($('notice')).zIndex : '3']"); // the bar below the area lies under the page, and a line about it doesn't
  await shot('with_wikipage_shown');
  out.opened = await run('return window.opened');
  return out;
});
