// Everything at hand: a list of all that the open module has, by tabs, and a click shows it. Python writes the list and draws what is asked for; only the rows that one sees are built.
const HIGH = 66; // pixels of a row, as in look.css
const HEAD = 34; // pixels of a small heading, as in look.css
const MORE = 4; // rows built above and below what is seen
const PAUSE = 260; // milliseconds: who holds an arrow key passes by, and only where they stop is something drawn
const ICONS = {
  area: 'M3 20l5-9 4 6 3-5 6 8zM16 5.5a1.6 1.6 0 1 0 .1 0', person: 'M12 4a3 3 0 1 0 .1 0M5.5 20c0-4.5 2.8-7 6.5-7s6.5 2.5 6.5 7', thing: 'M12 3l8 4.5v9L12 21l-8-4.5v-9zM12 12l8-4.5M12 12v9M12 12L4 7.5',
  sound: 'M4 10v4h3l5 4V6L7 10zM15.5 9.5a4 4 0 0 1 0 5M18 7a8 8 0 0 1 0 10', spell: 'M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8zM18.5 16l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7z',
  talk: 'M4 5h16v11H11l-5 4v-4H4zM8 9h8M8 12h5', quest: 'M6 3h9l3 3v15H6zM9 9h6M9 13h6M9 17h3', script: 'M9 7l-5 5 5 5M15 7l5 5-5 5', shop: 'M4 10l2-6h12l2 6M5 10v10h14V10M4 10h16M10 20v-5h4v5', encounter: 'M5 19L17 5l2-1-1 2L6 18M19 19L7 5 5 4l1 2 12 12',
  scene: 'M3 12s3.4-6 9-6 9 6 9 6-3.4 6-9 6-9-6-9-6zM12 9.5a2.5 2.5 0 1 0 .1 0' };
const EARLIER = 4; // the group of previews that a newer one took the place of, as in switcher.py
const FEW = 40; // keys that Python hears of at once
const store = { get: (name) => { try { return sessionStorage.getItem(name); } catch { return null; } }, set: (name, value) => { try { sessionStorage.setItem(name, value); } catch { /* then a reload begins anew */ } } };
const plain = (text) => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();

function element(kind, text, more = {}) {
  const made = Object.assign(document.createElement(kind), more);
  if (text !== undefined) made.textContent = text;
  return made;
}

function icon(name) {
  const picture = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  picture.setAttribute('viewBox', '0 0 24 24');
  picture.setAttribute('aria-hidden', true);
  const line = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  line.setAttribute('d', ICONS[name] ?? ICONS.thing);
  picture.append(line);
  return picture;
}

/** What fits the words: {words, many: how many in each tab, wide: whether hits of all tabs stand together, found}. narrow: only in this tab, for the user pressed it */
export function hits(rows, tabs, text, tab, narrow) {
  const words = plain(text).split(/\s+/).filter(Boolean);
  const fit = rows.filter((row) => words.every((word) => row.words.includes(word)));
  const wide = words.length > 0 && !narrow;
  const of = (n) => fit.filter((row) => row.tab === n);
  return { words, wide, many: tabs.map((_, n) => of(n).filter((row) => words.length || row.group !== EARLIER).length), found: wide ? tabs.flatMap((_, n) => of(n)) : of(tab) };
}

export class Switcher {
  /** ask(what): sends a wish to Python. see(scene, key): shows a scene that is there */
  constructor(panel, button, ask, see) {
    Object.assign(this, { panel, button, ask, see, me: Math.random().toString(36).slice(2, 12) });
    this.part = (name) => panel.querySelector(`.${name}`);
    this.box = this.part('rows');
    this.search = panel.querySelector('input');
    [this.rows, this.tabs, this.groups, this.found, this.lines, this.at, this.now, this.waits] = [[], [], [], [], [], -1, '', ''];
    this.tab = Number(store.get('tab') ?? 0);
    this.search.value = store.get('looks') ?? '';
    button.addEventListener('click', () => this.open(panel.hidden));
    this.part('close').addEventListener('click', () => this.open(false));
    this.search.addEventListener('input', () => { store.set('looks', this.search.value); [this.at, this.narrow] = [-1, false]; this.sift(); this.box.scrollTop = 0; });
    this.box.addEventListener('scroll', () => this.draw(), { passive: true });
    this.box.addEventListener('click', (event) => { const row = event.target.closest('[data-n]'); if (row) this.go(Number(row.dataset.n), 0, true); });
    panel.addEventListener('keydown', (event) => this.key(event));
    new ResizeObserver(() => this.draw()).observe(this.box);
    if (store.get('open') && !document.documentElement.classList.contains('framed')) this.open(true, false);
    this.read();
  }

  open(on, first = true) {
    this.panel.hidden = !on;
    this.button.setAttribute('aria-expanded', on);
    document.body.classList.toggle('hand', on);
    store.set('open', on ? '1' : '');
    if (on) this.sift();
    if (on && this.at >= 0) this.box.scrollTop = this.found[this.at].top - HEAD - HIGH; // where one was
    if (on && first) this.search.focus({ preventScroll: true });
    if (!on) { this.ask({ near: [] }); this.button.focus({ preventScroll: true }); }
  }

  /** The page can hear now: before that, the answer would come to nobody */
  hears() {
    this.ask({ list: true });
    if (!this.panel.hidden) [this.told, this.built] = ['', ''];
    this.draw();
  }

  /** The newest list */
  async read() {
    const got = await fetch('switch/list.json', { cache: 'no-store' }).catch(() => null);
    if (!got?.ok) return;
    const all = await got.json();
    [this.tabs, this.groups] = [all.tabs, all.groups];
    this.rows = all.rows.map(([key, tab, title, said, group, small, shown, sort, file]) => ({ key, tab, title, said, group, small, shown, sort, file, words: plain(`${title} ${said} ${key.split(':')[1]}`) }));
    this.part('from').textContent = all.module ? `${all.module}${all.open ? '' : ', as it was last saved'}` : 'No module is open';
    this.button.querySelector('b').textContent = this.rows.length || '';
    const key = this.found[this.at]?.key;
    this.sift(key);
  }

  /** What fits the words of the search, in all tabs until one of them is pressed. key: the row that stays marked */
  sift(key = this.found[this.at]?.key) {
    if (this.panel.hidden) return;
    if (this.tab >= this.tabs.length) this.tab = 0;
    const { words, many, wide, found } = hits(this.rows, this.tabs, this.search.value, this.tab, this.narrow);
    [this.wide, this.found] = [wide, found];
    this.at = this.found.findIndex((row) => row.key === (key ?? this.now));
    this.part('tabs').replaceChildren(...this.tabs.map(([name], n) => {
      const tab = element('button', undefined, { type: 'button', id: `tab${n}`, tabIndex: n === this.tab ? 0 : -1 });
      tab.setAttribute('role', 'tab');
      tab.setAttribute('aria-selected', n === this.tab && !this.wide);
      tab.setAttribute('aria-controls', this.box.id);
      tab.append(element('span', name), element('b', many[n]));
      tab.classList.toggle('bare', !many[n]);
      tab.addEventListener('click', () => this.turn(n));
      return tab;
    }));
    this.box.setAttribute('aria-label', 'Found in all tabs');
    if (wide) this.box.removeAttribute('aria-labelledby');
    else this.box.setAttribute('aria-labelledby', `tab${this.tab}`);
    const none = this.part('none');
    none.hidden = this.found.length > 0;
    const other = many.findIndex(Boolean);
    none.replaceChildren(!this.tabs.length ? 'The list comes with the first step of your agent.' : words.length ? `Nothing here is called "${this.search.value.trim()}".` : this.tabs[this.tab][1]);
    if (!this.found.length && words.length && other >= 0) {
      const go = element('button', `${many[other]} in ${this.tabs[other][0]}`, { type: 'button' });
      go.addEventListener('click', () => this.turn(other));
      none.append(' ', go);
    }
    this.lay();
    this.built = '';
    this.draw();
  }

  /** Where each row stands, and the small headings between them. One heading alone says nothing */
  lay() {
    const of = (row) => (this.wide ? this.tabs[row.tab][0] : this.groups[row.group]);
    const heads = this.wide || new Set(this.found.map(of)).size > 1 || this.found[0]?.group === EARLIER;
    let top = 0;
    this.lines = [];
    this.found.forEach((row, n) => {
      if (heads && (!n || of(row) !== of(this.found[n - 1]))) {
        this.lines.push({ top, high: HEAD, words: of(row) });
        top += HEAD;
      }
      this.lines.push({ top, high: HIGH, row, n });
      row.top = top;
      top += HIGH;
    });
    this.part('all').style.height = `${top}px`;
  }

  turn(n, there = false) {
    this.tab = (n + this.tabs.length) % this.tabs.length;
    this.narrow = true;
    store.set('tab', this.tab);
    this.at = -1;
    this.sift();
    this.box.scrollTop = 0;
    if (there) this.part('tabs').children[this.tab].focus();
  }

  /** Builds the rows that are seen, and tells Python which of them have no small picture yet */
  draw() {
    if (this.panel.hidden) return;
    const [from, to] = [this.box.scrollTop - MORE * HIGH, this.box.scrollTop + this.box.clientHeight + MORE * HIGH];
    const first = Math.max(0, this.lines.findIndex((line) => line.top + line.high > from));
    const after = this.lines.findIndex((line) => line.top >= to);
    const lines = this.lines.slice(first, after < 0 ? undefined : after);
    const last = first + lines.length;
    const built = `${first} ${last} ${this.at} ${this.now} ${this.waits}`;
    if (built === this.built) return;
    this.built = built;
    this.part('all').replaceChildren(...lines.map((line) => (line.row ? this.row(line.row, line.n) : this.head(line))));
    if (lines.some((line) => line.n === this.at)) this.box.setAttribute('aria-activedescendant', `row${this.at}`);
    else this.box.removeAttribute('aria-activedescendant');
    clearTimeout(this.telling);
    this.telling = setTimeout(() => {
      const away = (row) => (row.top + HIGH <= this.box.scrollTop || row.top >= this.box.scrollTop + this.box.clientHeight ? 1 : 0); // what is in sight goes first, then the rows built above and below it
      const near = lines.flatMap((line) => line.row ?? []).filter((row) => !row.small && !row.sort).sort((a, b) => away(a) - away(b)).slice(0, FEW).map((row) => row.key);
      if (String(near) !== this.told) this.ask({ near });
      this.told = String(near);
    }, 300);
  }

  head(line) {
    const made = element('div', line.words, { className: 'head' });
    made.setAttribute('role', 'presentation');
    made.style.top = `${line.top}px`;
    return made;
  }

  row(row, n) {
    const made = element('div', undefined, { id: `row${n}`, className: 'row' });
    made.setAttribute('role', 'option');
    made.setAttribute('aria-selected', row.key === this.now);
    made.setAttribute('aria-setsize', this.found.length);
    made.setAttribute('aria-posinset', n + 1);
    made.dataset.n = n;
    made.style.top = `${row.top}px`;
    made.classList.toggle('at', n === this.at);
    made.classList.toggle('waits', row.key === this.waits);
    const small = element('span', undefined, { className: 'small' });
    if (row.small) small.append(Object.assign(new Image(), { src: `switch/${row.small}.jpg${row.anew ? `?${row.anew}` : ''}`, alt: '', draggable: false }));
    else small.append(icon(row.sort || row.key.split(':')[0]));
    const told = element('span', undefined, { className: 'words' });
    const said = element('span', row.key === this.waits ? 'Is being drawn' : row.said);
    if (row.shown) said.prepend(element('i', 'Not made yet'), ' ');
    if (row.file && row.key !== this.waits) said.append(row.said ? ' ' : '', element('small', row.file));
    told.append(element('strong', row.title), said);
    made.append(small, told);
    return made;
  }

  /** To a row, and shows it: at once, or when nobody has gone on for a moment */
  go(n, pause = PAUSE, close = false) {
    if (!this.found.length) return;
    this.at = Math.max(0, Math.min(this.found.length - 1, n));
    const { top } = this.found[this.at];
    if (top < this.box.scrollTop + HEAD) this.box.scrollTop = top - HEAD; // with the heading above it
    else if (top + HIGH > this.box.scrollTop + this.box.clientHeight) this.box.scrollTop = top + HIGH - this.box.clientHeight;
    this.draw();
    clearTimeout(this.going);
    this.going = setTimeout(() => this.pick(this.found[this.at], close), pause);
  }

  /** close: it was chosen, not passed by. Where the list covers the picture, it goes away then */
  pick(row, close) {
    if (!row) return;
    if (close && matchMedia('(max-width: 1100px)').matches) this.open(false);
    if (row.key === this.now && !this.waits) return;
    this.waits = row.key;
    this.button.classList.add('waits');
    this.draw();
    if (row.key.startsWith('scene:')) this.see(row.key.slice(6), row.key);
    else this.ask({ draw: row.key, ask: this.me });
  }

  has(key) {
    return this.rows.some((row) => row.key === key);
  }

  /** From a page of text to another row: its tab opens, for one may want what stands beside it */
  choose(key) {
    const row = this.rows.find((one) => one.key === key);
    if (!row) return;
    if (!this.panel.hidden) {
      this.search.value = '';
      store.set('looks', '');
      this.tab = row.tab;
      store.set('tab', row.tab);
      this.sift(key);
      if (this.at >= 0) this.box.scrollTop = this.found[this.at].top - HEAD - HIGH;
    }
    this.pick(row, false);
  }

  /** One thing of a plan: from the list if it is there. A sword of the game stands in none, and Python finds it all the same */
  look(key) {
    if (this.has(key)) return this.choose(key);
    this.waits = key;
    this.button.classList.add('waits');
    return this.ask({ draw: key, ask: this.me });
  }

  /** The next or the one before, also from the picture */
  step(way) {
    if (this.panel.hidden) this.open(true, false);
    this.go(this.at < 0 ? 0 : this.at + way);
  }

  /** What Python says. -> whether it was for the list */
  heard(what) {
    if (what.list) this.read();
    if (what.small) {
      for (const row of this.rows) if (row.key in what.small) [row.small, row.anew] = [what.small[row.key], Date.now()];
      this.built = '';
      this.draw();
    }
    if (what.ask !== this.me || what.key !== this.waits) return;
    if (what.picked) this.see(what.picked, what.key);
    else this.shows(this.now);
  }

  /** The page shows this one now, or something that isn't from the list */
  shows(key) {
    this.now = key;
    this.waits = '';
    this.button.classList.remove('waits');
    this.draw();
  }

  key(event) {
    if (event.key === 'Escape') {
      event.stopPropagation();
      if (this.search.value) { this.search.value = ''; store.set('looks', ''); this.sift(); this.search.focus(); } else this.open(false);
      return;
    }
    const tab = event.target.closest('[role=tab]');
    const way = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (tab && way) { event.preventDefault(); event.stopPropagation(); this.turn(this.tab + way, true); return; }
    const page = Math.floor(this.box.clientHeight / HIGH) - 1;
    const to = { ArrowDown: this.at + 1, ArrowUp: this.at - 1, PageDown: this.at + page, PageUp: this.at - page, Home: 0, End: this.found.length - 1 }[event.key];
    const typing = event.target === this.search;
    if (to !== undefined && !(typing && ['Home', 'End'].includes(event.key))) { event.preventDefault(); event.stopPropagation(); this.go(to); }
    if (event.key === 'Enter' && (typing || event.target === this.box)) { event.preventDefault(); this.go(Math.max(0, this.at), 0, true); }
  }
}
