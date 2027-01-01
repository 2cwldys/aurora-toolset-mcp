// A real browser without a window, with a phone's screen and a finger, for the tests of the page for the phone (phone_taps.mjs, phone_list.mjs)
import { spawn } from 'node:child_process';
import { rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

export const sleep = (ms) => new Promise((done) => { setTimeout(done, ms); });
/** For Page.addScriptToEvaluateOnNewDocument: a browser that can't draw until window.blind is false, as right after its drawing program has fallen */
export const BLIND = `window.blind = true; const real = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (kind, ...more) { return window.blind && kind.startsWith('webgl') ? null : real.call(this, kind, ...more); };`;
/** Never the clipboard of whoever runs the tests */
export const NOTHING = '<script>navigator.clipboard && (navigator.clipboard.writeText = async () => { throw new Error("no"); }); document.execCommand = () => false;</script>';

/** AURORA_NO_CARD=1 draws without the graphics card, as on GitHub: a picture takes so long there that a click comes before the next one. Together with AURORA_SLOW_BROWSER=6 it is as slow as that.
 * How much longer than here everything may take: on GitHub two of these programs share a slow computer, which stood still for 40 s once, and nothing was wrong */
const LONGER = process.env.CI ? 3 : 1;

/** AURORA_MADE_UP_MICROPHONE=1: a page that asks for the microphone gets one that only exists in this browser, and that beeps. Else it gets none at all: no test ever listens to the person at this computer */

/** Something never answered. "It took too long" helped nobody, so it says what was waited for */
export class Stuck extends Error {}

export function within(seconds, what, promise) {
  let clock;
  const late = new Promise((_, failed) => { clock = setTimeout(() => failed(new Stuck(`${what}: nothing came for ${seconds} s`)), seconds * 1000); });
  return Promise.race([promise, late]).finally(() => clearTimeout(clock));
}

/** Once more with another browser if the first one got stuck. What is really wrong comes again, and both are told */
export async function twice(one) {
  try {
    return await one(1);
  } catch (err) {
    if (!(err instanceof Stuck)) throw err;
    console.error(`${err.message}\nOnce more with another browser.`);
    return one(2);
  }
}

/** Opens a page. Why it can't be loaded is only said in the answer: whoever doesn't read it waits for something that never comes */
export const goes = (call) => async (url) => {
  const { errorText } = await call('Page.navigate', { url });
  if (errorText) throw new Stuck(`The browser couldn't open its page: ${errorText}`);
};

/** What stands there now, for a report: its title, and these parts of it. Not every page has all of them, and the report must not break on that */
export const tells = (run) => async (...parts) => {
  const seen = await run(`return [document.title, ...${JSON.stringify(parts)}.map((id) => $(id)?.innerText || $(id)?.title)].filter(Boolean).join(' / ')`).catch((err) => err.message);
  return seen || 'nothing, it is empty';
};

/** Starts it, does the work, and tells as JSON what that returns. seconds: how long all of it may take. AURORA_ONE_BROWSER=240: so many seconds, and no second browser, for what the first one did to the
 * program behind the page is still there. It ends with 75 then, and whoever began it begins all of it anew.
 * work({call, run, go, says, until, touch, shot, open, type, errors}) */
export async function drive(work, seconds = 130 * LONGER) {
  let code = 0;
  const own = Number(process.env.AURORA_ONE_BROWSER);
  try {
    console.log(JSON.stringify(await (own ? once(work, 1, own) : twice((turn) => once(work, turn, seconds)))));
  } catch (err) {
    console.error(err);
    code = own && err instanceof Stuck ? 75 : 1;
  }
  process.exitCode = code;
  setTimeout(() => process.exit(code), 500);
}

async function once(work, turn, seconds) {
  const [program, folder, pictures = ''] = process.argv.slice(2);
  const browser = spawn(program, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${join(folder, `browser${turn}`)}`, '--mute-audio', '--no-first-run', '--disable-extensions', '--disable-sync', '--disable-gpu-watchdog', '--allow-file-access-from-files', ...(process.env.AURORA_NO_CARD ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] : []), ...(process.env.AURORA_MADE_UP_MICROPHONE ? ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'] : ['--deny-permission-prompts']), 'about:blank'],
    { stdio: ['ignore', 'ignore', 'pipe'], windowsHide: true });
  const gone = new Promise((done) => { for (const how of ['exit', 'error']) browser.once(how, done); });
  let [text, kind, close] = ['', 'no browser yet', async () => {}];
  let broke;
  const broken = new Promise((_, failed) => { broke = (what) => failed(new Stuck(what)); }); // nobody else answers what the page was asked then
  browser.on('exit', (code, signal) => broke(`The browser ended by itself, ${code ?? signal}`));
  browser.on('error', (err) => broke(`The browser didn't start, ${err.message}`));
  const all = async () => {
    const port = await within(45, 'Where the browser listens', new Promise((done) => {
      browser.stderr.on('data', (part) => { text += part; const hit = text.match(/ws:\/\/[^:]+:(\d+)/); if (hit) done(hit[1]); });
    }));
    kind = (await within(45, 'The name of the browser', fetch(`http://127.0.0.1:${port}/json/version`).then((got) => got.json()))).Browser;
    const first = async () => { for (;;) { const tab = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(({ type }) => type === 'page'); if (tab) return tab; await sleep(50); } };
    const line = new WebSocket((await within(45, 'The first page of the browser', first())).webSocketDebuggerUrl);
    await within(45, 'The line to that page', new Promise((done) => { line.onopen = done; }));
    const [waiting, errors, logged] = [new Map(), [], []];
    line.onmessage = ({ data }) => {
      const told = JSON.parse(data);
      waiting.get(told.id)?.(told.result ?? told);
      if (told.method === 'Inspector.targetCrashed') broke('The page crashed');
      if (told.method === 'Log.entryAdded' && told.params.entry.level === 'error') logged.push(`${told.params.entry.text} ${told.params.entry.url ?? ''}`.trim());
      if (told.method === 'Runtime.consoleAPICalled' && String(told.params.args[0]?.value).startsWith('UNDRAWN: ')) broke('This browser can\'t draw'); // see onceItDraws() in world.js
      if (told.method === 'Runtime.exceptionThrown') errors.push(told.params.exceptionDetails.exception?.description ?? told.params.exceptionDetails.text);
    };
    let number = 0;
    const call = (method, params = {}) => within(45, `${method} ${JSON.stringify(params).slice(0, 300)}`, new Promise((done) => { number += 1; waiting.set(number, done); line.send(JSON.stringify({ id: number, method, params })); }));
    const run = async (what) => {
      const got = await call('Runtime.evaluate', { expression: `(async () => { const $ = (id) => document.getElementById(id); ${what} })()`, awaitPromise: true, returnByValue: true });
      if (got.exceptionDetails) throw new Error(`${what}: ${got.exceptionDetails.exception?.description}${run.trouble?.() ?? ''}`); // "Failed to fetch" alone doesn't say why, the browser's own log does
      return got.result?.value;
    };
    /** Whether it is so by now. While the browser goes to another page there is nothing to ask for a moment, not even a document: that is "not yet" and no fault */
    const now = (what) => run(`return Boolean(${what})`).catch((err) => { if (err instanceof Stuck) throw err; return err.message; });
    const until = async (what, seconds = 40 * LONGER) => {
      let said = false;
      for (const end = Date.now() + seconds * 1000; Date.now() < end; await sleep(50)) if ((said = await now(what)) === true) return;
      throw new Error(`never: ${what}${said ? `. ${said}` : ''}. The page says: ${await says('state', 'note', 'title', 'notice')}${run.trouble()}`);
    };
    const [go, says] = [goes(call), tells(run)];
    /** What went wrong in the page so far, for a report: a page that stays empty doesn't say why */
    run.trouble = () => [...errors, ...logged].slice(-6).map((one) => `\nIn the page: ${one.slice(0, 600)}`).join('');
    const touch = (type, x, y) => call('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y }] });
    const shot = async (name) => { if (pictures) writeFileSync(join(pictures, `${name}.png`), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64')); };
    /** there: what is on the page when it is ready */
    const open = async (name, there = 'true') => {
      await go(pathToFileURL(join(folder, name)).href);
      await sleep(200);
      await until(`document.documentElement?.dataset.ready && ${there}`);
    };
    close = () => call('Browser.close');
    for (const domain of ['Inspector', 'Runtime', 'Log', 'Page']) await call(`${domain}.enable`);
    await call('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
    await call('Emulation.setTouchEmulationEnabled', { enabled: true });
    if (Number(process.env.AURORA_SLOW_BROWSER) > 1) await call('Emulation.setCPUThrottlingRate', { rate: Number(process.env.AURORA_SLOW_BROWSER) }); // 6 is about as slow as GitHub's Windows
    return { ...await work({ call, run, go, says, now, until, touch, shot, open, type: (words) => call('Input.insertText', { text: words }) }), errors };
  };
  try {
    return await within(seconds, 'All of it together', Promise.race([all(), broken]));
  } catch (err) {
    if (err instanceof Stuck) err.message += ` (${kind}: ${text.trim().slice(-400)})`;
    throw err;
  } finally {
    await Promise.race([close(), sleep(3000)]).catch(() => {});
    browser.kill();
    await Promise.race([gone, sleep(3000)]);
    await cleared(join(folder, `browser${turn}`));
  }
}

/** The browser's own folder, as soon as nobody holds a file of it: its helpers end a moment after it. On a crowded computer that took longer than five seconds. Whoever removes the folder around it then finds it gone */
async function cleared(own) {
  for (let n = 0; n < 300; n += 1) {
    try { rmSync(own, { recursive: true, force: true }); return; } catch { await sleep(100); }
  }
}
