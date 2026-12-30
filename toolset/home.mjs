// The toolset on a phone. It is a second door, and there is none until somebody presses "On my phone" in the window, nor any longer than the program runs. It opens on the address that this computer has in the
// home network and on no other, and whoever stands outside of that network isn't even answered, also if a router lets them through. The way in is a code that the window shows as a picture: it
// counts once and for ten minutes. The phone that has used it gets a key of its own, which no picture and no address shows.
//
//   TOOLSET_HOME=[...]    other networks than those of this computer, in JSON: [{name, address, netmask}]. For tests, and only for addresses that never leave the computer
import { execFile } from 'node:child_process';
import { randomBytes, timingSafeEqual } from 'node:crypto';
import { createServer } from 'node:http';
import { networkInterfaces } from 'node:os';

const LASTS = 10 * 60 * 1000; // milliseconds that a code counts, and that the door stays open if nobody comes
const KEPT = 12 * 60 * 60; // seconds that a phone keeps its key. The key ends with the program in any case
const MOST = 8; // phones
const OFTEN = 20 * 1000; // milliseconds between two looks at whether this is still the same home
const HOMES = [['10.0.0.0', 8], ['172.16.0.0', 12], ['192.168.0.0', 16]]; // addresses that exist only behind a router, see RFC 1918
const KINDS = [[/iPhone/, 'iPhone'], [/iPad/, 'iPad'], [/Android.*Mobile/, 'Android phone'], [/Android/, 'Android tablet'], [/Windows/, 'Windows computer'], [/Macintosh/, 'Mac or iPad'], [/Linux/, 'Linux computer']];
const secret = () => randomBytes(18).toString('base64url');
const same = (one, other) => one.length === other.length && timingSafeEqual(Buffer.from(one), Buffer.from(other));

const number = (address) => address.split('.').reduce((all, one) => all * 256 + Number(one), 0);
const IPV4 = /^\d{1,3}(\.\d{1,3}){3}$/;
/** Whether both lie in the same network: as many first bits as the mask has are alike */
const together = (one, other, mask) => { const part = 2 ** 32 - number(mask); return Math.floor(number(one) / part) === Math.floor(number(other) / part); };
const maskOf = (bits) => [24, 16, 8, 0].map((shift) => ((2 ** 32 - 2 ** (32 - bits)) / 2 ** shift) % 256 | 0).join('.');
/** Whether this address exists only behind a router */
export const ofAHome = (address) => IPV4.test(address) && HOMES.some(([base, bits]) => together(address, base, maskOf(bits)));
/** Whether who calls lives in the same network. ours: {address, netmask} */
export function neighbor(caller = '', ours) {
  const address = caller.replace(/^::ffff:/, '');
  return IPV4.test(address) && together(address, ours.address, ours.netmask) && together(address, ours.address, '255.0.0.0');
}

/** What Windows calls each network: {its name: 0 public, 1 private, 2 of a company}. null: nobody can say */
const categories = (platform = process.platform) => (platform !== 'win32' ? Promise.resolve(null) : new Promise((done) => {
  execFile('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command', "ConvertTo-Json -Compress @(Get-NetConnectionProfile | ForEach-Object { @($_.InterfaceAlias, [int]$_.NetworkCategory) } | ForEach-Object { \"$_\" })"],
    { windowsHide: true, timeout: 20000 }, (err, out) => {
      try { const all = JSON.parse(out); done(Object.fromEntries(all.flatMap((one, n) => (n % 2 ? [] : [[one, Number(all[n + 1])]])))); } catch { done(null); }
    });
}));

/** The home networks of this computer: [{name, address, netmask, sure: the computer itself says so}]. Those that Windows calls public are none, and networks of virtual machines have no name there */
export async function networks({ env = process.env, interfaces = networkInterfaces, asks = categories } = {}) {
  if (env.TOOLSET_HOME) return JSON.parse(env.TOOLSET_HOME).filter(({ address }) => address.startsWith('127.'));
  const all = Object.entries(interfaces()).flatMap(([name, own]) => own.filter(({ family, internal, address }) => (family === 'IPv4' || family === 4) && !internal && ofAHome(address)).map(({ address, netmask }) => ({ name, address, netmask })));
  if (!all.length) throw new Error('This computer is in no home network just now. Phone and computer have to be in the same one, by cable or by Wi-Fi.');
  const known = await asks();
  if (!known) return all;
  const its = all.filter(({ name }) => known[name] >= 1).map((one) => ({ ...one, sure: true }));
  if (!its.length) {
    const open = all.find(({ name }) => known[name] === 0);
    throw new Error(open ? `Windows calls the network "${open.name}" public, as in a hotel or a café. The toolset opens for a phone only at home. If this is your home: Windows settings, Network & internet, "${open.name}", Private network.`
      : 'Windows knows no home network just now. Phone and computer have to be in the same one, by cable or by Wi-Fi.');
  }
  return its;
}

const front = (nonce) => `<!DOCTYPE html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Toolset</title>
<style>body { margin: 0; min-height: 100vh; display: grid; place-items: center; background: #161a22; color: #e8e2d4; font: 18px/1.5 system-ui, sans-serif } p { padding: 24px; max-width: 26em }</style>
<p id="said">Opening the toolset ...</p>
<script nonce="${nonce}">fetch('in', { method: 'POST' }).then((got) => { if (!got.ok) throw 0; return got.json(); }).then(({ to }) => location.replace(to)).catch(() => { document.getElementById('said').textContent = 'This code has been used already, or it is too old. Press "Another code" in the window on your computer, and scan it.'; });</script></html>`;

export class Home {
  /** handles(req, res, {own, word, far}): who answers what a phone asks for once it is in. news(): something of this is another one now */
  constructor({ handles, news = () => {}, finds = networks, interfaces = networkInterfaces, clock = Date.now, lasts = LASTS }) {
    Object.assign(this, { handles, news, finds, interfaces, clock, lasts, looked: 0, phones: new Map(), server: null, code: '', till: 0 });
  }

  /** What the window shows */
  state() {
    const fresh = this.server && this.code && this.clock() < this.till;
    return { on: Boolean(this.server), url: fresh ? `http://${this.host}/${this.code}/` : '', network: this.net?.name ?? '', others: (this.nets ?? []).map(({ name }) => name).filter((name) => name !== this.net?.name),
      phones: [...this.phones.values()].map(({ name, since }) => ({ name, since })) };
  }

  /** name: which of the networks, if there are several */
  async open(name = '') {
    if (this.server && (!name || name === this.net.name)) return this.anew();
    await this.shut();
    this.nets = await this.finds();
    this.net = this.nets.find((one) => one.name === name) ?? this.nets[0];
    const server = createServer((req, res) => this.hears(req, res).catch(() => res.destroy()));
    server.on('connection', (line) => { if (!neighbor(line.remoteAddress, this.net)) line.destroy(); });
    await new Promise((done, fails) => { server.once('error', fails); server.listen(0, this.net.address, done); });
    this.server = server;
    this.host = `${this.net.address}:${server.address().port}`;
    this.looked = this.clock();
    this.watch = setInterval(() => this.look().catch(() => this.shut()), OFTEN);
    this.watch.unref();
    return this.anew();
  }

  /** A laptop goes from home to a café with the door open, and may even get the same address there. So the door shuts as soon as its address is gone, and after a sleep it stays only if the computer says that this is the same home */
  async look() {
    const now = this.clock(), slept = now - this.looked > 3 * OFTEN, { name, address } = this.net;
    this.looked = now;
    if (!Object.values(this.interfaces()).flat().some((one) => one.address === address)) return this.shut();
    if (slept && !(await this.finds().catch(() => [])).some((one) => one.sure && one.name === name && one.address === address)) return this.shut();
    return this.state();
  }

  /** Another code. The one before counts no longer, and who is in stays in */
  anew() {
    if (!this.server) return this.state();
    this.code = secret();
    this.till = this.clock() + this.lasts;
    clearTimeout(this.late);
    this.late = setTimeout(() => { this.code = ''; if (this.phones.size) this.news(); else this.shut(); }, this.lasts);
    this.late.unref();
    this.news();
    return this.state();
  }

  async shut() {
    clearTimeout(this.late);
    clearInterval(this.watch);
    const { server } = this;
    Object.assign(this, { server: null, code: '', host: '' });
    this.phones.clear();
    if (server) { server.close(); server.closeAllConnections(); this.news(); }
    return this.state();
  }

  async hears(req, res) {
    const refuse = (code = 404) => { res.writeHead(code, { 'Content-Type': 'text/plain', 'Cache-Control': 'no-store' }); res.end(code === 404 ? 'not here' : 'no'); };
    res.setHeader('X-Content-Type-Options', 'nosniff');
    res.setHeader('Referrer-Policy', 'no-referrer');
    if (!this.server || req.headers.host !== this.host) return refuse(); // another page that points its name here
    const [, word, ...rest] = new URL(req.url, 'http://x').pathname.split('/');
    if (this.code && word === this.code) {
      if (this.clock() >= this.till) return refuse();
      if (req.method === 'GET' && rest.join('/') === '') { // a page that has to be read by somebody: what only looks where a code leads to, such as a messenger, doesn't use it up
        const nonce = randomBytes(12).toString('base64');
        res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store', 'X-Frame-Options': 'DENY', 'Content-Security-Policy': `default-src 'none'; script-src 'nonce-${nonce}'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'` });
        return res.end(front(nonce));
      }
      if (req.method !== 'POST' || rest.join('/') !== 'in' || req.headers.origin !== `http://${this.host}` || this.phones.size >= MOST) return refuse(403);
      const [its, key] = [secret(), secret()];
      this.code = '';
      this.phones.set(its, { key, since: this.clock(), name: KINDS.find(([kind]) => kind.test(req.headers['user-agent'] ?? ''))?.[1] ?? 'Another device' });
      res.writeHead(200, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', 'Set-Cookie': `toolset=${key}; HttpOnly; SameSite=Strict; Path=/${its}/; Max-Age=${KEPT}` });
      res.end(JSON.stringify({ to: `/${its}/` }));
      return this.news();
    }
    const phone = this.phones.get(word), key = /(?:^|;\s*)toolset=([\w-]{24})(?:;|$)/.exec(req.headers.cookie ?? '')?.[1] ?? '';
    if (!phone || !same(key, phone.key)) return refuse();
    return this.handles(req, res, { own: [this.host], word, far: true });
  }
}
