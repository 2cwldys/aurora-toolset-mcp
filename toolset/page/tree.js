// The module as a tree: areas with all that stands in them, blueprints, conversations, scripts, quests and factions. Rows are only made for what is open, for a large module has thousands
import { at, spoken } from './crew.js';
import { $, KINDS, adds, element, sign } from './small.js';

const ORDER = ['creature', 'placeable', 'door', 'waypoint', 'store', 'merchant', 'trigger', 'encounter', 'sound', 'item'];
const MOST = 300; // rows that a search shows

const group = (key, title, icon, below, more = {}) => ({ key, title, icon, below, many: below.length, ...more });

/** The answer of aurora://module as nodes: {key, title, icon, below, many} */
export function nodes(module) {
  const areas = module.areas.map((area) => {
    const those = Object.groupBy(area.things, ([kind]) => kind);
    return group(`area:${area.code}`, area.title, 'area', ORDER.filter((kind) => those[kind]).map((kind) => group(`in:${area.code}/${kind}`, KINDS[kind][1], kind,
      those[kind].map(([, n, name, tag, code, , , fixed]) => ({ key: `thing:${area.code}/${kind}/${n}`, title: name || tag || code, tag, code, icon: kind, where: area.title, ...(fixed ? { fixed: true } : {}) })), { kinds: true })), { many: area.things.length, crew: at(module.crew, area.title), said: area.code });
  });
  const blueprints = ORDER.filter((kind) => module.blueprints[kind]).map((kind) => group(`prints:${kind}`, KINDS[kind][1], kind,
    module.blueprints[kind].map(([file, title, tag]) => ({ key: `blueprint:${file}`, title, tag, code: file, icon: kind, where: 'Blueprints' })), { kinds: true }));
  const rows = (kind, those) => those.map(([code, title, said]) => ({ key: `${kind}:${code}`, title, said, code, icon: kind, where: { talk: 'Conversations', script: 'Scripts', quest: 'Journal', window: 'Windows in the game' }[kind] }));
  return [
    { key: 'module', title: module.title || module.name, icon: 'module' },
    group('areas', 'Areas', '', areas, { head: true, add: 'New area (Ctrl+Alt+A)' }),
    group('prints', 'Blueprints', '', blueprints, { head: true, many: Object.values(module.blueprints).flat().length }),
    group('talks', 'Conversations', '', rows('talk', module.talks), { head: true, add: 'New conversation' }),
    group('scripts', 'Scripts', '', rows('script', module.scripts), { head: true, add: 'New script' }),
    group('quests', 'Journal', '', rows('quest', module.quests), { head: true, add: 'New quest' }),
    group('windows', 'Windows in the game', '', rows('window', module.windows ?? []), { head: true, add: 'New window' }),
    group('factions', 'Factions', '', module.factions.map((title, n) => ({ key: `faction:${n}`, title, icon: 'faction', where: 'Factions' })), { head: true, add: 'New faction' }),
  ].filter((one) => one.key === 'module' || one.many || one.add);
}

export class Tree {
  /** chosen(key, more): a row was clicked. more: 'one' with Ctrl, 'all' with Shift, which means all up to there. none: what stands there if a search finds nothing */
  constructor(place, chosen, none = 'Nothing in this module is called so.') {
    Object.assign(this, { place, chosen, none, many: [], all: [], more: [], open: new Set(['areas']), key: '', words: '' });
    place.addEventListener('click', (event) => { if (event.target.closest('.add')) this.press(event.target.closest('.row').dataset.key); else this.clicked(event.target.closest('.row'), event.shiftKey ? 'all' : adds(event) ? 'one' : ''); });
    place.addEventListener('keydown', (event) => this.typed(event));
  }

  show(module) {
    this.fill(nodes(module));
  }

  fill(all) {
    this.all = all;
    this.draw();
  }

  /** All that one can choose, without the headings */
  keys(those = this.all) {
    return those.flatMap((one) => [...(/^(area|thing|blueprint|talk|script|quest|window|faction):/.test(one.key) ? [one.key] : []), ...(one.below ? this.keys(one.below) : [])]);
  }

  /** The way from the top to a node with this key, itself included */
  way(key, those = this.all) {
    for (const one of those) {
      if (one.key === key) return [one];
      const rest = one.below && this.way(key, one.below);
      if (rest?.length) return [one, ...rest];
    }
    return [];
  }

  choose(key) {
    this.key = key;
    this.at = ''; // the arrows go on from here
    if (!this.words) for (const one of this.way(key).slice(0, -1)) this.open.add(one.key);
    this.draw();
    const row = this.place.querySelector('[aria-selected=true]');
    const [at, of] = [row, this.place].map((one) => one?.getBoundingClientRect());
    if (row && (at.top < of.top || at.bottom > of.bottom)) row.scrollIntoView({ block: 'center' }); // with what stands around it. A row that is there already stays under the pointer
  }

  search(words) {
    this.words = words.trim().toLowerCase();
    if (this.words) this.draw(); else this.choose(this.key); // what was chosen in the search is found in the tree, too
  }

  rows() {
    const out = [];
    const flat = (those, deep) => {
      for (const one of those) {
        out.push([one, deep]);
        if (one.below && this.open.has(one.key)) flat(one.below, deep + (one.head ? 0 : 1));
      }
    };
    if (!this.words) { flat(this.all, 0); return out; }
    const parts = this.words.split(/\s+/);
    const look = (those) => {
      for (const one of those) {
        if (!one.head && !one.kinds) {
          const its = [one.title, one.tag, one.code, one.said, one.where].filter(Boolean).join(' ').toLowerCase();
          if (parts.every((part) => its.includes(part))) out.push([one, 0]);
        }
        if (one.below) look(one.below);
      }
    };
    look(this.all);
    const named = ([one]) => parts.every((part) => one.title.toLowerCase().includes(part)); // "road" means the road before all that lies in "Roads, streams and walls"
    return [...out.filter(named), ...out.filter((one) => !named(one))].slice(0, MOST).concat(this.more.map((one) => [one, 0])); // more: what was found otherwise, see everywhere.js
  }

  draw() {
    const rows = this.rows();
    this.shown = rows.map(([one]) => one);
    const said = (one) => `${one.title}|${one.where}`;
    const many = Map.groupBy(this.shown.filter(({ key, code }) => code && /^(put|blueprint):/.test(key)), said);
    this.place.replaceChildren(...rows.map(([one, deep]) => {
      const row = element('div', undefined, { className: `row${one.head ? ' head' : ''}${one.found ? ' found' : ''}${one.key === (this.at || this.key) ? ' at' : ''}` });
      row.dataset.key = one.key;
      row.id = `row:${one.key}`;
      row.setAttribute('role', 'treeitem');
      row.setAttribute('aria-selected', one.key === this.key || this.many.includes(one.key));
      row.style.setProperty('--deep-in', deep);
      if (one.below && !this.words) { row.setAttribute('aria-expanded', this.open.has(one.key)); row.append(sign('fold', 'fold')); }
      else if (deep && !this.words) row.append(element('span', '', { className: 'fold' })); // so that it stands below the names, and not below the arrows
      if (one.icon) row.append(sign(one.icon));
      row.append(element('span', one.title, { title: [one.title, one.tag, one.code].filter(Boolean).join('\n') }));
      const more = one.code && many.get(said(one))?.length > 1 ? one.code : this.words && !one.head ? one.where : one.below ? one.many : one.fixed ? 'fixed' : one.size ?? ''; // five barrels in one folder: their files tell them apart
      if (one.crew?.length) row.append(element('b', one.crew.map(({ who, mine }) => (mine ? 'you' : who)).join(', '), { className: `crew${one.crew.every(({ mine }) => mine) ? ' mine' : ''}`, title: `At work here: ${spoken(one.crew)}` }));
      if (more) row.append(element('i', more));
      if (one.add) row.append(element('button', one.word ?? '+', { type: 'button', className: one.word ? 'add word' : 'add', title: one.add, tabIndex: -1 })); // whoever works with the keys has a key for it
      return row;
    }));
    this.place.setAttribute('aria-activedescendant', `row:${this.at || this.key}`);
    if (!rows.length) this.place.append(element('p', this.none, { className: 'none' }));
    this.drawn?.();
  }

  press(key) {
    const { press } = this.shown.find((one) => one.key === key) ?? {};
    if (press) press(); else this.added(key);
  }

  clicked(row, more = '') {
    const one = row && this.shown.find(({ key }) => key === row.dataset.key);
    if (!one) return;
    if (one.go) { this.mark(one); one.go(); return; }
    const only = one.head || one.kinds; // a heading only opens and shuts
    if (one.below && !this.words && (only || this.key === one.key || !this.open.has(one.key))) this.fold(one, only || this.key === one.key ? !this.open.has(one.key) : true);
    if (!only) this.chosen(one.key, more && /^(thing|area|blueprint):/.test(one.key) ? more : '');
  }

  /** Those of its kind in the rows from the chosen one to this one: things, areas or blueprints */
  upTo(key) {
    const [from, to] = [this.key, key].map((one) => this.shown.findIndex((other) => other.key === one)).sort((a, b) => a - b);
    return from < 0 ? [key] : this.shown.slice(from, to + 1).map((one) => one.key).filter((one) => one.split(':')[0] === key.split(':')[0]);
  }

  fold(one, open) {
    if (open) this.open.add(one.key); else this.open.delete(one.key);
    this.draw();
  }

  typed(event) {
    const at = this.shown?.findIndex(({ key }) => key === (this.at || this.key)) ?? -1;
    const one = this.shown?.[at];
    const step = { ArrowDown: 1, ArrowUp: -1, PageDown: 12, PageUp: -12 }[event.key];
    if (step) {
      const next = this.shown[Math.max(0, Math.min(this.shown.length - 1, at + step))];
      if (next) this.mark(next);
    } else if (event.key === 'ArrowRight' && one?.below) this.fold(one, true);
    else if (event.key === 'ArrowLeft' && one?.below) this.fold(one, false);
    else if ((event.key === 'Enter' || event.key === ' ') && one) this.clicked(this.place.querySelector(`[data-key="${CSS.escape(one.key)}"]`));
    else return;
    event.preventDefault();
    if (this.at) this.mark(this.shown.find(({ key }) => key === this.at));
  }

  /** Where the keys are, before Enter chooses it */
  mark(one) {
    if (!one) return;
    this.at = one.key;
    this.place.setAttribute('aria-activedescendant', `row:${one.key}`);
    for (const row of this.place.children) row.classList.toggle('at', row.dataset.key === one.key);
    this.place.querySelector(`[data-key="${CSS.escape(one.key)}"]`)?.scrollIntoView({ block: 'nearest' });
  }
}

export const field = () => $('search');
