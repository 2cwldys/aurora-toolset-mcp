// A window of the module's own in the middle, as the game draws it: a click chooses a part of it, new ones are put in from the bar, and "Try it" lets one press its buttons. At its left all parts in their order, for a
// space or a row can't be clicked. A part is called by its way from the top, such as 2.1, which is what the engine calls it, too (aurora_mcp/windowbook.py). Its settings stand at the right
import { letters, windowOf } from '../view/ownwindow.js';
import { field, filled } from './newarea.js';
import { once } from './once.js';
import { $, element, notice, read } from './small.js';

const above = (way) => way.split('.').slice(0, -1).join('.');
const HOLDS = new Set(['row', 'column', 'frame']);
const NEW = [ // what a new part begins as
  ['Text', 'text: One line'], ['Long text', 'long text: Several lines, which can be scrolled.'], ['Button', 'button: Close | closes'], ['Picture', 'picture: iit_book_001 | height 70'], ['Input', 'input: Type here'], ['Tick', 'tick: Yes'],
  ['Choice', 'choice: One, Two, Three'], ['Options', 'options: One, Two, Three'], ['Row', 'row'], ['Space', 'space']];
const MORE = [['Column', 'column'], ['Frame', 'frame | height 120'], ['Tabs', 'tabs: One, Two, Three'], ['Button that stays down', 'switch: On'], ['Button with a picture', 'picture button: ir_attack | width 40'], ['Slider', 'slider'],
  ['Bar', 'bar'], ['Colors', 'color']];
export const BEGINS = [['notice', 'A notice: a text and a button'], ['question', 'A question with two answers'], ['letter', 'A letter in a frame'], ['password', 'A field to type something in'], ['choice', 'One of several'], ['picture', 'A picture with words below it'],
  ['empty', 'Nothing yet']];

/** -> what set_properties is told, or null. taken(name): whether there is one already */
export async function newWindow(taken) {
  const kinds = field('It begins as', 'kind', {}, 'select');
  kinds.querySelector('select').append(...BEGINS.map(([value, words]) => element('option', words, { value })));
  const said = await filled('A new window in the game', 'Begin it', field('Its name: up to 16 letters, digits and _', 'name', { required: true, maxLength: 16, pattern: '[A-Za-z0-9_]+', placeholder: 'board' }),
    field('What stands in its bar', 'title', { maxLength: 80, placeholder: 'Notice board' }), kinds);
  if (!said) return null;
  const name = said.name.toLowerCase();
  if (taken(name)) { notice(`There is a window ${name} already. Take another name.`, { bad: true }); return null; }
  return [name, { New: said.kind, ...(said.title && { Title: said.title }) }];
}

export class OwnWin {
  /** go(key): something was chosen here. does(tool, given, hand, next): one step in the module. has(key): whether that is in the module */
  constructor(place, { go, does, has }) {
    Object.assign(this, { place, go, does, has, file: '', way: '', data: null, tries: false, before: [] });
    place.addEventListener('click', (event) => {
      if (this.tries || !this.place.querySelector('.ownwin')) return;
      const part = event.target.closest('.ownwin [data-way]');
      if (part) this.go(this.key(part.dataset.way)); else if (event.target.closest('.ownwin')) this.go(this.key(''));
    });
  }

  get name() { return this.file.replace(/\.jui$/, ''); }
  key(way = this.way) { return way ? `part:${this.file}/${way}` : `window:${this.file}`; }

  /** All parts in the order in which they stand: [{way, kind, words, name}] */
  parts(part = this.data.root) { return (part.below ?? []).flatMap((one) => [one, ...this.parts(one)]); }
  at(way) { return this.parts().find((one) => one.way === way); }
  /** How many stand in the same one as this */
  beside(way) { return (above(way) ? this.at(above(way)) : this.data.root).below.length; }

  /** Shows it with one part chosen -> the key of that, or of what is still there of the way to it */
  async show(file, way, anew = false) {
    if (this.file !== file) { this.tries = false; this.before = []; }
    if (this.file !== file || anew || !this.data || !this.place.querySelector('.ownwin')) {
      this.data = await read('choices', `window ${file.replace(/\.jui$/, '')}`);
      await letters(this.data.letters).catch(() => {}); // then they are those of the browser
    }
    this.file = file;
    while (way && !this.at(way)) way = above(way);
    this.way = way;
    this.draw();
    return this.key();
  }

  draw() {
    const box = element('div', undefined, { className: 'ownwin' }), list = element('ol'), ground = element('div', undefined, { className: 'screen' });
    const drawn = windowOf(this.data, { tries: this.tries ? { said: (words) => notice(words, { long: 8000 }), opens: (name) => this.other(name), ends: () => this.ends() } : null });
    list.setAttribute('role', 'listbox');
    list.setAttribute('aria-label', `The parts of ${this.name}`);
    for (const { way, kind, words, name, does } of this.parts()) {
      const row = element('li', undefined, { tabIndex: -1 }), said = words || (kind === 'space' ? '' : name);
      row.dataset.way = way;
      row.setAttribute('role', 'option');
      row.setAttribute('aria-selected', way === this.way);
      row.style.setProperty('--deep-in', way.split('.').length - 1);
      row.append(element('b', kind), ...(said ? [element('span', said)] : []), ...Object.entries(does).map(([what, one]) => element('em', what === 'closes' ? 'closes' : `${what} ${one}`)));
      list.append(row);
    }
    if (!list.children.length) list.append(element('p', 'Nothing is in it yet. The buttons above put something in.', { className: 'none' }));
    if (this.way && !this.tries) drawn.querySelector(`[data-way="${this.way}"]`)?.classList.add('chosen');
    ground.append(drawn);
    box.classList.toggle('asplayer', this.tries);
    box.append(...(this.tries ? [] : [list]), ground);
    this.place.replaceChildren(this.bar(), box);
    const small = Math.min(1, (ground.clientWidth - 24) / this.data.w, (ground.clientHeight - 24) / this.data.h); // a large one is seen as a whole
    if (small > 0.1 && small < 1) drawn.style.zoom = small;
    list.querySelector('[aria-selected=true]')?.scrollIntoView({ block: 'nearest' });
  }

  bar() {
    const bar = element('div', undefined, { className: 'acts' }), add = (words, title, run, off = false) => { const button = element('button', words, { type: 'button', title, disabled: off }); button.addEventListener('click', run); bar.append(button); return button; };
    bar.setAttribute('role', 'toolbar');
    bar.setAttribute('aria-label', 'With this window');
    if (this.tries) add('Change it again', 'Back to its parts (Esc)', () => { this.tries = false; this.back(); });
    else {
      const inside = this.way && HOLDS.has(this.at(this.way).kind), where = !this.way ? 'It comes last' : inside ? `Into the chosen ${this.at(this.way).kind}` : 'Behind the chosen one';
      for (const [words, line] of NEW) add(words, where, () => this.add(line, words));
      const more = element('select', undefined, { title: where });
      more.setAttribute('aria-label', 'More parts');
      more.append(element('option', 'More'), ...MORE.map(([words], n) => element('option', words, { value: n })));
      more.addEventListener('change', () => this.add(MORE[more.value][1], MORE[more.value][0]));
      bar.append(more);
      if (this.way) {
        const n = Number(this.way.split('.').at(-1)), all = this.beside(this.way), row = this.at(above(this.way))?.kind === 'row';
        if (all > 1) { add(row ? 'Left' : 'Up', 'Ctrl+Up', () => this.move('up'), n === 1); add(row ? 'Right' : 'Down', 'Ctrl+Down', () => this.move('down'), n === all); }
        add('Take away', this.at(this.way).below?.length ? 'With all that is in it (Delete)' : 'Delete', () => this.away());
      }
    }
    add('Try it', 'Press its buttons and fill it in, as a player does', () => { this.tries = true; this.draw(); }, this.tries).className = 'far';
    return bar;
  }

  // ---- what one does ------------------------------------------------------------------------------
  step(way, values, hand, next) {
    return this.does('set_properties', { what: `window > ${this.name}${way ? ` > ${way}` : ''}`, values }, `${this.name}, ${hand}`, next);
  }

  fresh = (said) => { const way = said.match(/ (?:is|are|stands) (?:there )?at (\d[\d.]*)/)?.[1]?.replace(/\.$/, ''); return way ? this.key(way) : null; };

  add(line, words) { return this.step(this.way, { [this.way ? 'Add' : 'Add Into']: line }, `new: ${words.toLowerCase()}`, this.fresh); }
  move(where) { return this.step(this.way, { Move: where }, `${this.at(this.way).kind} ${this.way} ${where}`, this.fresh); }

  away = once(() => {
    const all = this.beside(this.way), n = Number(this.way.split('.').at(-1));
    const next = n < all ? this.way : n > 1 ? [...above(this.way).split('.').filter(Boolean), n - 1].join('.') : above(this.way);
    return this.step(this.way, { Remove: true }, `${this.at(this.way).kind} ${this.way} taken away`, () => this.key(next));
  });

  // ---- trying it ----------------------------------------------------------------------------------
  async other(name) {
    if (!this.has(`window:${name}.jui`)) { notice(`There is no window ${name} in the module yet.`, { bad: true }); return; }
    this.before.push(this.data);
    this.data = await read('choices', `window ${name}`);
    this.draw();
  }

  /** It was closed: the first one is there again, to be tried once more */
  ends() { this.back(); }

  back() {
    this.data = this.before[0] ?? this.data;
    this.before = [];
    this.draw();
  }

  /** -> whether the key was for a part */
  typed(event) {
    if (this.place.hidden || !this.data || event.target.matches?.('input, textarea, select') || event.altKey) return false;
    if (this.tries) { if (event.key !== 'Escape') return false; this.tries = false; this.back(); return true; }
    const ways = this.parts().map(({ way }) => way), here = ways.indexOf(this.way), bar = $('ask').open;
    if (bar) return false;
    if (event.ctrlKey && this.way && ['ArrowUp', 'ArrowDown'].includes(event.key)) { this.move(event.key === 'ArrowUp' ? 'up' : 'down'); return true; }
    if (event.ctrlKey) return false;
    if (event.key === 'Delete' && this.way) { this.away(); return true; }
    if (event.key === 'ArrowDown' && here < ways.length - 1) { this.go(this.key(ways[here + 1])); return true; }
    if (event.key === 'ArrowUp' && here > -1) { this.go(this.key(here ? ways[here - 1] : '')); return true; }
    if (event.key === 'Escape' && this.way) { this.go(this.key('')); return true; }
    return false;
  }
}
