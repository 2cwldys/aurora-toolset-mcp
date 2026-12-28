// The Search button of the preview page: a field that finds the pages of the wiki while somebody types, with a slip in the word, too. In a real browser, see test_page.py
import { drive } from './phone_browser.mjs';

const url = process.argv[5];

drive(async ({ call, run, until, shot, go }) => {
  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  await go(url);
  await until('document.documentElement.dataset.ready');
  await run("const real = window.fetch; let late = 2; window.fetch = (...what) => (String(what[0]).includes('find.json') && late-- > 0 ? Promise.resolve(new Response('', { status: 404 })) : real(...what))"); // twice the list isn't there yet
  await run("document.querySelector('[data-find]').click()");
  await until("document.activeElement?.tagName === 'INPUT' && document.activeElement.closest('dialog')");
  await call('Input.insertText', { text: 'tavren' });
  const answers = "document.activeElement.closest('dialog').querySelector('a')";
  await until(answers).catch(async (err) => { throw new Error(`${err.message} The field says: ${await run("return document.querySelector('.findbox')?.innerText")}`); });
  await shot('find');
  const found = await run("return [...document.activeElement.closest('dialog').querySelectorAll('a')].map((one) => [one.innerText, one.href, one.target])");
  await run("document.querySelector('.findbox .finder a').click()"); // the page itself opens in the same window
  const book = "document.querySelector('.findbox .book')";
  await until(`${book}?.querySelector('article h1') && ${book}.querySelector('img').naturalWidth > 0`);
  await shot('find_page');
  const buttons = await run(`return [...${book}.querySelectorAll('article button')].map((one) => one.textContent)`), box = [];
  for (const which of ['td .does', 'li .does']) {
    await run(`${book}.querySelector('${which}').click()`);
    box.push(await run("return [$('words').value, document.activeElement.id, document.querySelector('.findbox').open]"));
    await run("document.querySelector('[data-find]').click()");
    await run("document.querySelector('.findbox .finder a').click()");
  }
  await run(`${book}.querySelector('.way .does').click()`);
  await until("document.activeElement?.closest('.finder')");
  await run("const its = document.activeElement; its.value = 'tavren'; its.setSelectionRange(6, 6)");
  await call('Input.insertText', { text: ' p' }); // p is a key of the page, and here it is a letter of the word
  return { found, buttons, box, typed: await run('return document.activeElement.value'), person: await run("return $('person').getAttribute('aria-pressed')") };
});
