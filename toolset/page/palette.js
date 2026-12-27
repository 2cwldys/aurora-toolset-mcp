// What there is to put into an area: the palettes of the game and those of the module, as a tree with a search. Whoever chooses something there has it in their hand, see hands.js
import { $, KINDS, during, lookOf, looks, read } from './small.js';
import { Pictures } from './pictures.js';
import { Tree } from './tree.js';

const PUTS = ['creature', 'placeable', 'door', 'item', 'waypoint', 'merchant', 'sound']; // what one click can put somewhere

/** [[its file, its name, its folders]] of one kind as folders in folders */
function nodes(kind, rows) {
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
  for (const [code, title, where] of rows) {
    const path = where ? where.split(' > ') : [];
    folder(path).below.push({ key: `put:${kind}/${code}`, title, code, icon: kind, where: path.at(-1) ?? KINDS[kind][1], kind });
    for (let n = path.length; n > 0; n -= 1) at.get(path.slice(0, n).join(' > ')).many += 1;
  }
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
    this.pictures = new Pictures($('palette'), (key) => { const { kind, code } = its(key) ?? {}; return kind ? lookOf(kind, code) : []; }, () => $('work').classList.contains('busy'));
    this.tree.drawn = () => {
      const those = new Map([...$('palette').querySelectorAll('.row')].filter((row) => looks(its(row.dataset.key)?.kind)).map((row) => [row, row.dataset.key]));
      for (const row of those.keys()) row.classList.add('pictured');
      this.pictures.over(those);
    };
  }

  /** own: the blueprints of the module, {kind: [[file, ...]]}. They change, so the lists are read anew when somebody comes back to them. The game's part of them is known to the engine */
  async show(own = {}) {
    this.pictures.forget(Object.entries(own).flatMap(([kind, files]) => files.map(([file]) => `put:${kind}/${file.replace(/\.\w+$/, '')}`)));
    const lists = await during('Reading the palettes', Promise.all(PUTS.map(async (kind) => nodes(kind, (await read('choices', `palette of ${kind}`)).rows))));
    this.tree.fill(lists);
  }

  /** Nothing is in the hand any more */
  free() {
    if (this.tree.key) this.tree.choose('');
  }
}
