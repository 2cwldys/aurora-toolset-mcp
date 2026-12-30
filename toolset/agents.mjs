// Who is there to hear somebody in this window, and the way to them. Each server that works for an agent says so in a small file, and has a box of its own (aurora_mcp/present.py, inbox.py). What is said here goes into the
// box of one agent, of several, or of whoever comes first, and it is seen when they take it out. No engine has a part in it, so one can say something while everybody is at work.
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdir, readFile, readdir, rename, rm, stat, writeFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';

const OFTEN = 1000; // milliseconds between two looks
const GONE = 30_000; // whoever gives no sign of life for so long has fallen: they give one every five seconds
const OLD = 3_600_000; // as inbox.py: what nobody took in an hour is about work that is long over
const STAYS = 600_000; // so long the page is told of what was heard
export const MOST = 2000; // letters
const LEADS = 60_000; // so long the others wait for the one who leads

/** Who leads when several hear it, or null: an agent at work, such as Claude, before the local one, which does parts of it then. If it rests, nobody could wake it, so whoever is first does all of it */
export const leader = (those) => (those.some(({ wakes }) => wakes) ? those.find(({ wakes, busy }) => !wakes && busy) ?? null : null);

const bare = (name) => String(name ?? '').split(/[\\/]/).at(-1).replace(/\.mod$/i, '').replace(/_agent$/i, '');
const inRow = (names) => (names.length < 2 ? names.join('') : `${names.slice(0, -1).join(', ')} and ${names.at(-1)}`);

/** What stands behind the words, so that "this" and "here" mean something. about: {module, area, chosen: [what], stands: [x, y]}. its: the module that this agent has open */
export function around({ module = '', area = '', chosen = [], stands = null } = {}, its = null) {
  if (!module) return '';
  const said = [`Said in our own toolset. Open there: the module ${bare(module)}${area ? `, the area ${area}` : ''}.`];
  if (stands) said.push(`They play in it just now and stand at ${stands.map((one) => one.toFixed(1)).join(', ')} in ${area}: that is "here".`);
  if (chosen.length) said.push(`Chosen there: ${chosen.slice(0, 20).join('; ')}${chosen.length > 20 ? ` and ${chosen.length - 20} more` : ''}. That is "this" and "these".`);
  if (its !== null && bare(its).toLowerCase() !== bare(module).toLowerCase()) said.push(`${its ? `You have ${bare(its)} open` : 'You have no module open'}: open_module("${bare(module)}") first.`);
  return `(${said.join(' ')})`;
}

/** What opens the local agent in a window of its own, or null: elsewhere than in Windows it wants a terminal, and only its user knows which. TOOLSET_LOCAL: another program, for tests */
export function local(root, env = process.env, platform = process.platform) {
  if (env.TOOLSET_LOCAL) return JSON.parse(env.TOOLSET_LOCAL);
  return env.TOOLSET_WINDOW !== 'address' && platform === 'win32' && existsSync(join(root, 'runtime', 'python.exe')) ? ['cmd.exe', '/d', '/c', 'start', '""', join(root, 'local_agent', 'agent.cmd')] : null;
}

/** Opens it. -> whether it could be tried */
export function starts(root, command = local(root)) {
  if (!command) return false;
  spawn(command[0], command.slice(1), { cwd: root, detached: true, stdio: 'ignore', windowsHide: true }).on('error', () => {}).unref();
  return true;
}

export class Agents {
  /** data: the engine's folder. news(state): for the page, as soon as something is another one */
  constructor(data, { news = () => {}, clock = Date.now } = {}) {
    Object.assign(this, { files: join(data, 'agents'), inbox: join(data, 'inbox'), news, clock, said: [], number: 0, last: '', timer: null, module: '' });
  }

  /** Looks as long as somebody has the page open */
  watches(on) {
    clearInterval(this.timer);
    this.timer = on ? setInterval(() => this.looks().catch(() => {}), OFTEN) : null;
    this.timer?.unref();
  }

  /** -> [{id, name, model, module, does, wakes, here: it has this module open, busy: it did something in the last minute and a half, box}], who works on this module first */
  async there() {
    const now = this.clock(), all = [];
    for (const file of await readdir(this.files).catch(() => [])) {
      if (!/^\d+\.json$/.test(file)) continue;
      const path = join(this.files, file);
      try {
        if (now - (await stat(path)).mtimeMs > GONE) continue;
        const { name, model = '', module = '', does = '', at = 0, wakes = false, box } = JSON.parse(await readFile(path, 'utf8'));
        if (typeof name !== 'string' || dirname(resolve(box)) !== resolve(this.inbox)) continue; // a box of ours lies there and nowhere else
        all.push({ id: file.slice(0, -5), name: name.slice(0, 40), model: String(model), module: bare(module), does: String(does).slice(0, 160), wakes: wakes === true, here: Boolean(module) && bare(module).toLowerCase() === bare(this.module).toLowerCase(),
          busy: Boolean(does) || now / 1000 - at < 90, at, box });
      } catch { /* it is just being written, or gone */ }
    }
    all.sort((a, b) => b.here - a.here || b.busy - a.busy || a.name.localeCompare(b.name) || Number(a.id) - Number(b.id));
    for (const one of all) { // two that are called alike
      const alike = all.filter(({ name }) => name === one.name).sort((a, b) => Number(a.id) - Number(b.id));
      if (alike.length > 1) one.called = `${one.name} ${alike.indexOf(one) + 1}`;
    }
    return all.map(({ called, ...one }) => ({ ...one, name: called ?? one.name }));
  }

  /** Who works on the graphics card just now, such as the painter: {name, does, beside: the local model goes on meanwhile}, or null. See aurora_mcp/graphics.py */
  async card() {
    try {
      const { name, does, beside, at } = JSON.parse(await readFile(join(this.files, 'card.json'), 'utf8'));
      return this.clock() - at * 1000 < GONE && typeof name === 'string' ? { name: name.slice(0, 40), does: String(does).slice(0, 160), beside: beside === true } : null;
    } catch { return null; }
  }

  async #puts(box, name, text) {
    await mkdir(box, { recursive: true });
    await writeFile(join(box, `${name}.partial`), text);
    await rename(join(box, `${name}.partial`), join(box, name)); // so a half-written one is never read
    return join(box, name);
  }

  /** to: the numbers of those who shall hear it, none: whoever comes first. about: see around() */
  async says({ text, to = [], about = {} }) {
    const words = String(text ?? '').trim().slice(0, MOST);
    if (!words) throw new Error('There is nothing to say yet.');
    const all = await this.there(), those = all.filter(({ id }) => to.includes(id));
    if (to.length && !those.length) throw new Error('They are gone meanwhile. Say it to somebody else.');
    this.number += 1;
    const stamp = `${this.clock()}${String(this.number % 1_000_000).padStart(6, '0')}`, one = { number: this.number, text: words, common: `${words}\n${around(about)}`.trim(), at: this.clock(), to: [], id: '' };
    if (!those.length) one.to.push({ id: '', name: '', heard: false, path: await this.#puts(this.inbox, `${stamp}.txt`, one.common) });
    if (those.length > 1) one.id = `said-${stamp}`;
    const leads = those.length > 1 ? leader(those) : null;
    if (leads) { // the others hear it only if this one doesn't come
      Object.assign(one, { lead: leads.name, about, others: those.filter((other) => other !== leads).map(({ id }) => id) });
      const path = await this.#puts(leads.box, `${stamp}.json`, JSON.stringify({ text: `${words}\n${around(about, leads.module)}`, id: one.id,
        first: '(They have chosen both of you, the local agent, too, and you lead. Whatever is small and clear, such as furniture or people for one area, give it to the local model: helper(task="...", area="...", user_said="Both are chosen in the toolset"), see guide("helper"). Do the rest yourself meanwhile, look at what it made, and mend it. For a single step that isn\'t worth it.)',
        later: '(You were at something else for a minute, so the local agent has begun with this alone. Don\'t make it a second time: look at what comes of it, and keep in mind what concerns your own work.)' }));
      one.to.push({ id: leads.id, name: leads.name, heard: false, path });
    } else for (const agent of those) {
      const others = those.filter((other) => other !== agent).map(({ name }) => name), text = `${words}\n${around(about, agent.module)}`;
      const path = those.length === 1 ? await this.#puts(agent.box, `${stamp}.txt`, text) : await this.#puts(agent.box, `${stamp}.json`, JSON.stringify({ text, id: one.id,
        first: `(${inRow(others)} ${others.length > 1 ? 'hear' : 'hears'} this, too, and ${others.length > 1 ? 'leave' : 'leaves'} the work to you, for you were the first.)`,
        later: `(${others.length > 1 ? `One of the others (${inRow(others)})` : others[0]} has heard this before you and does it. Don't make it a second time: only keep in mind what of it concerns your own work.)` }));
      one.to.push({ id: agent.id, name: agent.name, heard: false, path });
    }
    this.said.push(one);
    await this.looks();
    return one.number;
  }

  /** Takes it back, as far as nobody has heard it yet. -> whether nobody had */
  async back(number) {
    const one = this.said.find((its) => its.number === number);
    if (!one) return false;
    await this.#follows(one);
    for (const its of one.to) if (!its.heard) await rm(its.path, { force: true });
    const nobody = !one.to.some(({ heard }) => heard);
    if (nobody) this.said = this.said.filter((its) => its !== one); else one.to = one.to.filter(({ heard }) => heard);
    await this.looks();
    return nobody;
  }

  /** The one who leads doesn't come, or is gone: now the others hear it, too, and whoever is first does all of it */
  async #handsOn(one, there) {
    const lead = one.lead;
    one.lead = '';
    for (const agent of there.filter(({ id }) => one.others.includes(id))) {
      const path = await this.#puts(agent.box, `${this.clock()}${String(one.number % 1_000_000).padStart(6, '0')}.json`, JSON.stringify({ text: `${one.text}\n${around(one.about, agent.module)}`, id: one.id,
        first: `(${lead} would lead here and hasn't heard this yet. So all of it is yours alone.)`, later: `(${lead} has heard this before you and leads. Don't make it a second time.)` }));
      one.to.push({ id: agent.id, name: agent.name, heard: false, path });
    }
  }

  async #follows(one, there = null) {
    if (one.lead && there && existsSync(one.to[0].path) && (this.clock() - one.at > LEADS || !there.some(({ id }) => id === one.to[0].id))) await this.#handsOn(one, there);
    for (const its of one.to) {
      if (its.heard || its.old) continue;
      if (!existsSync(its.path)) its.heard = true;
      else if (this.clock() - one.at > OLD) { its.old = true; await rm(its.path, { force: true }); } else if (its.id && there && !there.some(({ id }) => id === its.id)) {
        await rm(its.path, { force: true }); // they ended before they heard it: now it is for whoever comes first
        if (one.to.length > 1) one.to = one.to.filter((other) => other !== its); else Object.assign(its, { gone: its.name, id: '', name: '', path: await this.#puts(this.inbox, `${this.clock()}${String(one.number % 1_000_000).padStart(6, '0')}.txt`, one.common) });
      }
    }
    if (one.id && !one.first) {
      const box = await readFile(join(this.inbox, 'shared', one.id), 'utf8').catch(() => '');
      one.first = one.to.find(({ path }) => box && dirname(path) === join(this.inbox, box))?.name ?? '';
    }
  }

  async state() {
    const there = await this.there();
    for (const one of [...this.said]) await this.#follows(one, there);
    this.said = this.said.filter((one) => one.to.some(({ heard, old }) => !heard && !old) || this.clock() - one.at < STAYS).slice(-30);
    return { card: await this.card(), there: there.map(({ box: _, at: __, ...one }) => one), said: this.said.slice(-8).map(({ number, text, to, first = '', lead = '' }) => ({ number, text, first, ...(lead ? { lead } : {}), to: to.map(({ path: _, ...one }) => one) })) };
  }

  async looks() {
    const state = await this.state(), now = JSON.stringify(state);
    if (now !== this.last) { this.last = now; this.news(state); }
    return state;
  }
}
