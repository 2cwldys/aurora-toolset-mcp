// The Search button of the preview page: a field that finds the pages of the wiki while somebody types, with a slip in the word, too. In a real browser, see test_page.py
import { drive } from './phone_browser.mjs';

const url = process.argv[5];

drive(async ({ call, run, until, shot }) => {
  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  await call('Page.navigate', { url });
  await until('document.documentElement.dataset.ready');
  await run("const real = window.fetch; let late = 2; window.fetch = (...what) => (String(what[0]).includes('find.json') && late-- > 0 ? Promise.resolve(new Response('', { status: 404 })) : real(...what))"); // twice the list isn't there yet
  await run("document.querySelector('[data-find]').click()");
  await until("document.activeElement?.tagName === 'INPUT' && document.activeElement.closest('dialog')");
  await call('Input.insertText', { text: 'tavren' });
  const answers = "document.activeElement.closest('dialog').querySelector('a')";
  await until(answers).catch(async (err) => { throw new Error(`${err.message} The field says: ${await run("return document.querySelector('.findbox')?.innerText")}`); });
  await shot('find');
  const found = await run("return [...document.activeElement.closest('dialog').querySelectorAll('a')].map((one) => [one.innerText, one.href, one.target])");
  await call('Input.insertText', { text: ' p' }); // p is a key of the page, and here it is a letter of the word
  return { found, typed: await run('return document.activeElement.value'), person: await run("return $('person').getAttribute('aria-pressed')") };
});
