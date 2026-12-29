// The preview page: node server.mjs <folder of the scenes> [folder of the page, else the one beside this file]
// Python writes scenes into the folder and says on stdin which one to show. Every open page changes by itself, and what happens there comes out on stdout, a line of JSON each.
// What a hidden page takes for the phone goes into the folder albums.
// Only this computer reaches it, at a port of its own and with a secret in the address. It ends as soon as stdin closes, so it never outlives its owner.
import { createServer } from 'node:http';
import { randomBytes } from 'node:crypto';
import { mkdir, open, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { dirname, extname, join, resolve, sep } from 'node:path';
import { createInterface } from 'node:readline';
import { fileURLToPath } from 'node:url';
import * as dictation from './dictation.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const FOLDER = resolve(process.argv[2] ?? 'scenes');
const WORD = process.env.PREVIEW_WORD ?? randomBytes(18).toString('base64url'); // every address begins with it, and only who was told it gets in
const PAGE = resolve(process.argv[3] ?? join(HERE, 'page'));
const HOME = /^https?:\/\/(127\.0\.0\.1|localhost)(:\d{1,5})?$/;
let framed = HOME.exec(process.env.PREVIEW_FRAME ?? '')?.[0]; // the address of a window on this computer that may show the page in a frame. Else nobody may. {frame: address} on stdin names one that was opened later
const KINDS = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.glb': 'model/gltf-binary',
  '.jpg': 'image/jpeg', '.webp': 'image/webp', '.gif': 'image/gif', '.png': 'image/png', '.svg': 'image/svg+xml', '.wav': 'audio/wav', '.mp3': 'audio/mpeg' };
const PLACES = { page: PAGE, three: join(HERE, 'three'), scenes: join(FOLDER, 'scenes'), models: join(FOLDER, 'models'), pictures: join(FOLDER, 'pictures'), sounds: join(FOLDER, 'sounds'),
  switch: join(FOLDER, 'switch'), find: join(FOLDER, 'find'), images: join(HERE, '..', 'docs', 'images') };
const SHOTS = join(FOLDER, 'shots');
const ALBUMS = join(FOLDER, 'albums'); // pictures for the phone, until Python takes them
const LASTING = new Set(['models', 'pictures', 'three', 'sounds']); // their names change with what is in them
const MOST = 6 * 1024 * 1024;

const pages = new Set();
const cameras = new Set(); // hidden pages that only take pictures
const unseen = new Set(); // hidden ones that draw what the agent sees. No open pages: their line stays for seconds after their browser was ended
let shown = null;
let drawn = null; // what a page has drawn since it was to be shown. The first picture counts: an agent reads it while another page draws the same
let asked = null; // the question that lies over each page until the user answers it
let switches = null; // what the user can turn on there

const say = (what) => process.stdout.write(`${JSON.stringify(what)}\n`);
const told = () => say({ pages: pages.size, ...(cameras.size ? { cameras: cameras.size } : {}) });
const tell = (page, what) => page.write(`data: ${JSON.stringify(what)}\n\n`);

function answer(res, code, text, more = {}) {
  res.writeHead(code, { 'Content-Type': 'text/plain; charset=utf-8', 'Cache-Control': 'no-store', ...more });
  res.end(text);
}

async function body(req) {
  const parts = [];
  let size = 0;
  for await (const part of req) {
    size += part.length;
    if (size > MOST) throw new Error('too large');
    parts.push(part);
  }
  return Buffer.concat(parts);
}

async function front(res) {
  const nonce = randomBytes(12).toString('base64');
  const text = (await readFile(join(PAGE, 'index.html'), 'utf8')).replaceAll('{nonce}', nonce);
  res.writeHead(200, { 'Content-Type': KINDS['.html'], 'Cache-Control': 'no-store', ...(framed ? {} : { 'X-Frame-Options': 'DENY' }),
    'Content-Security-Policy': `default-src 'none'; script-src 'self' 'nonce-${nonce}'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' blob: data:; media-src 'self'; `
      + `base-uri 'none'; form-action 'none'; frame-ancestors ${framed ?? "'none'"}` });
  res.end(text);
}

async function file(res, place, name) {
  const root = PLACES[place];
  const path = resolve(root, name);
  const kind = KINDS[extname(path)];
  if (!path.startsWith(root + sep) || !kind) return answer(res, 404, 'not here');
  const opened = await open(path).catch(() => null);
  if (!opened) return answer(res, 404, 'not here');
  try {
    const about = await opened.stat();
    if (!about.isFile()) return answer(res, 404, 'not here');
    const data = await opened.readFile();
    res.writeHead(200, { 'Content-Type': kind, 'Content-Length': data.length, 'Cache-Control': LASTING.has(place) ? 'max-age=31536000, immutable' : 'no-store' });
    res.end(data);
  } finally {
    await opened.close();
  }
}

function listen(req, res, mine) {
  res.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-store', Connection: 'keep-alive' });
  mine.add(res);
  res.flushHeaders(); // else a page hears only with the first word that it is connected
  told();
  if (shown) tell(res, { show: shown });
  if (switches) tell(res, { switches });
  if (asked) tell(res, { ask: asked });
  if (mine === unseen) say({ came: true }); // else nobody could tell a slow browser from one that never comes
  req.on('close', () => {
    mine.delete(res);
    told();
  });
}

let parts = 0;
/** A picture is there as a whole or not at all. Two pages may draw the same one, and whoever read it while the second one was written got an empty file */
async function whole(path, data) {
  parts += 1;
  const part = `${path}.${parts}.part`;
  await writeFile(part, data);
  const end = Date.now() + 5000;
  while (Date.now() < end) { // the gap between two who read it is short, so it looks often
    try { return await rename(part, path); } catch (err) { if (!['EPERM', 'EACCES', 'EBUSY'].includes(err.code)) throw err; } // Windows, while somebody reads the one that is there
    await new Promise((go) => setTimeout(go, 2));
  }
  await rm(part);
  return writeFile(path, data); // somebody has it open for good, and the newest one counts
}

const server = createServer(async (req, res) => {
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('Referrer-Policy', 'no-referrer');
  res.setHeader('Cross-Origin-Resource-Policy', 'same-origin');
  try {
    const { port } = server.address();
    const own = [`127.0.0.1:${port}`, `localhost:${port}`];
    const [, word, place = '', ...rest] = decodeURIComponent(new URL(req.url, 'http://x').pathname).split('/');
    if (!own.includes(req.headers.host) || word !== WORD) return answer(res, 404, 'not here');
    if (req.method === 'GET') {
      if (place === '') return await front(res);
      if (place === 'speak') return answer(res, 200, JSON.stringify(await dictation.state(req.url.endsWith('?anew'))), { 'Content-Type': KINDS['.json'] });
      if (place === 'news') return listen(req, res, req.url.endsWith('?camera') ? cameras : req.url.endsWith('?unseen') ? unseen : pages);
      if (Object.hasOwn(PLACES, place)) return await file(res, place, rest.join('/'));
      return answer(res, 404, 'not here');
    }
    if (req.method !== 'POST' || !own.some((host) => req.headers.origin === `http://${host}`)) {
      if (Number(req.headers['content-length']) <= 65536) { // closed with something unread, Windows breaks the line, and the other side may never see the answer
        const late = setTimeout(() => req.destroy(), 2000);
        for await (const part of req) void part;
        clearTimeout(late);
      }
      return answer(res, 403, 'no');
    }
    const data = await body(req);
    const scene = /^[\w-]{1,60}$/.test(rest[0] ?? '') ? rest[0] : '';
    if (place === 'picture' && scene) {
      const path = resolve(SHOTS, `${scene}.jpg`);
      if (!path.startsWith(SHOTS + sep)) return answer(res, 404, 'not here');
      const late = drawn === scene;
      if (scene === shown) drawn = scene;
      if (!late) {
        await mkdir(SHOTS, { recursive: true });
        await whole(path, data);
        say({ picture: path, scene });
      }
    } else if (place === 'album' && scene && /^\w{1,20}$/.test(rest[1] ?? '')) {
      const kind = data.subarray(0, 4).toString('latin1') === 'RIFF' ? 'webp' : data[0] === 0xff && data[1] === 0xd8 ? 'jpg' : '';
      const path = resolve(ALBUMS, `${scene}-${rest[1]}.${kind}`);
      if (!kind || !path.startsWith(ALBUMS + sep)) return answer(res, 400, 'no picture');
      await mkdir(ALBUMS, { recursive: true });
      await whole(path, data);
    } else if (place === 'captured' && scene) {
      const captured = JSON.parse(data.toString('utf8'));
      say({ captured, scene });
    } else if (place === 'wants') { // the list of all there is, or something of it
      const wants = data.length <= 16384 ? JSON.parse(data.toString('utf8')) : null;
      if (!wants || typeof wants !== 'object' || Array.isArray(wants)) return answer(res, 400, 'not understood');
      say({ wants });
    } else if (place === 'said') {
      const { words = '', yes = false, ask = '', answer: pressed = '' } = JSON.parse(data.toString('utf8'));
      say({ said: String(words).slice(0, 2000), yes: Boolean(yes), scene, ...(pressed ? { ask: String(ask).slice(0, 40), answer: String(pressed).slice(0, 40) } : {}) });
    } else if (place === 'speak') { // a recording, which only becomes text in the box where it was spoken. Or a button about it: Python keeps that, as it does with the switch at the top
      if (dictation.LEAVES.includes(rest[0])) return answer(res, 200, JSON.stringify(await dictation.chosen(rest[0])), { 'Content-Type': KINDS['.json'] }); // Hex itself shall go. No agent has a part in that
      if (dictation.ANSWERS.includes(rest[0])) say({ said: '', yes: false, scene: '', ask: 'offer voice input', answer: rest[0] });
      return answer(res, 200, JSON.stringify(rest[0] ? {} : await dictation.heard(data, req.headers['content-type'] ?? '')), { 'Content-Type': KINDS['.json'] });
    } else if (place === 'flags' && scene) {
      const flags = JSON.parse(data.toString('utf8'));
      say({ flags: Array.isArray(flags) ? flags.slice(0, 40) : [], scene });
    } else if (place === 'came') { // a hidden page has heard of the next picture
      say({ came: true, scene });
    } else if (place === 'trouble') {
      say({ trouble: data.toString('utf8').slice(0, 1500), scene });
    } else {
      return answer(res, 404, 'not here');
    }
    answer(res, 200, 'ok');
  } catch (err) {
    if (!res.headersSent) answer(res, 500, 'that went wrong');
    say({ trouble: String(err?.message ?? err) });
  }
});

server.listen(Number(process.env.PREVIEW_PORT ?? 0), '127.0.0.1', () => say({ ready: `http://127.0.0.1:${server.address().port}/${WORD}/` }));

createInterface({ input: process.stdin }).on('line', (line) => {
  try {
    const what = JSON.parse(line);
    if ('frame' in what) { framed = HOME.exec(what.frame)?.[0] ?? framed; return; }
    if (what.show) [shown, drawn] = [what.show, null];
    if ('ask' in what && (what.ask === null || what.ask.answers)) asked = what.ask; // the list names the page that asks in the same word
    if (what.switches) switches = what.switches;
    for (const page of [...pages, ...cameras, ...unseen]) tell(page, what);
  } catch (err) {
    say({ trouble: `not understood: ${err.message}` });
  }
}).on('close', () => process.exit(0));
setInterval(() => { for (const page of [...pages, ...cameras, ...unseen]) page.write(': still here\n\n'); }, 20000).unref();
