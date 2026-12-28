// The preview page when one of its parts doesn't come at first, and then when the scene doesn't. See test_page.py
import { drive } from './phone_browser.mjs';

const [url, scene] = process.argv.slice(5);

drive(async ({ call, run, go, until }) => {
  const blocked = (...urls) => call('Network.setBlockedURLs', { urls });
  await call('Network.enable');
  await blocked('*page/flags.js*');
  await go(url);
  await until("location.protocol === 'http:' && sessionStorage.getItem('tries') && !document.documentElement.dataset.ready && $('title').textContent === 'Nothing here yet'");
  await blocked();
  await until('document.documentElement.dataset.ready');
  const out = { late: await run('return document.documentElement.dataset.ready'), left: await run("return sessionStorage.getItem('tries')") };

  await blocked(`*scenes/${scene}.json*`);
  await run("sessionStorage.clear(); location.reload()");
  await until("performance.getEntriesByType('resource').some((one) => one.name.includes('/scenes/')) && !document.documentElement.dataset.ready");
  await blocked();
  await until('document.documentElement.dataset.ready');
  return { ...out, then: await run('return document.documentElement.dataset.ready') };
});
