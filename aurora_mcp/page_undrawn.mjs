// The preview page in a browser that can't draw when the page begins, and can a while later. See test_page.py
import { BLIND, drive } from './phone_browser.mjs';

drive(async ({ call, run, go, until }) => {
  const state = () => run("return { ready: document.documentElement.dataset.ready ?? '', on: $('notice').classList.contains('on'), says: $('notice').textContent, views: document.querySelectorAll('canvas#view').length }");
  await call('Page.addScriptToEvaluateOnNewDocument', { source: BLIND });
  await go(process.argv[5]);
  await until("$('notice')?.classList.contains('on')");
  const blind = await state();
  await run('window.blind = false');
  await until('document.documentElement.dataset.ready');
  return { blind, later: await state() };
});
