// What there is to put into an area: the palettes of the game and those of the module, as a tree with a search. Whoever chooses something there has it in their hand, see hands.js
import { show } from './handover.js';
import { $, KINDS, during, element, lookOf, looks, read, seenAs, sign } from './small.js';
import { hearing } from './hear.js';
import { Pictures } from './pictures.js';
import { Tree } from './tree.js';

const FEW = 60;
const PUTS = ['creature', 'placeable', 'door', 'item', 'waypoint', 'merchant', 'sound', 'trigger', 'encounter']; // what one click can put somewhere, and what is drawn there

/** The buttons above the area: what each opens, and what it says to somebody who has never been here. "" lets go of what is in the hand */
const KIT = [['', 'Choose', 'Choose, move and turn what stands there (Esc)'], ['ground', 'Ground', 'Water, trees, hills, roads, walls: paint them with the mouse'], ['building', 'Buildings', 'Houses, bridges, mills and other pieces of several tiles'],
  ['creature', 'Creatures', 'People, animals and monsters'], ['placeable', 'Placeables', 'Furniture, chests, trees, lights and all other things'], ['door', 'Doors', 'They go into the nearest doorway'], ['item', 'Items', 'Weapons, armor, potions and more, to lie on the ground'],
  ['merchant', 'Shops', 'Merchants: what a shop sells'], ['waypoint', 'Waypoints', 'Spots that scripts, walks and doors use'], ['sound', 'Sounds', 'What one hears there'], ['trigger', 'Triggers', 'A piece of ground where something happens: draw its corners'],
  ['encounter', 'Encounters', 'Monsters that appear when somebody comes: draw its corners'], ['start', 'Start', 'Where players begin when they enter this module']];

/** pick(kind): one of these buttons was clicked. more: [[sign, words, title, what it does]] for the right end: what is written, or belongs to all of the module. All of them share the whole width */
export function kit(place, pick, more = []) {
  place.replaceChildren(...KIT.flatMap(([kind, words, title], n) => {
    const one = element('button', undefined, { type: 'button', title });
    one.dataset.kit = kind;
    one.append(sign(kind || 'arrow'), element('span', words));
    one.addEventListener('click', () => pick(kind));
    return n ? [one] : [one, element('i')];
  }), element('i'), ...more.map(([name, words, title, run]) => {
    const one = element('button', undefined, { type: 'button', title });
    one.append(sign(name), element('span', words));
    one.addEventListener('click', run);
    return one;
  }));
}

/** [[its file, its name, its folders, what else is known of it]] of one kind as folders in folders. own: [[a folder that only this module has, how many of its blueprints lie in it]], also those that are empty.
    asks(kind, folder, many): somebody wants a new folder, or to change one of their own */
function nodes(kind, rows, own = [], asks = null) {
  const root = { key: `put:${kind}`, title: KINDS[kind][1], icon: kind, below: [], many: rows.length, kinds: true };
  const at = new Map([['', root]]);
  const folder = (path) => {
    const key = path.join(' > ');
    if (!at.has(key)) {
      const made = { key: `put:${kind}:${key}`, title: path.at(-1), below: [], many: 0, kinds: true };
      folder(path.slice(0, -1)).below.push(made);
      at.set(key, made);
    }
    return at.get(key);
  };
  for (const [code, title, where, more] of rows) {
    const path = where ? where.split(' > ') : [];
    folder(path).below.push({ key: `put:${kind}/${code}`, title, code, icon: kind, where: path.at(-1) ?? KINDS[kind][1], kind, ...more });
    for (let n = path.length; n > 0; n -= 1) at.get(path.slice(0, n).join(' > ')).many += 1;
  }
  for (const [path, many] of own) Object.assign(folder(path.split(' > ')), { add: 'Another name for this folder, or away with it', word: '\u2026', press: () => asks(kind, path, many) });
  if (asks && root.below.length) root.below.push({ key: `folder:${kind}`, title: 'New folder', kinds: true, go: () => asks(kind) });
  return root;
}

export class Palette {
  /** take({kind, code, title}): somebody has chosen what they want to put somewhere */
  constructor(take) {
    this.tree = new Tree($('palette'), (key) => {
      this.tree.choose(key);
      take(this.tree.way(key).at(-1));
    }, 'Nothing in the palettes is called so.');
    const its = (key) => this.tree.shown.find((one) => one.key === key);
    this.pictures = new Pictures($('palette'), (key) => { const { kind, code, look } = its(key) ?? {}; return kind ? lookOf(kind, look ?? code) : []; }, () => $('work').classList.contains('busy'));
    this.tree.drawn = () => {
      const those = new Map([...$('palette').querySelectorAll('.row')].filter((row) => { const { kind, look } = its(row.dataset.key) ?? {}; return looks(kind) && look !== ''; }).map((row) => [row, row.dataset.key]));
      for (const row of those.keys()) row.classList.add('pictured');
      for (const row of $('palette').querySelectorAll('.row')) {
        const { kind, code, title } = its(row.dataset.key) ?? {};
        if (kind === 'set' && code && !row.querySelector('.add')) {
          const away = element('button', '\u00d7', { type: 'button', className: 'add', title: `Take the set ${title} away. What was placed from it stays`, tabIndex: -1 });
          away.addEventListener('click', (event) => { event.stopPropagation(); this.dropped?.(code, title); });
          row.append(away);
        }
        if (seenAs(kind, code) && !row.querySelector('.see')) {
          const large = element('button', undefined, { type: 'button', className: 'see', title: `See ${title} large, from all sides (V)`, tabIndex: -1 });
          large.setAttribute('aria-label', large.title);
          large.append(sign('eye'));
          large.setAttribute('aria-pressed', seenAs(kind, code) === this.beheld);
          large.addEventListener('click', (event) => { event.stopPropagation(); this.large?.(seenAs(kind, code)); });
          row.append(large);
        }
        if (kind === 'sound' && code && !row.querySelector('.hear')) row.append(hearing(`blueprint:${code}.uts`, title));
      }
      this.pictures.over(those);
    };
    $('palette').addEventListener('keydown', (event) => { // of the row where the keys are
      const { kind, code } = its(this.tree.at || this.tree.key) ?? {}, key = seenAs(kind, code);
      if (event.key !== 'v' || event.ctrlKey || event.metaKey || !key) return;
      event.preventDefault();
      event.stopPropagation();
      this.large?.(key);
    });
  }

  /** This one is seen large in the middle now, or none of them: its button says so */
  mark(key) {
    this.beheld = key;
    for (const button of $('palette').querySelectorAll('.see')) {
      const { kind, code } = this.tree.shown.find((one) => one.key === button.parentElement.dataset.key) ?? {};
      button.setAttribute('aria-pressed', seenAs(kind, code) === key);
    }
  }

  /** The module has other haks: nothing that was read or drawn before counts any more */
  anew() {
    this.pictures.forget();
    Object.assign(this, { land: null, tileset: null });
  }

  /** Only what one of the buttons above the area means, or all palettes */
  of(kind = '') {
    this.kind = kind;
    for (const one of $('kit').querySelectorAll('[data-kit]')) one.setAttribute('aria-pressed', Boolean(kind) && one.dataset.kit === kind);
    if (this.lists) this.fill();
  }

  fill() {
    const all = [...this.land ?? [], ...this.lists], one = this.kind && [...this.parts ?? [], ...this.lists].find(({ key }) => key === `put:${this.kind}`);
    const below = this.kind ? one?.below ?? [] : all;
    if (one && one.many <= FEW) for (const each of below) this.tree.open.add(each.key); // nobody has to unfold three folders for ten things
    this.tree.none = !this.kind || below.length ? 'Nothing in the palettes is called so.' : { ground: this.lacking || 'This area has no ground that one can paint.', building: this.lacking || 'The tileset of this area has no buildings.' }[this.kind] ?? 'Neither the game nor this module nor its haks have any.';
    this.tree.fill(below);
  }

  /** own: the blueprints of the module, {kind: [[file, ...]]}. They change, so the lists are read anew when somebody comes back to them. The game's part of them is known to the engine */
  async show(own = {}) {
    this.pictures.forget(Object.entries(own).flatMap(([kind, files]) => files.map(([file]) => `put:${kind}/${file.replace(/\.\w+$/, '')}`)));
    const [sets, ...lists] = await during('Reading the palettes', Promise.all([read('choices', 'sets').then(({ rows }) => nodes('set', rows.map(([code, title, holds]) => [code, title, '', { tag: holds, size: holds }]))),
      ...PUTS.map(async (kind) => { const { rows, own } = await read('choices', `palette of ${kind}`); return nodes(kind, rows, own, (...one) => this.folder(...one)); })]));
    this.lists = sets.many ? [sets, ...lists] : lists;
    this.land = null;
    await this.ground(this.area);
  }

  /** A folder of the module's own: a new one, or another name for this one, or away with it. does(tool, given, words): a step in the module, see desk.js */
  folder(kind, path = '', many = 0) {
    const name = element('input', undefined, { type: 'text', value: path.split(' > ').at(-1), spellcheck: false, autocomplete: 'off' }), label = element('label', 'Its name'), blueprints = KINDS[kind][1].toLowerCase();
    label.append(name);
    const step = (values, words, its = path) => this.does?.('edit_blueprint', { name: `folder: ${its}`, kind, values }, words);
    const set = () => {
      const said = name.value.trim();
      if (!said || said === path.split(' > ').at(-1)) return;
      if (path) step({ Name: said }, `Folder ${path}: ${said}`); else step({ New: true }, `New folder ${said}`, said);
    };
    name.addEventListener('keydown', (event) => { if (event.key === 'Enter') { event.preventDefault(); $('ask').close(); set(); } });
    const tip = path ? (many ? `${many} of your ${blueprints} lie${many === 1 ? 's' : ''} in it. It can go once ${many === 1 ? 'that has' : 'they have'} another Category.` : 'Nothing lies in it.')
      : `It is for ${blueprints} of this module: choose it as the Category in the settings of one. \u201cShops > Chairs\u201d makes a folder in a folder.`;
    show(path || `New folder for ${blueprints}`, [label, element('p', tip)], [['Cancel', null], ...(path && !many ? [['Take it away', () => step({ Remove: true }, `Folder ${path} taken away`)]] : []), [path ? 'Rename' : 'Make it', set, true]]);
    name.select();
  }

  /** What the ground of an area can become stands first: each tileset has its own terrains, roads and buildings */
  async ground(area = '') {
    const same = this.land && this.area === area;
    this.area = area;
    if (same || !this.lists) return;
    // An area whose tileset isn't there still has people and things to be placed: only its ground is lacking, and its list says why
    const { rows, tileset, lacking } = area ? await during('Reading the palettes', read('choices', `ground of ${area}`)).catch((problem) => ({ rows: [], lacking: `${problem.message.replace(/\.$/, '')}. With "Haks", above, this module gets the one that has it.` })) : { rows: [] };
    if (this.area !== area) return; // they went on to another one meanwhile
    const those = rows.map(([what, name, title, where, columns, deep]) => [`${what}/${name}`, title, where, {
      do: what, what: name, columns, rows: deep, size: columns * deep > 1 && !/\dx\d/.test(title) ? `${columns} x ${deep}` : '', look: ['paint', 'path', 'building'].includes(what) ? `${tileset}/${what}/${name}` : '' }]);
    if (tileset !== this.tileset) this.pictures.forget(those.map(([code]) => `put:ground/${code}`)); // its water looks different
    Object.assign(this, { tileset, lacking });
    this.land = those.length ? [nodes('ground', those)] : [];
    this.parts = [['ground', false], ['building', true]].map(([key, built]) => ({ ...nodes('ground', those.filter(([, , , { do: what }]) => (what === 'building') === built)), key: `put:${key}` }));
    this.fill();
  }

  /** Nothing is in the hand any more */
  free() {
    if (this.tree.key) this.tree.choose('');
  }
}
