// What the tests of the window have at hand, see with_ground.mjs and with_colors.mjs. On a slow computer a sign that comes and goes is over before anybody looks: so they wait for what stays, and count
// how often the page began to work. AURORA_SLOW_BROWSER=6 makes the browser here as slow, see phone_browser.mjs
import { goes, sleep, tells } from '../aurora_mcp/phone_browser.mjs';

export function atHand({ call, run, shot }, name) {
  const [go, says] = [goes(call), tells(run)];
  const until = async (what, seconds = Number(process.env.STUCK_AFTER ?? (process.env.CI ? 120 : 60))) => {
    for (const end = Date.now() + seconds * 1000; Date.now() < end; await sleep(50)) if (await run(`return Boolean(${what})`)) return;
    await shot(`${name}_stuck`);
    throw new Error(`never: ${what}. The page says: ${await says('work', 'notice', 'hint', 'undo', 'ask')}. No answer so far to: ${await run("return [...window.asks ?? []].join(', ') || 'nothing'")}`);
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
  /** Chooses it in the tree, and waits for its own page at the right, with this tab in front: the page of what was chosen before may have a tab of the same name */
  const opens = async (key, tab) => {
    await run(`document.querySelector('#tree [data-key="${key}"]').click()`);
    await until(`$('right').dataset.of === '${key}'`);
    await calm();
    if (tab) await run(`[...document.querySelectorAll('#right .tabs button')].find((one) => one.innerText === '${tab}').click()`);
  };
  const press = async (key) => { for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key }); };
  const mouse = (type, [x, y], more = {}) => call('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' && !more.buttons ? 'none' : 'left', clickCount: 1, ...more });
  /** The window of the module "yard", with its hall in the picture */
  const begin = async (url) => {
    await call('Emulation.setTouchEmulationEnabled', { enabled: false });
    await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
    await go(url);
    await until('document.documentElement?.dataset.ready');
    await run("const real = window.fetch; window.asks = new Set(); window.fetch = async (what, ...more) => { const one = Object(`${what} ${String(more[0]?.body ?? '').slice(0, 120)}`); asks.add(one); try { return await real(what, ...more); } finally { asks.delete(one); } }"); // whoever gets stuck says what it waits for
    await run("window.began = 0; new MutationObserver((all) => { window.began += all.filter((one) => !/\\bbusy\\b/.test(one.oldValue ?? '')).length; }).observe($('work'), { attributes: true, attributeFilter: ['class'], attributeOldValue: true })");
    await run("[...document.querySelectorAll('#first .rows button')].find((one) => one.innerText.startsWith('yard')).click()");
    await until("document.documentElement?.dataset.shown === 'area:hall'");
    await calm();
  };
  return { until, calm, worked, opens, press, mouse, begin };
}
