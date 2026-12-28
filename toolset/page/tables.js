// The tables of the game (.2da) and what lies in a hak. A table stands in the middle like a sheet: a cell is changed where it stands, and at the right stands what its row means. What is changed goes into a
// hak of one's own (aurora_mcp/tablebook.py says which), never into those of others. Only the rows that are in sight are drawn, for some tables have thousands
import { face, forget } from './faces.js';
import { $, element, during, notice, quieten, read } from './small.js';
import { show } from './handover.js';

const HIGH = 28; // of a row, as in look.css
const PARTS = { tiles: 'Tiles', groups: 'Groups', grounds: 'Grounds', rules: 'Rules', general: 'General' }; // the tables of a tileset, see aurora_mcp/setbook.py
const MOST = 200; // rows of a list that are shown at once. The search finds the others
const note = (words) => element('p', words, { className: 'note' });
const fits = (words, asked) => asked.every((part) => words.includes(part));
const parts = (words) => words.toLowerCase().split(/\s+/).filter(Boolean);

/** A window with a list and a search above it. rows: [[value, name, more words]], picked(value), or null if nothing happens with a click */
function listed(title, words, rows, placeholder, picked, answers) {
  const box = element('div', undefined, { className: 'haks pick long' });
  const find = element('input', undefined, { type: 'search', placeholder, autocomplete: 'off', spellcheck: false });
  find.setAttribute('aria-label', placeholder);
  const draw = () => {
    const asked = parts(find.value), those = rows.filter((row) => fits(`${row[1]} ${row[2]}`.toLowerCase(), asked));
    box.replaceChildren(...those.slice(0, MOST).map(([value, name, more]) => {
      const goes = picked(value), one = element('button', undefined, { type: 'button', disabled: !goes });
      one.dataset.value = value;
      one.append(element('b', name), element('span', more));
      if (goes) one.addEventListener('click', () => { $('ask').close(); goes(); });
      return one;
    }), ...(those.length > MOST ? [note(`And ${those.length - MOST} more. Type a part of the name.`)] : those.length ? [] : [note('Nothing is called so.')]));
  };
  find.addEventListener('input', draw);
  draw();
  show(title, [element('p', words, { className: 'word' }), find, box], answers);
  find.focus();
}

/** Asks for a few words at once. fields: [[key, words, value, longest]] -> {key: words}, or null if nothing shall happen */
function askFor(title, words, fields, go) {
  return new Promise((resolve) => {
    const boxes = {};
    let said = null;
    const labels = fields.map(([key, name, value, maxLength]) => {
      const label = element('label', name, { className: 'named' });
      label.append(boxes[key] = element('input', undefined, { value, maxLength, autocomplete: 'off', spellcheck: false }));
      boxes[key].addEventListener('keydown', (event) => { if (event.key === 'Enter') { event.preventDefault(); document.querySelector('#ask .answers .first').click(); } });
      return label;
    });
    show(title, [element('p', words), ...labels, element('p', 'Whoever plays the module needs that hak, too.', { className: 'word' })],
      [['Cancel', null], [go, () => { said = Object.fromEntries(Object.entries(boxes).map(([key, box]) => [key, box.value.trim()])); if (Object.values(said).some((one) => !one)) said = null; }, true]]);
    boxes[fields[0][0]].select();
    $('ask').addEventListener('close', () => setTimeout(() => resolve(said)), { once: true });
  });
}

export class Tables {
  /** go(key): shows that. does(tool, given, hand): one step, after which this is shown anew -> whether it was done. back(): the window with the haks */
  constructor(place, { go, does, back }) {
    Object.assign(this, { place, go, does, back, name: '', at: null, had: [] });
    addEventListener('resize', () => this.draw());
  }

  /** All tables that there are */
  async pick() {
    const { rows } = await during('Looking for tables', read('choices', 'tables'));
    listed('Tables of the game', 'Most of what the game knows stands in tables: looks, feats, spells, races, prices. Those that a hak of this module changes come first.',
      rows.map(([name, about, of]) => [name, name, [about, of && `from ${of}`].filter(Boolean).join(' \u00b7 ')]), 'Find a table, or what it is for', (name) => () => this.go(`table:${name}`), [['Back', this.back], ['Close', null]]);
  }

  /** All tilesets, each as tables of its own */
  async sets() {
    const { rows } = await during('Looking for tilesets', read('choices', 'tilesets'));
    listed('Tilesets', 'A tileset is what the ground, the walls and the houses of an area are made of. Here you see and change what its file says of each piece. What you change goes into a hak of your own.',
      rows.map(([code, name, where]) => [code, name, `${code} \u00b7 ${where}`]), 'Find a tileset', (code) => () => this.go(`table:${code} tiles`), [['Back', this.back], ['Close', null]]);
  }

  /** What lies in a hak. A table opens with a click, if it is the one that counts */
  async look(hak) {
    const { rows, many, ours, there, size } = await during(`Looking into ${hak}`, read('choices', `hak ${hak}`));
    const both = rows.filter(([, , said]) => said.startsWith("doesn't count")).length;
    listed(hak, `${many} ${many === 1 ? 'file' : 'files'}, ${size < 0.1 ? 'less than 0.1' : size} MB, made ${ours ? 'here' : 'by somebody else'}.${both ? ` ${both} of them ${both === 1 ? "doesn't" : "don't"} count, for a hak above has the same.` : ''}`,
      rows.map(([file, kind, said]) => [file, file, [kind, said].filter(Boolean).join(' \u00b7 ')]), 'Find a file', (file) => (file.endsWith('.2da') && there && !rows.find((row) => row[0] === file)[2].startsWith("doesn't count") ? () => this.go(`table:${file.slice(0, -4)}`) : null),
      [['Back', this.back], ['Close', null]]);
  }

  // ---- one of them ------------------------------------------------------------------------------------
  async show(name) {
    const same = this.name === name && this.place.querySelector('.grid');
    const its = await read('choices', `table ${name}`);
    if (!same) Object.assign(this, { at: null, had: [], only: false, words: '' });
    Object.assign(this, { name, its });
    this.wide = its.columns.map(([column], n) => Math.min(34, Math.max(column.length, ...its.rows.slice(0, 3000).map((row) => row[n]?.length ?? 1)) + 2));
    if (!same) { quieten(); this.make(); } // what was said of the table before is over
    this.sift();
    this.tell();
    return its;
  }

  make() {
    const bar = element('div', undefined, { className: 'acts' }), kinds = element('div', undefined, { className: 'tabs' });
    kinds.setAttribute('role', 'tablist');
    kinds.setAttribute('aria-label', `The tables of ${this.its.title}`);
    for (const part of this.its.parts ?? []) {
      const one = element('button', PARTS[part], { type: 'button' });
      one.setAttribute('role', 'tab');
      one.setAttribute('aria-selected', part === this.its.part);
      one.addEventListener('click', () => this.go(`table:${this.its.set} ${part}`));
      kinds.append(one);
    }
    const button = (words, title, run) => { const one = element('button', words, { type: 'button', title }); one.addEventListener('click', run); bar.append(one); return one; };
    this.find = element('input', undefined, { type: 'search', placeholder: 'Find in the rows', autocomplete: 'off', spellcheck: false });
    this.find.setAttribute('aria-label', 'Find in the rows');
    this.find.addEventListener('input', () => { this.words = this.find.value; this.sift(); });
    bar.append(this.find);
    this.mine = button(this.its.texts ? 'Made here' : 'Changed', this.its.texts ? 'Only the texts that were written in this toolset' : 'Only the rows that are other than in the game', () => { this.only = !this.only; this.sift(); });
    this.twin = this.its.texts ? button('New text', 'One more text, with a number of its own', () => this.freshText()) : button(this.its.set ? 'New row' : 'New row like this', 'A copy of the chosen row, in the first one that is free for you', () => this.fresh());
    if (this.its.set) button('New tileset', 'One of your own that begins as a copy of this one. This one stays as it is', () => this.twinSet());
    this.undo = button('Take it back', 'The last cell that you have changed here gets what stood in it', () => this.takeBack());
    this.count = element('span', '', { className: 'note' });
    this.count.setAttribute('role', 'status');
    bar.append(this.count);
    this.grid = element('div', undefined, { className: this.its.texts ? 'grid texts' : 'grid', tabIndex: 0 });
    this.grid.setAttribute('role', 'grid');
    this.grid.setAttribute('aria-label', `The table ${this.name}. The arrows go from cell to cell, Enter changes one`);
    this.head = element('div', undefined, { className: 'head' });
    this.head.append(element('b', ''), ...this.its.columns.map(([column, means]) => element('b', column, { title: means || column })));
    this.body = element('div', undefined, { className: 'sheeted' });
    this.grid.append(this.head, this.body);
    this.grid.addEventListener('scroll', () => this.draw(), { passive: true });
    this.grid.addEventListener('click', (event) => { const cell = event.target.closest('[data-at]'); if (cell) this.choose(...cell.dataset.at.split('/').map(Number)); });
    this.grid.addEventListener('dblclick', (event) => { if (event.target.closest('[data-at]')) this.write(); });
    this.grid.addEventListener('keydown', (event) => this.typed(event));
    this.place.replaceChildren(...(this.its.parts ? [kinds] : []), bar, this.grid);
  }

  /** Which rows are in the list now */
  sift() {
    const asked = parts(this.words ?? ''), { rows, changed } = this.its;
    this.rows = rows.map((_, n) => n).filter((n) => (!this.only || n in changed) && (asked.length ? fits(`${n} ${rows[n].filter(Boolean).join(' ')}`.toLowerCase(), asked) : true));
    this.mine.disabled = !Object.keys(changed).length && !this.only;
    this.mine.setAttribute('aria-pressed', Boolean(this.only));
    this.count.textContent = this.rows.length === rows.length ? `${rows.length} rows` : `${this.rows.length} of ${rows.length} rows`;
    this.body.style.height = `${this.rows.length * HIGH}px`;
    const across = this.its.texts ? '6ch minmax(0, 1fr)' : `6ch ${this.wide.map((wide) => `${wide}ch`).join(' ')}`;
    this.grid.style.setProperty('--across', across);
    this.draw();
  }

  draw() {
    if (!this.grid?.isConnected || !this.rows) return;
    const first = Math.max(0, Math.floor(this.grid.scrollTop / HIGH) - 8), last = Math.min(this.rows.length, first + Math.ceil(this.grid.clientHeight / HIGH) + 18);
    if (this.box?.isConnected) return; // somebody types into a cell
    this.body.replaceChildren(...this.rows.slice(first, last).map((n, k) => {
      const row = element('div', undefined, { className: 'cells' }), changed = this.its.changed[n];
      row.style.top = `${(first + k) * HIGH}px`;
      row.setAttribute('role', 'row');
      row.append(element('i', String(n)), ...this.its.columns.map(([column], c) => {
        const value = this.its.rows[n][c], cell = element('span', value?.replaceAll('\n', ' ') ?? '\u00b7', { className: value === null ? 'none' : changed && (!changed.length || changed.includes(c)) ? 'other' : '' });
        cell.dataset.at = `${n}/${c}`;
        cell.setAttribute('role', 'gridcell');
        cell.setAttribute('aria-label', `${column}, row ${n}: ${value ?? 'empty'}`);
        cell.setAttribute('aria-selected', this.at?.[0] === n && this.at[1] === c);
        return cell;
      }));
      if (this.at?.[0] === n) row.classList.add('at');
      return row;
    }));
    this.twin.disabled = !this.at && !this.its.texts || this.its.part === 'general';
    this.undo.disabled = !this.had.length;
  }

  choose(n, c) {
    if (this.box?.isConnected) this.box.blur();
    const row = this.at?.[0];
    this.at = [n, c];
    const place = this.rows.indexOf(n) * HIGH, { scrollTop, clientHeight, scrollLeft, clientWidth } = this.grid, top = this.head.offsetHeight;
    if (place < scrollTop) this.grid.scrollTop = place; else if (place + HIGH + top > scrollTop + clientHeight) this.grid.scrollTop = place + HIGH + top - clientHeight + 14;
    const cell = this.head.children[c + 1], number = this.head.children[0].offsetWidth;
    if (cell.offsetLeft - number < scrollLeft) this.grid.scrollLeft = cell.offsetLeft - number; else if (cell.offsetLeft + cell.offsetWidth > scrollLeft + clientWidth) this.grid.scrollLeft = cell.offsetLeft + cell.offsetWidth - clientWidth;
    this.draw();
    this.grid.focus({ preventScroll: true });
    if (row !== n) this.tell(); else this.mark();
  }

  typed(event) {
    if (event.target !== this.grid) return;
    const [n, c] = this.at ?? [this.rows[0], 0], k = this.rows.indexOf(n), wide = this.its.columns.length, page = Math.max(1, Math.floor(this.grid.clientHeight / HIGH) - 2);
    const to = { ArrowDown: [k + 1, c], ArrowUp: [k - 1, c], ArrowLeft: [k, c - 1], ArrowRight: [k, c + 1], PageDown: [k + page, c], PageUp: [k - page, c], Home: [k, 0], End: [k, wide - 1] }[event.key];
    if (to && this.rows.length) this.choose(this.rows[Math.min(Math.max(to[0], 0), this.rows.length - 1)], Math.min(Math.max(to[1], 0), wide - 1));
    else if (this.at && (event.key === 'Enter' || event.key === 'F2')) this.write();
    else if (this.at && event.key === 'Delete') this.set(n, c, null);
    else if (this.at && event.key.length === 1 && !event.ctrlKey && !event.metaKey && !event.altKey) this.write(event.key);
    else return;
    event.preventDefault();
    event.stopPropagation();
  }

  /** The chosen cell is typed in. begun: the letter with which somebody began */
  write(begun) {
    if (this.its.texts) { this.words_?.focus(); return; } // it may have several lines, and is written at the right
    const [n, c] = this.at, cell = this.body.querySelector(`[data-at="${n}/${c}"]`), was = this.its.rows[n][c] ?? '';
    if (!cell || this.box?.isConnected) return;
    const box = this.box = element('input', undefined, { type: 'text', value: begun ?? was, autocomplete: 'off', spellcheck: false, maxLength: 200 });
    box.setAttribute('aria-label', `${this.its.columns[c][0]} of row ${n}`);
    cell.replaceChildren(box);
    box.focus();
    if (begun === undefined) box.select();
    const end = (take) => {
      if (this.box !== box) return;
      this.box = null;
      const value = box.value.trim();
      this.draw();
      if (take && value !== was) this.set(n, c, value || null);
    };
    box.addEventListener('blur', () => end(true));
    box.addEventListener('keydown', (event) => {
      event.stopPropagation();
      if (!['Enter', 'Escape', 'Tab'].includes(event.key)) return;
      event.preventDefault();
      end(event.key !== 'Escape');
      if (event.key === 'Tab') this.choose(n, Math.min(Math.max(c + (event.shiftKey ? -1 : 1), 0), this.its.columns.length - 1)); else this.grid.focus({ preventScroll: true });
    });
  }

  // ---- what is changed ------------------------------------------------------------------------------------
  set(n, c, value) {
    const was = this.its.rows[n][c], column = this.its.columns[c][0];
    return this.change({ row: n, set: { [column]: value } }, `${this.name}, row ${n}, ${column}: ${value ?? 'empty'}`, () => this.had.push([n, column, was]));
  }

  async takeBack() {
    const [n, column, was] = this.had.at(-1);
    await this.change({ row: n, set: { [column]: was } }, `${this.name}, row ${n}, ${column} as before`, () => this.had.pop());
  }

  async fresh() {
    const [n] = this.at, before = this.its.rows.map((row) => row.filter(Boolean).length);
    const done = await this.change({ row: 'new', copy_of: n }, `${this.name}, a new row like ${n}`);
    const made = done ? this.its.rows.findIndex((row, k) => row.some(Boolean) && !(before[k] > 1) && row.join('\n') === this.its.rows[n].join('\n') && k !== n) : -1;
    if (made < 0) return;
    this.words = this.find.value = '';
    this.only = false;
    this.sift();
    this.choose(made, 0);
    notice(`Row ${made} is new. Give it a name of its own, and change what shall be other in it.`, { long: 7000 });
  }

  /** A tileset of one's own that begins as this one, and is shown then */
  async twinSet() {
    const { set, title, into, there, haks, code: free, part } = this.its;
    const its = await askFor('A tileset of your own', `It begins as a copy of ${title}, which stays as it is. Areas can be made of it as soon as it is there.`,
      [['title', 'Its name', `My ${title}`, 40], ['code', 'Its short name, 3 to 8 letters and digits', free, 8], ...(there ? [] : [['hak', 'The hak of your own it goes into', into, 16]])], 'Make it');
    if (!its) return;
    const hak = its.hak ?? into, code = its.code.toLowerCase();
    if (!await this.does('change_tileset', { base: set, hak, code, title: its.title }, `The tileset ${its.title}`)) return;
    if (!there) await this.does('set_properties', { what: 'module', values: { Haks: [hak, ...haks].join(', ') } }, `Haks: ${hak} on top`);
    await this.go(`table:${code} ${part}`);
    notice(`${its.title} is made, in ${hak}.hak. It stands under New area with the other tilesets.`, { long: 9000 });
  }

  async freshText() {
    if (!await this.change({ row: 'new', set: { Text: 'New text' } }, 'A new text')) return;
    this.words = this.find.value = '';
    this.only = false;
    this.sift();
    this.choose(this.its.rows.length - 1, 0);
    await this.tell();
    this.words_?.select();
  }

  /** The first change asks for the name of the hak, for none of one's own is there yet */
  async change(change, hand, then) {
    const { there, haks } = this.its;
    let hak = this.its.into;
    if (!there && !this.its.texts && !(hak = await this.named(hak))) { this.draw(); return false; }
    if (this.its.set) forget(this.its.set);
    if (!await this.does('change_2da', { table: this.name, changes: [change], hak }, hand)) return false;
    if (!there && this.its.texts) notice(`The texts are in ${hak}.tlk, in the tlk folder of your game. Players need it besides the haks.`, { long: 9000 });
    else if (!there) await this.does('set_properties', { what: 'module', values: { Haks: [hak, ...haks].join(', ') } }, `Haks: ${hak} on top`);
    then?.();
    this.draw();
    return true;
  }

  async named(name) {
    return (await askFor('A hak of your own', 'The tables of the game and the haks of others stay as they are. What you change goes into a hak of your own, which this module gets above the others.', [['hak', 'Its name', name, 16]], 'Go on'))?.hak ?? '';
  }

  // ---- at the right ------------------------------------------------------------------------------------------
  /** What the chosen row means, or what the table is for */
  async tell() {
    const right = $('right'), { its, name, at } = this;
    const head = element('header');
    const of = its.of ? `from ${its.of}` : "the game's own";
    const what = its.set ? `${its.title} \u00b7 ${PARTS[its.part]}` : name;
    head.append(element('h2', at ? `Row ${at[0]}` : what), element('p', at ? what : `${its.set ? `Tileset ${its.set}` : 'Table'} \u00b7 ${of}`));
    if (!at) {
      right.replaceChildren(head, ...(its.about ? [element('p', `${its.about}.`, { className: 'word' })] : []), ...(its.also.length ? [element('p', `${its.also.join(', ')} ${its.also.length > 1 ? 'have' : 'has'} it, too, but only the uppermost counts.`, { className: 'word' })] : []),
        ...its.notes.map(note), this.meant(its.columns.filter(([, means]) => means).map(([column, means]) => [column, means])));
      return;
    }
    if (its.texts) { await this.tellText(head); return; }
    const { lines } = await read('choices', `row ${at[0]} of ${name}`).catch((err) => ({ lines: ['', err.message] }));
    if (this.name !== name || this.at?.[0] !== at[0] || !this.grid.isConnected) return;
    const cells = [], more = [];
    for (const line of lines.slice(1)) { const [, column, said] = /^- (\S+) = ([\s\S]*)$/.exec(line) ?? []; if (column) cells.push([column, said]); else if (!line.startsWith('Empty: ')) more.push(line); }
    const piece = { tiles: 'tile', groups: 'group' }[its.part], seen = element('div', undefined, { className: 'tile' }); // what comes late for another row finds its place gone
    right.replaceChildren(...(piece ? [seen] : []), head, ...more.map((line) => element('p', line.replace(/^BROKEN: /, ''), { className: line.startsWith('BROKEN') ? 'word broken' : 'word' })), this.meant(cells));
    this.mark();
    if (piece) await face('ground', `${its.set}/${piece}/${at[0]}`, seen).catch(() => {}); // the tile, or all of the building. Without its models there is none to be seen
  }

  /** A text of the module: all of it to be written, the number by which tables name it, and what shows it */
  async tellText(head) {
    const [n] = this.at, said = await read('choices', `row ${n} of ${this.name}`);
    if (this.at?.[0] !== n || !this.its.texts || !this.grid.isConnected) return;
    head.querySelector('h2').textContent = `Text ${n}`;
    const box = this.words_ = element('textarea', undefined, { value: said.text, rows: 7, maxLength: 4000, disabled: n === this.its.mark });
    box.setAttribute('aria-label', `Text ${n}`);
    box.addEventListener('change', () => { if (box.value !== said.text) this.set(n, 0, box.value || null).then((done) => { if (!done) box.value = said.text; }); });
    const list = element('div', undefined, { className: 'used' });
    for (const [key, title, how, file] of said.used) {
      const row = element('button', undefined, { type: 'button', title: file });
      row.append(element('b', title), element('span', how));
      row.addEventListener('click', () => this.go(key));
      list.append(row);
    }
    const all = element('div', undefined, { className: 'text' });
    all.append(box, element('p', `Its number is ${said.number}. That is what stands in a table, such as in the column Name.`, { className: 'word' }),
      element('h3', said.many ? 'Shown by' : 'Nothing shows it yet'), list, ...(said.many > said.used.length ? [note(`and ${said.many - said.used.length} more`)] : []));
    $('right').replaceChildren(head, all);
  }

  meant(rows) {
    const list = element('dl', undefined, { className: 'means' });
    for (const [name, words] of rows) { const one = element('dt', name); one.dataset.column = name; list.append(one, element('dd', words)); }
    return list;
  }

  /** The chosen cell is marked in the words, too, and what its column means stands there if it is empty */
  mark() {
    const [column, means] = this.its.columns[this.at[1]];
    for (const one of document.querySelectorAll('#right .means dt')) one.classList.toggle('at', one.dataset.column === column);
    document.querySelector('#right .means .at')?.scrollIntoView({ block: 'nearest' });
    $('said').textContent = means ? `${column}: ${means}` : this.its.about;
  }
}
