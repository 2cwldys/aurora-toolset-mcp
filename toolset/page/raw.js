// The tab "Raw" of whatever is chosen: every value as it stands in its file, by the name it has there. For what no other tab has a place for. aurora_mcp/rawfields.py reads and writes them, and an agent does
// the same with set_properties("file > hall.git > Creature List/0", {"HitPoints": 12})
import { once } from './once.js';
import { element, read } from './small.js';

const MORE = 400; // entries of a list that come at once
const SAID = { list: 'a list', struct: 'fields', void: 'mere bytes' };
const opened = new Map(); // what is open in which thing, so that it is still open after a change
const long = new Map(); // and how many entries of a list somebody wants to see

export class Raw {
  /** key: what is chosen. write(what, {title: the name of the value} or {hand: what they did}, values): sets it */
  constructor(key, write) {
    Object.assign(this, { key, write, box: element('div', undefined, { className: 'raws' }), open: opened.get(key) ?? new Set(), most: long.get(key) ?? {} });
    opened.set(key, this.open);
    long.set(key, this.most);
  }

  async show() {
    const { kinds, places } = await read('choices', `raw ${JSON.stringify({ key: this.key, open: [...this.open], most: this.most })}`);
    this.kinds = kinds;
    this.box.replaceChildren(element('p', 'Every value as it stands in the file. What is wrong here can make a module that the game doesn\u2019t open. Undo takes it back.', { className: 'note' }));
    for (const { file, path, levels } of places) {
      if (places.length > 1) this.box.append(element('h3', file));
      this.box.append(this.level(file, path, path, levels));
    }
  }

  /** All that stands in one place, and in what is open there */
  level(file, base, path, levels) {
    const { rows, more } = levels[path], box = element('div', undefined, { className: 'raw' });
    const list = rows.length ? rows[0][1] === 'struct' && /^\d+$/.test(rows[0][0]) : false;
    for (const row of rows) {
      const below = path ? `${path}/${row[0]}` : row[0];
      box.append(['list', 'struct'].includes(row[1]) ? this.fold(file, base, below, row, levels, list) : this.value(file, base, below, row));
    }
    if (more) {
      const button = element('button', `${Math.min(more, MORE)} more of ${more}`, { type: 'button' });
      button.addEventListener('click', () => { this.most[`${file}/${path}`] = rows.length + MORE; return this.again(`${file}/${path}/${rows.at(-1)[0]}`); });
      box.append(button);
    }
    if (!list) box.append(this.another(file, base, path));
    return box;
  }

  /** Shows it anew, and nothing moves away under the mouse */
  async again(at) {
    const place = this.box.closest('.fields'), top = place?.scrollTop;
    await this.show();
    if (place) place.scrollTop = top;
    this.box.querySelector(`[data-raw="${CSS.escape(at)}"]`)?.focus();
  }

  /** What has more in it: it opens with a click */
  fold(file, base, path, [name, kind, many, title], levels, entry) {
    const key = `${file}/${path}`, is = path in levels, row = element('div', undefined, { className: 'deep' });
    const head = element('button', undefined, { type: 'button' });
    head.setAttribute('aria-expanded', is);
    head.dataset.raw = key;
    head.append(element('b', title ? `${name}: ${title}` : name), element('span', kind === 'list' ? `${many} in it` : SAID[kind]));
    head.addEventListener('click', () => { this.open[is ? 'delete' : 'add'](key); return this.again(key); });
    const top = element('p');
    top.append(head, ...(entry ? [this.does('Another', `Another one like ${name}`, file, base, { Copy: path })] : []), this.away(file, base, path, name));
    row.append(top, ...(is ? [this.level(file, base, path, levels)] : []));
    return row;
  }

  does(words, title, file, base, values) {
    const button = element('button', words, { type: 'button', title });
    button.addEventListener('click', () => this.set(file, base, { hand: title }, values));
    return button;
  }

  gone = once((...about) => this.set(...about));

  away(file, base, path, name) {
    const title = `Take ${name} away`, button = element('button', '\u00d7', { type: 'button', title });
    button.addEventListener('click', () => this.gone(file, base, { hand: title }, { Remove: path }));
    button.className = 'away';
    button.setAttribute('aria-label', button.title);
    return button;
  }

  value(file, base, path, [name, kind, now]) {
    const row = element('p'), label = element('label'), many = String(now).includes('\n') || String(now).length > 60;
    const box = kind === 'void' ? element('i', `${now} bytes`) : element(many ? 'textarea' : 'input', undefined, { value: now, spellcheck: false, autocomplete: 'off', ...(many ? { rows: 3 } : {}) });
    box.dataset.label = `${file}/${path}`; // so that what somebody types in the next one meanwhile isn't lost, see held() of fields.js
    box.was = box.value;
    box.addEventListener('change', () => { if (box.value === box.was) return undefined; box.was = box.value; return this.set(file, base, { title: name }, { [path]: box.value }, row); });
    label.append(element('b', name), element('span', kind), box);
    row.append(label, this.away(file, base, path, name));
    return row;
  }

  /** One that isn't there yet */
  another(file, base, path) {
    const all = element('details', undefined), form = element('form');
    const name = element('input', undefined, { placeholder: 'Its name', maxLength: 16, required: true, spellcheck: false, autocomplete: 'off' }), kind = element('select'), value = element('input', undefined, { placeholder: 'What it says', spellcheck: false, autocomplete: 'off' });
    for (const [box, words] of [[name, 'Name of the new field'], [kind, 'Kind of the new field'], [value, 'What the new field says']]) box.setAttribute('aria-label', words);
    for (const one of this.kinds) kind.append(element('option', one, { value: one, selected: one === 'int' }));
    form.append(name, kind, value, element('button', 'Add it'));
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      return this.set(file, base, { hand: `A new field ${name.value}` }, { [path ? `${path}/${name.value}` : name.value]: `${kind.value}: ${value.value}` });
    });
    all.append(element('summary', 'A new field'), form);
    return all;
  }

  /** The paths go out below the place of the thing itself: that is what the line about it names */
  async set(file, base, field, values, row) {
    const short = (path) => (base && path.startsWith(`${base}/`) ? path.slice(base.length + 1) : path);
    const its = Object.fromEntries(Object.entries(values).map(([name, value]) => (['Remove', 'Copy'].includes(name) ? [name, short(value)] : [short(name), value])));
    row?.classList.add('busy');
    try { await this.write(`file > ${file}${base ? ` > ${base}` : ''}`, field, its); } finally { row?.classList.remove('busy'); }
  }
}
