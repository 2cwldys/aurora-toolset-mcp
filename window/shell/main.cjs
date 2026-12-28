// The window of the local agent as a program of its own, with Electron. window.py starts it and tells it the address of its page.
// It is only a frame: the page is the same as in a browser, and can't reach Node or Electron. Nothing but pages of this computer can be shown or asked for in it,
// so whatever a page, a module or a model may say, it doesn't come to the internet from here, and no other window or program opens.
const { app, BrowserWindow, Menu, screen, session } = require('electron');
const { readFileSync, writeFileSync } = require('node:fs');
const { join } = require('node:path');

const page = new URL(process.env.AURORA_PAGE); // our own page, with its secret
const keeps = process.env.AURORA_KEEPS; // the folder for what a browser keeps, and for the place of the window
const ours = (address) => { try { return new URL(address).origin === page.origin; } catch { return false; } };
const near = (address) => /^(http:\/\/127\.0\.0\.1:\d+\/|data:|blob:http:\/\/127\.0\.0\.1:|about:blank$)/.test(address);

const hears = (address) => { try { const { protocol, hostname } = new URL(address); return protocol === 'http:' && hostname === '127.0.0.1'; } catch { return false; } };

app.setPath('userData', keeps);
app.setAppUserModelId('aurora-toolset-mcp.window'); // else the bar of Windows shows it as Electron
app.enableSandbox();
Menu.setApplicationMenu(null);

app.on('web-contents-created', (_, contents) => {
  contents.on('will-frame-navigate', (event) => { if (!(event.isMainFrame ? ours : near)(event.url)) event.preventDefault(); });
  contents.on('will-attach-webview', (event) => event.preventDefault());
  contents.setWindowOpenHandler(() => ({ action: 'deny' }));
});

const place = join(keeps, 'place.json');
function placed() { // where it was last time, if there is still a screen
  try {
    const { x, y, width, height, large } = JSON.parse(readFileSync(place, 'utf8'));
    const all = screen.getDisplayMatching({ x, y, width, height }).workArea;
    if (x < all.x + all.width - 80 && x + width > all.x + 80 && y >= all.y - 10 && y < all.y + all.height - 80) return { x, y, width, height, large };
  } catch { /* the first time */ }
  const { width, height } = screen.getPrimaryDisplay().workAreaSize;
  return { width: Math.min(1480, width - 60), height: Math.min(940, height - 60) };
}

app.whenReady().then(() => {
  const all = session.defaultSession;
  all.webRequest.onBeforeRequest((asked, answer) => answer({ cancel: !near(asked.url) }));
  // the microphone for a page of this computer, after its button was pressed (previewer/page/speak.js). No camera, and nothing else that a page can ask for
  all.setPermissionRequestHandler((_, what, answer, { requestingUrl = '', mediaTypes = [] } = {}) => answer(what === 'media' && hears(requestingUrl) && mediaTypes.length > 0 && mediaTypes.every((kind) => kind === 'audio')));
  all.setPermissionCheckHandler((_, what, from, { mediaType } = {}) => what === 'media' && mediaType === 'audio' && hears(from));
  all.on('will-download', (event) => event.preventDefault());

  const { large, ...where } = placed();
  const window = new BrowserWindow({
    ...where, minWidth: 420, minHeight: 420, show: false, title: 'Aurora', backgroundColor: '#0e1016', icon: join(__dirname, 'icon.png'),
    titleBarStyle: 'hidden', titleBarOverlay: { color: '#0e1016', symbolColor: '#a3a9b8', height: 45 },
    webPreferences: { sandbox: true, contextIsolation: true, nodeIntegration: false, webSecurity: true, spellcheck: false },
  });
  const contents = window.webContents;
  window.once('ready-to-show', () => { if (large) window.maximize(); window.show(); });
  window.on('close', () => writeFileSync(place, JSON.stringify({ ...window.getNormalBounds(), large: window.isMaximized() })));

  // a question waits or the work is done, and the user looks elsewhere: the button in the bar of Windows says so, and nothing takes the focus
  window.on('page-title-updated', (_, title) => window.flashFrame(/^[?\u2713]/.test(title) && !window.isFocused()));
  window.on('focus', () => window.flashFrame(false));

  contents.on('before-input-event', (event, key) => { // what the menu would do that isn't there
    const by = key.type === 'keyDown' && key.control && !key.alt ? { '+': 0.5, '=': 0.5, '-': -0.5, 0: 0 }[key.key] : undefined;
    if (by !== undefined) contents.setZoomLevel(by ? Math.max(-3, Math.min(4, contents.getZoomLevel() + by)) : 0);
    if (by !== undefined || (key.control && key.key.toLowerCase() === 'r')) event.preventDefault();
  });

  let falls = 0; // the talk is kept by the program, so a page that fell is simply loaded anew
  contents.on('render-process-gone', (_, why) => { if (why.reason !== 'clean-exit' && falls++ < 5) contents.reload(); });
  window.loadURL(page.href);
});

app.on('window-all-closed', () => app.quit());
