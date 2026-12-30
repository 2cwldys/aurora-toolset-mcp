// The window of the toolset: the browser that is on this computer anyway, without its bars and with a folder of its own. So it looks like a program, and what the user keeps in their browser stays apart from it.
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { delimiter, join } from 'node:path';

const SIZE = [1480, 940];
const OPTIONS = ['--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-sync', '--disable-background-networking', '--disable-component-update',
  '--disable-features=msEdgeSidebarV2,Translate'];
const ROOTS = ['ProgramFiles(x86)', 'ProgramFiles', 'LocalAppData'];
const PROGRAMS = ['Microsoft\\Edge\\Application\\msedge.exe', 'Google\\Chrome\\Application\\chrome.exe'];
const NAMES = ['microsoft-edge', 'google-chrome', 'chromium', 'chromium-browser'];

/** Every place where such a browser may lie. env: the variables of this computer */
export function places(platform = process.platform, env = process.env) {
  if (platform === 'win32') return PROGRAMS.flatMap((program) => ROOTS.filter((root) => env[root]).map((root) => `${env[root]}\\${program}`));
  return NAMES.flatMap((name) => (env.PATH ?? '').split(delimiter).filter(Boolean).map((folder) => join(folder, name)));
}

const left = (folder) => join(folder, 'window.json');

/** How large the window was at last: {wide, high, large}. large: it filled the whole screen, and so it does the first time. A browser remembers that by the address, and ours is another one each time */
export function last(folder) {
  try {
    const { wide, high, large } = JSON.parse(readFileSync(left(folder), 'utf8'));
    if (![wide, high].every((one) => Number.isInteger(one) && one >= 300 && one <= 20000)) throw new Error('no size');
    return { wide, high, large: large === true };
  } catch { return { wide: SIZE[0], high: SIZE[1], large: true }; }
}

/** Keeps how large the window is now. If it fills the screen, the size that it had before stays the one to which it goes back */
export function keep(folder, { wide, high, large }) {
  mkdirSync(folder, { recursive: true });
  const was = last(folder);
  writeFileSync(left(folder), JSON.stringify(large === true ? { ...was, large } : { wide: Math.round(wide), high: Math.round(high), large: false }));
}

/** What opens this address: [program, ...what it is told]. folder: where that window keeps its own things */
export function command(url, folder, { platform = process.platform, env = process.env, there = existsSync } = {}) {
  const program = places(platform, env).find(there), { wide, high, large } = last(folder);
  if (program) return [program, `--app=${url}`, `--user-data-dir=${folder}`, `--window-size=${wide},${high}`, ...(large ? ['--start-maximized'] : []), ...OPTIONS];
  return platform === 'win32' ? ['explorer.exe', url] : platform === 'darwin' ? ['open', url] : ['xdg-open', url]; // whatever the user reads pages with
}

/** Opens it, unless TOOLSET_WINDOW says "address" -> whether something was started */
export function show(url, folder, env = process.env) {
  if (env.TOOLSET_WINDOW === 'address') return false;
  const [program, ...told] = command(url, folder);
  spawn(program, told, { detached: true, stdio: 'ignore' }).on('error', () => {}).unref(); // it goes on by itself, and its page tells us when it is gone
  return true;
}
