// What stands in the texts of the module: in names, descriptions, talks, the journal, tags and scripts. It comes below what the tree finds by name, and all of it can be said in other words at once
import { element, read } from './small.js';
import { field, filled } from './newarea.js';

const LEAST = 3, WAIT = 250; // letters, and milliseconds after the last one

export class Everywhere {
  /** go(key, line): opens the place. named(key): what the tree calls it. does: a step of a person */
  constructor(tree, { go, named, does }) {
    Object.assign(this, { tree, go, named, does, words: '' });
    this.asks = 0;
  }

  /** While somebody types: the names are there at once, and the texts a moment later */
  search(words) {
    clearTimeout(this.later);
    this.asks += 1;
    this.words = words.trim();
    this.tree.more = [];
    if (this.words.length >= LEAST) this.later = setTimeout(() => this.look(), WAIT);
  }

  async look() {
    const mine = this.asks;
    const { rows, many } = await read('choices', `texts with ${this.words}`).catch(() => ({ rows: [], many: 0 }));
    if (mine !== this.asks) return; // they typed on
    const named = new Set(this.tree.rows().map(([one]) => one.key));
    const fresh = rows.filter(([key, what]) => !(named.has(key) && /^(name|tag)$/.test(what))); // that row stands above already
    if (many) {
      this.tree.more = [{ key: 'texts', title: 'In texts and scripts', icon: '', head: true, below: fresh, many, add: 'Say it in other words, everywhere in the module', word: 'Replace', press: () => this.replace(many) },
        ...fresh.map(([key, what, said], n) => ({ key: `found:${n}`, title: said, icon: key.split(':')[0] === 'thing' ? key.split('/')[1] : { line: 'talk', part: 'window', blueprint: 'palette' }[key.split(':')[0]] ?? key.split(':')[0], where: `${this.named(key)}, ${what}`, found: true,
          go: () => this.go(key, Number(/^line (\d+)$/.exec(what)?.[1] ?? 0)) }))];
    }
    this.tree.draw();
  }

  async replace(many) {
    const said = await filled('Replace everywhere', 'Replace', field('These words', 'old', { required: true, maxLength: 200, value: this.words }), field('are these from now on', 'now', { required: true, maxLength: 200 }),
      element('p', `"${this.words}" stands in ${many === 1 ? 'one place' : `${many} places`}. Whole words change, written with the same capitals: in names, texts, talks, the journal and scripts, which are compiled anew. A tag changes only if it is exactly that. Undo brings all of it back.`));
    if (said && await this.does('set_properties', { what: 'everywhere', values: { [said.old]: said.now } }, `"${said.old}" is "${said.now}" everywhere`)) this.search(this.words);
  }
}
