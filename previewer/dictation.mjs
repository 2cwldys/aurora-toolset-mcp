// What the microphone of a page needs, for the two servers in JavaScript: the preview page and our own toolset. aurora_mcp/dictation.py knows all of it, and is asked in a program of its own. So one can speak while the engine is at work.
// A recording goes to it through its stdin and is written into no file here
import { spawn } from 'node:child_process';
import { existsSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const PROGRAM = process.env.AURORA_DICTATION || join(ROOT, 'aurora_mcp', 'dictation.py'); // a test gives another one, that keeps no setting of the user
export const MOST = 6 * 1024 * 1024; // bytes of a recording, as in dictation.py
const LONG = 200_000; // ms, after which whatever hangs there is ended

/** The Python of this project. On Linux it runs through Wine */
export function python(env = process.env) {
  const own = join(ROOT, 'runtime', 'python.exe');
  return env.AURORA_PYTHON ? [env.AURORA_PYTHON] : !existsSync(own) ? ['python3'] : process.platform === 'win32' ? [own] : [env.WINE || 'wine', own];
}

function asked(words, data) {
  const [program, ...more] = python();
  return new Promise((done) => {
    const worker = spawn(program, [...more, '-X', 'utf8', PROGRAM, ...words], { cwd: ROOT, stdio: ['pipe', 'pipe', 'ignore'], windowsHide: true, timeout: LONG });
    const parts = [];
    const lost = () => done({ trouble: 'What writes down your words could not be started. Type it, as before.' });
    worker.on('error', lost);
    worker.stdin.on('error', () => {}); // it ended while something was written to it, and its answer says so
    worker.stdout.on('data', (part) => parts.push(part));
    worker.on('close', () => { try { done(JSON.parse(Buffer.concat(parts).toString('utf8'))); } catch { lost(); } });
    worker.stdin.end(data);
  });
}

const WATCHED = [join(ROOT, 'settings.txt'), join(process.env.AURORA_HEX_HOME || join(ROOT, 'tools', 'hex'), 'coming.json')];
const stamp = () => WATCHED.map((file) => { try { return statSync(file).mtimeMs; } catch { return 0; } }).join(' ');
let known = null; // {stamp, said, moves}: it is asked once, and again when something of it has changed, or while it is on its way

/** anew: also if nothing seems to have changed, for the user may have installed Hex themselves */
export function state(anew = false) {
  const now = stamp();
  if (anew || known?.stamp !== now || known.moves || process.env.AURORA_DICTATION) {
    const mine = known = { stamp: now, said: asked(['state']) };
    mine.said.then((said) => { mine.moves = Boolean(said.coming || said.trouble); }); // a fetching that was cut off changes no file any more, and is over all the same
  }
  return known.said;
}

export async function heard(data, kind) {
  const said = await asked(['heard', kind], data);
  if (said.trouble) known = null; // Hex may be gone
  return said;
}

export const ANSWERS = ['on', 'later', 'off']; // as in dictation.py: what somebody can press when they are asked

export const LEAVES = ['leave', 'leave-all']; // and when they want Hex itself to go

/** One of them, as the user pressed it */
export async function chosen(choice) {
  known = null;
  return asked([choice]);
}
