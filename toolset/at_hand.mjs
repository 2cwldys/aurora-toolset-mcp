// What the tests of the window have at hand, see with_ground.mjs and with_colors.mjs. On a slow computer a sign that comes and goes is over before anybody looks: so they wait for what stays, and count
// how often the page began to work. AURORA_SLOW_BROWSER=6 makes the browser here as slow, see phone_browser.mjs
import { sleep } from '../aurora_mcp/phone_browser.mjs';

export function atHand({ call, run, shot }, name) {
  const until = async (what, seconds = 60) => {
    for (const end = Date.now() + seconds * 1000; Date.now() < end; await sleep(50)) if (await run(`return Boolean(${what})`)) return;
    await shot(`${name}_stuck`);
    throw new Error(`never: ${what}. The page says: ${await run("return [$('work'), $('notice'), $('hint'), $('undo')].map((one) => one.textContent || one.title).join(' / ')")}`);
  };
  const calm = async () => { await sleep(50); await until("!$('work').classList.contains('busy')"); };
  /** Does something that sets the page to work, and waits until that is done */
  const worked = async (act) => {
    await calm(); // while it is still busy with what was before, nothing begins
    const before = await run('return window.began');
    await act();
    await until(`window.began > ${before}`);
    await calm();
  };
  const press = async (key) => { for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key }); };
  const mouse = (type, [x, y], more = {}) => call('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' && !more.buttons ? 'none' : 'left', clickCount: 1, ...more });
  /** The screen of a phone that is held upright, or a window on a desk */
  const screen = async (phone) => {
    await call('Emulation.setTouchEmulationEnabled', { enabled: phone });
    await call('Emulation.setDeviceMetricsOverride', phone ? { width: 390, height: 844, deviceScaleFactor: 2, mobile: true } : { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  };
  /** The window of the module "yard", with its hall in the picture */
  const begin = async (url, phone = false) => {
    await screen(phone);
    await call('Page.navigate', { url });
    await until('document.documentElement?.dataset.ready');
    await run("window.began = 0; new MutationObserver((all) => { window.began += all.filter((one) => !/\\bbusy\\b/.test(one.oldValue ?? '')).length; }).observe($('work'), { attributes: true, attributeFilter: ['class'], attributeOldValue: true })");
    await run("[...document.querySelectorAll('#first .rows button')].find((one) => one.innerText.startsWith('yard')).click()");
    await until("document.documentElement?.dataset.shown === 'area:hall'");
    await calm();
  };
  return { until, calm, worked, press, mouse, begin, screen };
}
