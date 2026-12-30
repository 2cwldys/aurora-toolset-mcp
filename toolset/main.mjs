// A toolset of its own: node main.mjs. It opens a window in which a person works on their module themselves, without the Aurora toolset, Moonglow, Blender or any agent.
// This is only the door: it shows the page, and hands on what is done there to the engine (engine.mjs), which does it as it does it for an agent.
// Only this computer reaches the page, at a port of its own and with a secret in the address. Without any page it ends after a while. A phone of the same home gets a door of its own, if somebody asks for
// one in the window: home.mjs.
//
//   TOOLSET_WINDOW=address    opens nothing, and only says where the page is
//   TOOLSET_DATA=folder       where it keeps what it remembers, and where the engine draws. For tests, as is
//   TOOLSET_ENGINE=[...]      another engine: a program and what it is told, in JSON
import { randomBytes } from 'node:crypto';
import { mkdir, open, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { createServer, request } from 'node:http';
import { connect } from 'node:net';
import { dirname, extname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import * as dictation from '../previewer/dictation.mjs';
import { Agents, local, starts } from './agents.mjs';
import { Engine } from './engine.mjs';
import { Home } from './home.mjs';
import { Outside } from './outside.mjs';
import { all as whereis } from './whereis.mjs';
import { keep, show } from './window.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = dirname(HERE);
const DATA = process.env.TOOLSET_DATA ?? join(ROOT, 'aurora_mcp', 'agent_data');
const WINDOW = join(DATA, 'toolset'); // what the browser of our window keeps
const KEPT = join(DATA, 'toolset.json'); // which module was open last
const THERE = join(DATA, 'toolset_open.json'); // where this window is, for an agent's server of this folder: what it would show in a browser appears here (aurora_mcp/nextdoor.py)
const SHOWN = /^http:\/\/127\.0\.0\.1:\d{1,5}\/[\w-]{10,60}\/$/; // the page of such a server
const WORD = process.env.TOOLSET_WORD ?? randomBytes(18).toString('base64url'); // every address begins with it, and only who was told it gets in
const ALONE = Number(process.env.TOOLSET_ALONE ?? 30); // seconds without any page, after which nobody is there any more
const FIRST = Number(process.env.TOOLSET_FIRST ?? 180); // and before the first one came: a browser can take its time on a busy computer
const LOOKS = Number(process.env.TOOLSET_LOOKS ?? 4); // and so often it looks whether an agent's preview is still there
const MOST = 1024 * 1024; // bytes that a page may send at once
const LARGE = 512 * MOST; // and a file of the person's for a hak of theirs
const BROUGHT = join(DATA, 'brought'); // where such files lie until the engine has put them into it
const NAMED = /^\w{1,16}\.[a-z0-9]{2,3}$/i; // as the game takes a file
const PILE = /^[a-z0-9]{8,24}$/; // those that come together
const KINDS = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.glb': 'model/gltf-binary',
  '.jpg': 'image/jpeg', '.webp': 'image/webp', '.gif': 'image/gif', '.png': 'image/png', '.svg': 'image/svg+xml', '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.ttf': 'font/ttf' };
const DRAWN = join(DATA, 'stage'); // where the engine puts what it draws, the same as for the preview page
const PLACES = { page: join(HERE, 'page'), view: join(ROOT, 'previewer', 'page'), three: join(ROOT, 'previewer', 'three'), scenes: join(DRAWN, 'scenes'), models: join(DRAWN, 'models'),
  pictures: join(DRAWN, 'pictures'), sounds: join(DRAWN, 'sounds'), find: join(DRAWN, 'find'), images: join(ROOT, 'docs', 'images') };
const LASTING = new Set(['models', 'pictures', 'three', 'sounds']); // their names change with what is in them
const PANELS = /^(modules|module|now|handover|(heard|page|check|ready)\/[^/]{1,300}|(look|settings|choices)\/[^/]{1,6000})$/; // what of the engine a page may read, see aurora_mcp/panels.py

const engine = new Engine(process.env.TOOLSET_ENGINE ? JSON.parse(process.env.TOOLSET_ENGINE) : [...dictation.python(), '-X', 'utf8', 'aurora_mcp/aurora_mcp.py'], {
  cwd: ROOT,
  env: { AURORA_EDITOR: 'files', AURORA_PREVIEW: 'address', AURORA_HAND: '1' }, // the module is changed in its files. What a person does with their own hand here is made at once, and what they say in words is shown first, in this window
  asks: ask,
  far: ({ progress = 0, total, message = '' }) => tell({ far: { done: total ? progress / total : null, words: message } }),
  ended: (why) => tell({ ended: why }),
});

const pages = new Set();
const questions = new Map(); // {number: what the answer is given to}
let opened = ''; // the module that is open
let asked = 0;
let shown = ''; // the preview page of an agent, as long as its server runs
let mine = false; // it is that of our own engine: somebody has said here in words what they want
let last = ''; // the one that was open the last time
try { last = JSON.parse(await readFile(KEPT, 'utf8')).last ?? ''; } catch { /* the first time */ }

/** Scripts that lie in an editor of the person's own */
const outside = new Outside(join(DATA, 'outside'), {
  code: async (name) => { const { code = null, from } = await known(`aurora://choices/${encodeURIComponent(`code of ${name}.nss`)}`); return from === undefined ? code : null; }, // else it is one of the game or a hak
  takes: async (name, code) => (await called({ tool: 'make_script', given: { name, code }, hand: `The script ${name}, from the other editor` })).text,
  news: (what) => tell({ outside: what }),
});

/** Who hears what is said here in the line below the picture */
const agents = new Agents(DATA, { news: (state) => tell({ agents: state }) });

const tell = (what, but) => { for (const page of pages) if (!but || page.its !== but) hand(page, what); };
/** A phone can't open the address of an agent's preview: it gets it through this door. And what leads a phone in is for the window alone */
function hand(page, { home: door, ...what }) {
  if (door && !page.far) what.home = door;
  if (what.shown && page.far) what.shown = 'shown/';
  if (Object.keys(what).length) page.write(`data: ${JSON.stringify(what)}\n\n`);
}

/** The door for a phone, see home.mjs. There is none until somebody opens it in the window */
const home = new Home({ handles: (req, res, who) => handles(req, res, who), news: () => tell({ home: home.state() }) });

/** What the engine wants to know of a person goes to the page */
function ask({ message = '', requestedSchema = {} }) {
  asked += 1;
  const number = asked;
  const [name, { enum: answers = ['Yes', 'No'] } = {}] = Object.entries(requestedSchema.properties ?? {})[0] ?? ['answer'];
  return new Promise((done) => {
    questions.set(number, (answer) => {
      questions.delete(number);
      tell({ answered: number });
      done(answer === null ? { action: 'cancel' } : { action: 'accept', content: { [name]: answer } });
    });
    tell({ ask: { number, words: message, answers } });
  });
}

function answer(res, code, what, kind = 'application/json; charset=utf-8', more = {}) {
  res.writeHead(code, { 'Content-Type': kind, 'Cache-Control': 'no-store', ...more });
  res.end(typeof what === 'string' || Buffer.isBuffer(what) ? what : JSON.stringify(what));
}

async function sent(req, most) {
  const parts = [];
  let size = 0;
  for await (const part of req) {
    size += part.length;
    if (size > most) throw new Error('too large');
    parts.push(part);
  }
  return Buffer.concat(parts);
}
const body = async (req) => JSON.parse((await sent(req, MOST)).toString('utf8'));

/** A file for a hak, as it is. -> the folder in which it lies with the others that came with it */
async function brought(req, pile, name) {
  if (!PILE.test(pile) || !NAMED.test(name)) throw new Error(`${name} is no name for a file of the game: up to 16 letters, digits and _, and an ending`);
  const folder = join(BROUGHT, pile);
  let size = 0;
  await mkdir(folder, { recursive: true });
  await writeFile(join(folder, name.toLowerCase()), (async function* parts() {
    for await (const part of req) {
      size += part.length;
      if (size > LARGE) throw new Error(`${name} is too large`);
      yield part;
    }
  }()));
  return { folder };
}

/** An agent's preview, for a phone: what it asks of this door is asked of that page, and the other way round */
function passes(req, res) {
  if (!shown) return answer(res, 404, 'not here', 'text/plain');
  const { port, pathname, origin } = new URL(shown), { accept = '*/*', 'content-type': kind, 'content-length': size } = req.headers;
  const asks = request({ host: '127.0.0.1', port, method: req.method, path: pathname + req.url.split('/').slice(3).join('/'),
    headers: { accept, ...(kind ? { 'content-type': kind } : {}), ...(size ? { 'content-length': size } : {}), ...(req.method === 'POST' ? { origin } : {}) } }, (got) => {
    const { 'x-frame-options': _, connection: __, 'content-security-policy': rules = '', ...more } = got.headers;
    res.writeHead(got.statusCode, { ...more, ...(rules ? { 'Content-Security-Policy': rules.replace(/frame-ancestors [^;]*/, "frame-ancestors 'self'") } : {}) });
    res.flushHeaders();
    got.pipe(res);
  });
  asks.on('error', () => { if (!res.headersSent) answer(res, 404, 'not here', 'text/plain'); else res.destroy(); });
  res.on('close', () => asks.destroy());
  req.pipe(asks);
  return undefined;
}

async function front(res, far) {
  const nonce = randomBytes(12).toString('base64');
  const text = (await readFile(join(PLACES.page, 'index.html'), 'utf8')).replaceAll('{nonce}', nonce).replace('<html lang="en">', far ? '<html lang="en" data-far="yes">' : '$&');
  answer(res, 200, text, KINDS['.html'], { 'X-Frame-Options': 'SAMEORIGIN', // the page itself shows a second area in a frame, and nobody else does
    'Content-Security-Policy': `default-src 'none'; script-src 'self' 'nonce-${nonce}'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' blob: data:; media-src 'self'; frame-src 'self'${far ? '' : ' http://127.0.0.1:*'}; `
      + "base-uri 'none'; form-action 'none'; frame-ancestors 'self'" });
}

async function file(res, place, name) {
  const root = PLACES[place];
  const path = resolve(root, name);
  const kind = KINDS[extname(path)];
  const found = path.startsWith(root + sep) && kind ? await open(path).catch(() => null) : null;
  if (!found) return answer(res, 404, 'not here', 'text/plain');
  try {
    if (!(await found.stat()).isFile()) return answer(res, 404, 'not here', 'text/plain');
    answer(res, 200, await found.readFile(), kind, LASTING.has(place) ? { 'Cache-Control': 'max-age=31536000, immutable' } : {});
  } finally {
    await found.close();
  }
}

function listen(req, res, far) {
  Object.assign(res, { far, its: new URL(req.url, 'http://x').searchParams.get('page') ?? '' });
  res.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-store', Connection: 'keep-alive' });
  res.flushHeaders();
  pages.add(res);
  if (!far) clearTimeout(alone);
  if (shown) hand(res, { shown, own: mine });
  if (home.server) hand(res, { home: home.state() });
  if (outside.names.length) res.write(`data: ${JSON.stringify({ outside: { names: outside.names } })}\n\n`);
  agents.state().then((state) => res.write(`data: ${JSON.stringify({ agents: { ...state, starts: !far && Boolean(local(ROOT)) } })}\n\n`)).catch(() => {});
  agents.watches(true);
  req.on('close', () => { pages.delete(res); leave(); });
}

let alone;
/** Nobody looks any more: the engine has saved all that was done, so there is nothing to ask. A phone alone doesn't count: whoever has closed the window here has shut the door for it, too */
function leave(seconds = ALONE) {
  clearTimeout(alone);
  if (![...pages].some(({ far }) => !far)) { alone = setTimeout(end, seconds * 1000); agents.watches(false); }
}

async function end() {
  server.close();
  await home.shut();
  const mine = await readFile(THERE, 'utf8').catch(() => '');
  if (mine.includes(WORD)) await rm(THERE, { force: true });
  await engine.stop();
  process.exit(0);
}

/** An agent's page is there as long as its server is. Only a door that is shut says that it ended: one that is slow to answer is busy, and closing its page would take away what somebody is just looking at */
async function still() {
  const page = shown;
  if (!page || await new Promise((done) => {
    const line = connect(Number(new URL(page).port), '127.0.0.1', () => { line.destroy(); done(true); });
    line.on('error', (err) => done(err.code !== 'ECONNREFUSED'));
  }) || shown !== page) return; // another one may have come meanwhile
  shown = '';
  tell({ shown });
}

let back = null; // the way back to it, as long as it lasts: more than one may ask meanwhile
/** An engine that fell begins anew with the module that was open, so nobody has to open it again. If it falls over just that module, the next one begins without it, and doesn't fall again and again */
function again() {
  if (opened && !engine.worker) {
    const module = opened;
    opened = '';
    back = engine.call('open_module', { module }).then((got) => { if (got.wrong) throw new Error(got.text); opened = module; }).finally(() => { back = null; });
  }
  return back;
}

/** What the page wants to know. If the engine falls meanwhile, the next one is asked once more: nothing is changed by it, and the page would go on showing what was there before */
async function known(uri) {
  await again();
  return engine.read(uri).catch(async (err) => {
    if (!err.gone) throw err;
    await again();
    return engine.read(uri);
  });
}

/** A person did something. first: it is said in words, and wants to be shown before it is made. Everything else a person does with their own hand */
async function called({ tool, given = {}, said = '', hand = '', first = false, page = '' }, far = false) {
  if (far && tool === 'show_in_game' && ['play', 'choose', 'check'].includes(given.how)) throw new Error('That opens the game on your computer. Press it there.');
  if (tool !== 'open_module' || given.back_to) await again();
  const got = await engine.call(tool, given, { ...(first === true ? {} : { hand: hand || String(tool).replaceAll('_', ' ') }), ...(said ? { said } : {}) });
  if (tool === 'open_module' && !got.wrong) {
    opened = last = agents.module = given.module;
    await mkdir(DATA, { recursive: true });
    await writeFile(KEPT, JSON.stringify({ last }));
    if (outside.module !== opened) outside.begins(opened).catch(() => {});
  }
  if (tool === 'close_toolset' && !got.wrong) { opened = agents.module = ''; outside.module = ''; outside.stops(); }
  outside.follows().catch(() => {}); // not waited for: this may be what came from there
  if (page && !got.wrong && tool !== 'close_toolset') tell(tool === 'open_module' && !given.back_to ? { opened } : { renewed: true }, page); // another window, or the phone, shows it, too
  if (tool === 'make_hak') await rm(BROUGHT, { recursive: true, force: true }).catch(() => {}); // they are in it now, or were refused
  return got;
}

const HERE_ONLY = new Set(['there', 'show', 'said', 'written', 'plays', 'letters', 'sized', 'home']); // an agent of this computer says these, or only the window decides them
/** own: the names of this door. word: with it begins each of its addresses. far: it is that of a phone, which has shown its key already */
async function handles(req, res, { own, word: its, far = false }) {
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('Referrer-Policy', 'no-referrer');
  res.setHeader('Cross-Origin-Resource-Policy', 'same-origin');
  try {
    const [, word, place = '', ...rest] = new URL(req.url, 'http://x').pathname.split('/').map(decodeURIComponent);
    if (!own.includes(req.headers.host) || word !== its) return answer(res, 404, 'not here', 'text/plain');
    if (req.method === 'GET') {
      if (place === '') return await front(res, far);
      if (place === 'news') return listen(req, res, far);
      if (place === 'shown' && far) return passes(req, res);
      if (place === 'speak') return answer(res, 200, await dictation.state(req.url.endsWith('?anew')));
      if (Object.hasOwn(PLACES, place)) return await file(res, place, rest.join('/'));
      if (place === 'read' && rest[0] === 'where') return answer(res, 200, whereis());
      const what = [rest[0], ...(rest.length > 1 ? [encodeURIComponent(rest.slice(1).join('/'))] : [])].join('/');
      if (place !== 'read' || !PANELS.test(what)) return answer(res, 404, 'not here', 'text/plain');
      const got = await known(`aurora://${what}`);
      return answer(res, 200, what === 'modules' ? { ...got, last, opened } : got);
    }
    if (req.method !== 'POST' || !own.some((host) => req.headers.origin === `http://${host}`) || far && HERE_ONLY.has(place)) return answer(res, 403, 'no', 'text/plain');
    if (place === 'shown' && far) return passes(req, res);
    if (place === 'put') return answer(res, 200, await brought(req, rest[0] ?? '', rest[1] ?? ''));
    if (place === 'speak') { // a recording, which only becomes text in the box where it was spoken, or a button about it. The engine has no part in it: it may be at work
      const said = await sent(req, dictation.MOST);
      return answer(res, 200, [...dictation.ANSWERS, ...dictation.LEAVES].includes(rest[0]) ? await dictation.chosen(rest[0]) : await dictation.heard(said, req.headers['content-type'] ?? ''));
    }
    const what = await body(req);
    if (place === 'call') return answer(res, 200, await called(what, far));
    if (place === 'home') { // the door for a phone: opened, a new code for it, or shut
      const { do: way, name = '' } = what;
      return answer(res, 200, way === 'open' ? await home.open(String(name)) : way === 'anew' ? home.anew() : way === 'shut' ? await home.shut() : home.state());
    }
    if (place === 'there') return answer(res, 200, { module: opened });
    if (place === 'show') { // an agent shows something. Without a page nobody would see it here
      if (!SHOWN.test(what.url ?? '') || !pages.size) return answer(res, 200, { shown: false });
      shown = what.url;
      mine = what.own === true;
      tell({ shown, own: mine, look: true });
      return answer(res, 200, { shown: true });
    }
    if (place === 'said') { // what the person answered to something that this window has shown them itself
      tell({ said: { yes: what.yes === true, number: Number(what.number) || 0, words: String(what.words ?? '').slice(0, 2000) } });
      return answer(res, 200, {});
    }
    if (place === 'agents') { // somebody says something to their agent, takes it back, or wants the local one to be opened
      if (what.start === true) return answer(res, 200, { started: !far && starts(ROOT) });
      if (what.back !== undefined) return answer(res, 200, { back: await agents.back(what.back) });
      return answer(res, 200, { number: await agents.says({ text: what.text, to: (Array.isArray(what.to) ? what.to : []).map(String), about: what.about ?? {} }) });
    }
    if (place === 'outside') {
      const { do: way, name = '', code = '' } = what;
      if (far && way === 'open') throw new Error('That opens a program on your computer. Press it there.');
      return answer(res, 200, { started: way === 'open' ? await outside.open(String(name), String(code)) : await outside.ends(String(name)) });
    }
    if (place === 'written') { // an agent has changed a module
      tell({ written: String(what.module) });
      outside.follows().catch(() => {});
      return answer(res, 200, {});
    }
    if (place === 'plays') { // an agent freezes the world in which somebody plays, or lets it go on
      tell({ plays: String(what.how) });
      return answer(res, 200, {});
    }
    if (place === 'sized') { // the window has another size now: the next time it opens so
      keep(WINDOW, what);
      return answer(res, 200, {});
    }
    if (place === 'letters') { // how large somebody wants them
      tell({ letters: String(what.how) });
      return answer(res, 200, {});
    }
    if (place === 'answer') {
      questions.get(what.number)?.(what.answer ?? null);
      return answer(res, 200, {});
    }
    answer(res, 404, 'not here', 'text/plain');
  } catch (err) {
    if (!res.headersSent) answer(res, 200, { trouble: String(err?.message ?? err) });
  }
}
const server = createServer((req, res) => { const { port } = server.address(); return handles(req, res, { own: [`127.0.0.1:${port}`, `localhost:${port}`], word: WORD }); });

server.listen(Number(process.env.TOOLSET_PORT ?? 0), '127.0.0.1', () => {
  const address = `http://127.0.0.1:${server.address().port}/${WORD}/`;
  mkdir(DATA, { recursive: true }).then(() => writeFile(`${THERE}.new`, JSON.stringify({ address }))).then(() => rename(`${THERE}.new`, THERE)).catch(() => {}) // without it an agent opens its page in the browser
    .then(() => process.stdout.write(`${JSON.stringify({ ready: address })}\n`));
  show(address, WINDOW);
  leave(FIRST);
});
setInterval(() => { for (const page of pages) page.write(': still here\n\n'); }, 20000).unref();
setInterval(still, LOOKS * 1000).unref();
engine.start().catch((err) => tell({ ended: err.message })); // so it is ready when somebody clicks
for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, end);
