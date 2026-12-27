// The window of the toolset: the browser that is on this computer anyway, without its bars and with a folder of its own. So it looks like a program, and what the user keeps in their browser stays apart from it.
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { delimiter, join } from 'node:path';

const OPTIONS = ['--window-size=1480,940', '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-sync', '--disable-background-networking', '--disable-component-update',
  '--disable-features=msEdgeSidebarV2,Translate'];
const ROOTS = ['ProgramFiles(x86)', 'ProgramFiles', 'LocalAppData'];
const PROGRAMS = ['Microsoft\\Edge\\Application\\msedge.exe', 'Google\\Chrome\\Application\\chrome.exe'];
const NAMES = ['microsoft-edge', 'google-chrome', 'chromium', 'chromium-browser'];

/** Every place where such a browser may lie. env: the variables of this computer */
export function places(platform = process.platform, env = process.env) {
  if (platform === 'win32') return PROGRAMS.flatMap((program) => ROOTS.filter((root) => env[root]).map((root) => `${env[root]}\\${program}`));
  return NAMES.flatMap((name) => (env.PATH ?? '').split(delimiter).filter(Boolean).map((folder) => join(folder, name)));
}

/** What opens this address: [program, ...what it is told]. folder: where that window keeps its own things */
export function command(url, folder, { platform = process.platform, env = process.env, there = existsSync } = {}) {
  const program = places(platform, env).find(there);
  if (program) return [program, `--app=${url}`, `--user-data-dir=${folder}`, ...OPTIONS];
  return platform === 'win32' ? ['explorer.exe', url] : platform === 'darwin' ? ['open', url] : ['xdg-open', url]; // whatever the user reads pages with
}

/** Opens it, unless TOOLSET_WINDOW says "address" -> whether something was started */
export function show(url, folder, env = process.env) {
  if (env.TOOLSET_WINDOW === 'address') return false;
  const [program, ...told] = command(url, folder);
  spawn(program, told, { detached: true, stdio: 'ignore' }).on('error', () => {}).unref(); // it goes on by itself, and its page tells us when it is gone
  return true;
}
