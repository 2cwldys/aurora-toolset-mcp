// A real browser without a window, with a phone's screen and a finger, for the tests of the page for the phone (phone_taps.mjs, phone_list.mjs)
import { spawn } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

export const sleep = (ms) => new Promise((done) => { setTimeout(done, ms); });
/** Never the clipboard of whoever runs the tests */
export const NOTHING = '<script>navigator.clipboard && (navigator.clipboard.writeText = async () => { throw new Error("no"); }); document.execCommand = () => false;</script>';

/** Starts it, does the work, and tells as JSON what that returns. work({call, run, until, touch, shot, open, type, errors}) */
export async function drive(work) {
  const [program, folder, pictures = ''] = process.argv.slice(2);
  const browser = spawn(program, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${join(folder, 'browser')}`, '--mute-audio', '--no-first-run', '--disable-extensions', '--disable-sync', '--allow-file-access-from-files', 'about:blank'],
    { stdio: ['ignore', 'ignore', 'pipe'], windowsHide: true });
  let code = 1;
  const late = setTimeout(() => { console.error('it took too long'); browser.kill(); process.exit(1); }, 100000);
  try {
    const port = await new Promise((done, failed) => {
      let text = '';
      browser.on('exit', () => failed(new Error(`the browser ended: ${text.slice(-400)}`)));
      browser.stderr.on('data', (part) => { text += part; const hit = text.match(/ws:\/\/[^:]+:(\d+)/); if (hit) done(hit[1]); });
    });
    let tab;
    while (!(tab = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(({ type }) => type === 'page'))) await sleep(50);
    const line = new WebSocket(tab.webSocketDebuggerUrl);
    await new Promise((done) => { line.onopen = done; });
    const [waiting, errors] = [new Map(), []];
    line.onmessage = ({ data }) => {
      const told = JSON.parse(data);
      waiting.get(told.id)?.(told.result ?? told);
      if (told.method === 'Runtime.exceptionThrown') errors.push(told.params.exceptionDetails.exception?.description ?? told.params.exceptionDetails.text);
    };
    let number = 0;
    const call = (method, params = {}) => new Promise((done) => { number += 1; waiting.set(number, done); line.send(JSON.stringify({ id: number, method, params })); });
    const run = async (what) => {
      const got = await call('Runtime.evaluate', { expression: `(async () => { const $ = (id) => document.getElementById(id); ${what} })()`, awaitPromise: true, returnByValue: true });
      if (got.exceptionDetails) throw new Error(`${what}: ${got.exceptionDetails.exception?.description}`);
      return got.result?.value;
    };
    const until = async (what) => { for (let n = 0; n < 200; n += 1) { if (await run(`return Boolean(${what})`)) return; await sleep(50); } throw new Error(`never: ${what}`); };
    const touch = (type, x, y) => call('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y }] });
    const shot = async (name) => { if (pictures) writeFileSync(join(pictures, `${name}.png`), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64')); };
    /** there: what is on the page when it is ready */
    const open = async (name, there = 'true') => {
      await call('Page.navigate', { url: pathToFileURL(join(folder, name)).href });
      await sleep(200);
      await until(`document.documentElement.dataset.ready && ${there}`);
    };
    for (const domain of ['Runtime', 'Page']) await call(`${domain}.enable`);
    await call('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
    await call('Emulation.setTouchEmulationEnabled', { enabled: true });
    console.log(JSON.stringify({ ...await work({ call, run, until, touch, shot, open, type: (text) => call('Input.insertText', { text }) }), errors }));
    code = 0;
    await call('Browser.close');
  } catch (err) {
    console.error(err);
  } finally {
    clearTimeout(late);
    browser.kill();
  }
  process.exitCode = code;
  setTimeout(() => process.exit(code), 500);
}
