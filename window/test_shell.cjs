// electron.exe test_shell.cjs ANSWER.json [PICTURE.png]: does the window's frame keep what it promises? It is never shown for this. test_window.py starts it, see there.
const { app, BrowserWindow } = require('electron');
const { writeFileSync } = require('node:fs');

const [answer, picture] = process.argv.slice(process.argv.findIndex((one) => one.endsWith('test_shell.cjs')) + 1);
const done = (found) => { writeFileSync(answer, JSON.stringify(found)); app.exit(0); };
const wait = (ms) => new Promise((then) => setTimeout(then, ms));
const calls = [];
for (const name of ['show', 'maximize', 'focus', 'flashFrame']) BrowserWindow.prototype[name] = function called(...given) { calls.push([name, ...given]); };
process.on('uncaughtException', (err) => done({ fault: String(err?.stack ?? err) }));
process.on('unhandledRejection', (err) => done({ fault: String(err?.stack ?? err) }));
setTimeout(() => done({ fault: 'it took too long' }), 40000);

app.commandLine.appendSwitch('use-fake-device-for-media-stream'); // a microphone that is made up: nobody at this computer is listened to
require('./shell/main.cjs');

app.on('browser-window-created', (_, window) => {
  if (window !== BrowserWindow.getAllWindows().at(-1) || BrowserWindow.getAllWindows().length > 1) return;
  const contents = window.webContents, page = process.env.AURORA_PAGE, run = (words) => contents.executeJavaScript(words, true);
  contents.once('did-finish-load', async () => {
    const found = { address: contents.getURL() === page, visible: window.isVisible() };
    for (let n = 0; n < 50 && !(await run('document.documentElement.dataset.ready ?? ""')); n += 1) await wait(100);
    found.ready = await run('document.documentElement.dataset.ready ?? ""');
    found.inside = await run("[typeof require, typeof process, typeof __dirname, typeof Buffer].join()");
    found.bar = await run("[Math.round(innerWidth - parseFloat(getComputedStyle(document.getElementById('bar')).paddingRight)), innerWidth, navigator.windowControlsOverlay?.visible]");
    found.opened = await run(`String(window.open(${JSON.stringify(page)}))`);
    found.asks = await run("Notification.requestPermission()");
    const media = (what) => run(`navigator.mediaDevices.getUserMedia(${what}).then((one) => { for (const track of one.getTracks()) track.stop(); return 'heard'; }, (err) => err.name)`);
    found.hears = [await media('{ audio: true }'), await media('{ video: true }'), await media('{ audio: true, video: true }')];
    await run("location.href = 'http://localhost:9/away'; new Promise((then) => setTimeout(then, 400))");
    found.stays = contents.getURL() === page;
    found.windows = BrowserWindow.getAllWindows().length;
    // a page without any rules of its own gets no further either, and nor does a frame in it. "localhost" stands for all that is not this computer's 127.0.0.1
    const other = new BrowserWindow({ show: false }), away = page.replace('127.0.0.1', 'localhost');
    found.internet = await other.loadURL(away).then(() => 'reached', (err) => err.code);
    await other.loadURL(`data:text/html,<iframe src="${away}"></iframe><iframe src="${page}page/icon.svg"></iframe>`);
    await wait(400);
    found.frames = other.webContents.mainFrame.frames.map((frame) => frame.url.replace(page, ''));
    other.destroy();
    await run("document.title = '? Aurora'");
    await wait(300);
    found.calls = calls;
    if (picture) writeFileSync(picture, (await contents.capturePage()).toPNG());
    window.emit('close', {});
    done(found);
  });
});
