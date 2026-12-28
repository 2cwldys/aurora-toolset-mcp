// The button of the preview page that plays all that is heard in an area. In a real browser that is muted, see test_page.py
import { drive } from './phone_browser.mjs';

const url = process.argv[5];

drive(async ({ call, run, until, shot, go }) => {
  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  await go(url);
  await until("document.documentElement.dataset.ready && !document.getElementById('hears').hidden");
  const says = (words) => until(`document.querySelector('.earshot').textContent.includes(${JSON.stringify(words)})`);
  const line = () => run("return document.querySelector('.earshot').hidden ? '' : document.querySelector('.earshot').textContent");
  const out = { before: await line() };
  for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key: 's', text: type === 'keyDown' ? 's' : undefined });
  await says('A tune');
  out.day = await line();
  await shot('ears');
  await run("document.querySelector('[data-light=night]').click()");
  await says('Wind');
  out.night = await line();
  await run("$('hears').click()");
  out.off = [await line(), await run("return $('hears').getAttribute('aria-pressed')")];
  return out;
});
