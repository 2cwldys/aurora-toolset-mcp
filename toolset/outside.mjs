// A script in whatever editor the person likes best. It lies as a file in a folder of ours for as long, and each time they save it there it goes into the module and through the compiler, as if they had
// typed it in the window. What changes here meanwhile goes into that file, too. Which program that is says the computer: the one that opens such files
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync } from 'node:fs';
import { mkdir, readFile, readdir, rename, rm, stat, writeFile } from 'node:fs/promises';
import { EOL } from 'node:os';
import { join } from 'node:path';

const OFTEN = 600; // milliseconds between two looks at the files: whoever saves looks over to the window at once
const NAMED = /^\w{1,16}$/;
const LARGE = 1024 * 1024;

const plain = (text) => text.replace(/^\ufeff/, '').replace(/\r\n?/g, '\n');
/** Older editors save in the way of their Windows, newer ones in UTF-8 */
const decoded = (data) => { try { return new TextDecoder('utf-8', { fatal: true }).decode(data); } catch { return new TextDecoder('windows-1252').decode(data); } };
const same = (one, other) => one.trimEnd() === other.trimEnd();

/** What opens this file: [program, what it is told] */
export const opener = (path, platform = process.platform) => (platform === 'win32' ? ['explorer.exe', `"${path}"`] : [platform === 'darwin' ? 'open' : 'xdg-open', path]);

/** Opens it, unless the window itself isn't opened either */
export function starts(path, env = process.env) {
  if (env.TOOLSET_WINDOW === 'address') return false;
  const [program, told] = opener(path);
  spawn(program, [told], { detached: true, stdio: 'ignore', windowsVerbatimArguments: true }).on('error', () => {}).unref();
  return true;
}

export class Outside {
  /** root: where the folders of the modules lie. code(name): what the module has, or null. takes(name, text): into the module. news(what): for the page, {names} or {back, said} or {both} */
  constructor(root, { code, takes, news, opens = starts, often = OFTEN }) {
    Object.assign(this, { root, code, takes, news, opens, often, out: new Map(), folder: '', at: Promise.resolve() });
  }

  get names() { return [...this.out.keys()]; }

  /** One after the other: a save in the editor and a step in the window at the same moment would each take the other's text for the old one */
  then(work) {
    const next = this.at.then(work);
    this.at = next.catch(() => {});
    return next;
  }

  path(name) { return join(this.folder, `${name}.nss`); }

  /** Another module is open. What was in an editor when it was closed is followed again, for the editor may still be there */
  begins(module) {
    return this.then(async () => {
      this.stops();
      this.module = module;
      this.folder = join(this.root, `${module.replace(/[^\w -]/g, '_').slice(0, 40).trim()}_${createHash('sha256').update(module).digest('hex').slice(0, 8)}`);
      const kept = await readFile(join(this.folder, 'kept.json'), 'utf8').then(JSON.parse).catch(() => ({}));
      for (const file of await readdir(this.folder).catch(() => [])) {
        const name = file.replace(/\.nss$/, '');
        if (!NAMED.test(name) || file === name || typeof kept[name] !== 'string') continue;
        const now = await this.code(name);
        if (now === null) await rm(this.path(name), { force: true });
        else this.out.set(name, { text: kept[name], seen: '' });
      }
      this.tell();
      this.looks();
    });
  }

  /** It is written there, and the editor opens it. text: what stands in the window */
  open(name, text) {
    return this.then(async () => {
      if (!NAMED.test(name) || !this.folder) throw new Error(`${name} is no script of this module`);
      await mkdir(this.folder, { recursive: true });
      await this.write(name, plain(text));
      this.tell();
      this.looks();
      return this.opens(this.path(name));
    });
  }

  /** It is no longer followed. What isn't saved in the editor by now stays there */
  ends(name) {
    return this.then(async () => {
      if (!this.out.has(name)) return;
      await this.look(name);
      this.out.delete(name);
      await rm(this.path(name), { force: true });
      await this.keep();
      this.tell();
    });
  }

  /** The module was changed in the window, or by an agent: the files follow, unless somebody has just saved something else there */
  follows() {
    return this.out.size ? this.then(async () => {
      for (const name of this.names) {
        const now = await this.code(name);
        if (now === null) {
          this.out.delete(name);
          await rm(this.path(name), { force: true });
          await this.keep();
          this.tell();
        } else if (!same(now, this.out.get(name).text)) {
          const there = await this.there(name);
          if (there !== null && same(there, this.out.get(name).text)) await this.write(name, now);
        }
      }
    }) : Promise.resolve();
  }

  looks() {
    clearInterval(this.clock);
    if (!this.out.size) return;
    this.clock = setInterval(() => { if (!this.busy) { this.busy = true; this.then(async () => { for (const name of this.names) await this.look(name); }).catch(() => {}).finally(() => { this.busy = false; }); } }, this.often);
    this.clock.unref();
  }

  stops() {
    clearInterval(this.clock);
    this.out.clear();
  }

  /** Whether it was saved in the editor since the last look, and if so into the module with it */
  async look(name) {
    const one = this.out.get(name), about = await stat(this.path(name)).catch(() => null), seen = about ? `${about.mtimeMs} ${about.size}` : '';
    if (!about || seen === one.seen) return; // an editor may write a new file and give it the old name: for a moment there is none
    const there = await this.there(name);
    if (there === null) return;
    if (same(there, one.text)) { one.seen = seen; return; }
    const now = await this.code(name), both = now !== null && !same(now, one.text) && !same(now, there); // the module was changed while nobody followed
    const said = await this.takes(name, there); // if the engine falls over it, the next look tries once more
    Object.assign(one, { text: there, seen });
    await this.keep();
    this.news({ back: name, said, both });
  }

  /** What stands in the file, or null if nobody can read it just now. An empty one is half written: an editor empties a file before it fills it */
  async there(name) {
    const data = await readFile(this.path(name)).catch(() => null);
    return data && data.length && data.length < LARGE ? plain(decoded(data)) : null;
  }

  async write(name, text) {
    const path = this.path(name);
    await writeFile(`${path}.new`, text.replaceAll('\n', EOL));
    await rename(`${path}.new`, path);
    const { mtimeMs, size } = await stat(path);
    this.out.set(name, { text, seen: `${mtimeMs} ${size}` });
    await this.keep();
  }

  keep() {
    if (!this.out.size) return rm(this.folder, { recursive: true, force: true }).catch(() => {}); // an editor may still hold it open
    if (!existsSync(this.folder)) return undefined;
    return writeFile(join(this.folder, 'kept.json'), JSON.stringify(Object.fromEntries([...this.out].map(([name, { text }]) => [name, text]))));
  }

  tell() { this.news({ names: this.names }); }
}
