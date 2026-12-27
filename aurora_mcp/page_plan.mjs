// The plan of what somebody has on, in a real browser: in a wide window each place stands around the figure with its name, in a narrow one all of them are small beside it. A click says at once what lies there and asks for
// that thing alone, and the plan leads back to the whole. See test_page.py
import { drive } from './phone_browser.mjs';

const url = process.argv[5];

drive(async ({ call, run, until, shot, errors }) => {
  const size = (width, height) => call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await size(1280, 800);
  await call('Page.navigate', { url });
  await until("document.documentElement.dataset.ready && !$('plan').hidden");
  const seen = "[...document.querySelectorAll('#around button, #plan .grid button')].filter((one) => one.getClientRects().length)";
  const place = (name) => `${seen}.find((one) => one.title.startsWith('${name}'))`;
  const told = () => run("return $('plan').querySelector('.told').textContent");
  const press = (name) => run(`${place(name)}.click(); return $('plan').querySelector('.told').textContent`);  // in one step: a quick page shows the thing alone before a second question reaches it
  const lies = () => run(`const [panel, words, middle] = [$('about'), $('said'), $('view')].map((one) => one.getBoundingClientRect());
    return ${seen}.map((one) => { const box = one.getBoundingClientRect(); const over = (other) => box.left < other.right && other.left < box.right && box.top < other.bottom && other.top < box.bottom;
      return { title: one.title, says: one.innerText.trim(), side: Math.sign(box.left + box.width / 2 - middle.width / 2), free: box.left >= 0 && box.bottom <= innerHeight && !over(words) && !over($('tools').getBoundingClientRect()),
        onPanel: box.left >= panel.left - 1 && box.right <= panel.right + 1 && box.top >= panel.top - 1, offPanel: !over(panel), wide: box.width >= 14 }; })`);
  const out = { around: await lies(), first: await told(),
    drawn: await run(`const all = ${seen}.map((one) => one.querySelector('img')).filter(Boolean); await Promise.all(all.map((one) => one.decode().catch(() => {}))); return all.map((one) => one.naturalWidth > 0)`) };
  await shot('plan');
  await size(390, 844);
  out.narrow = await lies();
  await shot('plan_narrow');
  await size(1280, 800);
  out.empty = await press('Head');
  out.said = await press('Feet');
  await until("$('title').textContent.startsWith('Boots')");
  out.alone = { hidden: await run("return $('plan').hidden"), said: await told(), marked: await run(`return ${seen}.filter((one) => one.getAttribute('aria-pressed') === 'true').map((one) => one.title)`) };
  await shot('plan_alone');
  await run("$('plan').querySelector('.whole').click()");
  await until("$('title').textContent === 'Tom'");
  out.back = { button: await run("return Boolean($('plan').querySelector('.whole'))"), said: await told() };
  return { ...out, errors };
});
