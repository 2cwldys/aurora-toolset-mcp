// The right side: the settings of what is chosen, by the names that the Aurora toolset gives them. aurora_mcp/asking.py says which there are and which tool changes them, and a change is written at once
import { read as leaf } from '../view/reading.js';
import { chances } from './chances.js';
import { paints } from './paint.js';
import { face, shapeOf, shown, signOf } from './faces.js';
import { hearing, heardIn, quiet, sounds, voices } from './hear.js';
import { about, bunched } from './many.js';
import { Raw } from './raw.js';
import { functionList } from './script.js';
import { tries } from './try.js';
import { uses } from './uses.js';
import { $, call, element, notice, read, sign, TONGUES, WOMEN } from './small.js';

const MOST = 200; // rows of a long list that are shown at once
const lists = new Map(); // {name of a long list: its rows}, for each is asked for once
const label = (field) => field.title ?? field.label;
const plain = (text) => String(text).toLowerCase();

async function list(name) {
  if (!lists.has(name)) lists.set(name, read('choices', name));
  try { return await lists.get(name); } catch (err) { lists.delete(name); throw err; }
}

export class Fields {
  /** change(settings, field, values): writes them. acts(key, title): the buttons for all of it */
  constructor(place, change, acts) {
    Object.assign(this, { place, change, acts, key: '', tab: {}, about: null, tongue: '' });
  }

  clear() {
    this.key = '';
    this.place.replaceChildren();
    delete this.place.dataset.of;
  }

  /** Several things at once: who they are, and below it what all of them have. What is different in them says so */
  many(rows, leave, go, arrange, keep) {
    const numbers = new Map();
    for (const [, kind, n] of rows.map(({ key }) => key.split('/'))) numbers.set(kind, [...numbers.get(kind) ?? [], n]);
    const key = `things:${rows[0].key.replace(/^thing:/, '').split('/')[0]}/${[...numbers].map(([kind, those]) => `${kind}/${those.join('.')}`).join('+')}`;
    const top = about(rows, leave, go, arrange, keep);
    if (this.shown !== key) { this.place.replaceChildren(...top); this.shown = ''; this.about = null; } // the settings of three hundred things take a moment
    return this.show(key, null, top);
  }

  /** Whole areas or blueprints, and what all of them have in common */
  bunch(rows, leave, go, away) {
    const [kind] = rows[0].key.split(':');
    return this.show(`${kind}s:${rows.map(({ key }) => key.slice(kind.length + 1)).join('+')}`, null, bunched(rows, leave, go, away));
  }

  /** Shows what is set in one thing. The tab and the place in it stay, as long as it is a thing of the same kind */
  async show(key, node, top = null) {
    this.key = key;
    if (['areas', 'talks'].includes(key)) return this.clear();
    const about = await read('settings', key);
    if (this.key !== key) return; // something else was chosen in the meantime
    if (/^thing:/.test(key) && about.tabs.length) about.tabs.push({ name: 'Try', fields: [] });
    if (/^(area|thing|blueprint|quest|faction|talk):/.test(key) && about.tabs.length) about.tabs.push({ name: 'Used', fields: [] });
    if (/^(module$|(area|thing|blueprint|quest|faction|talk):)/.test(key) && about.tabs.length) about.tabs.push({ name: 'Raw', fields: [] });
    const had = this.about?.kind === about.kind ? this.place.querySelector('.fields')?.scrollTop : 0;
    const held = this.held(key);
    this.about = about;
    this.shown = key;
    const head = element('header');
    const under = element('p');
    const known = [[node?.where], [node?.tag !== about.title ? node?.tag : '', 'Tag: scripts and other things find it by this name'], [node?.code, key.startsWith('thing:') ? 'Blueprint: it was made from this one' : 'File: under this name it lies in the module']];
    for (const [words, title] of known) if (words) under.append(...(under.childNodes.length ? [' \u00b7 '] : []), element('span', words, title ? { title } : {}));
    head.append(element('h2', about.title), under, ...this.acts(key, about.title, about.slides, about.levels, about.buttons), ...(sounds(key) ? [voices(key)] : []));
    const tabs = element('div', undefined, { className: 'tabs' });
    tabs.setAttribute('role', 'tablist');
    tabs.addEventListener('keydown', (event) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
      const next = step && about.tabs[(about.tabs.findIndex(({ name }) => name === this.open) + step + about.tabs.length) % about.tabs.length];
      if (next) { this.turn(next.name); tabs.querySelector('[aria-selected=true]').focus(); }
    });
    for (const { name } of about.tabs) {
      const button = element('button', name, { type: 'button' });
      button.setAttribute('role', 'tab');
      button.addEventListener('click', () => this.turn(name));
      tabs.append(button);
    }
    const body = element('div', undefined, { className: 'fields' });
    body.setAttribute('role', 'tabpanel');
    this.place.dataset.of = key; // until then it is the page of what was chosen before
    this.place.replaceChildren(...(top ?? [head]), ...about.notes.map((words) => element('p', words, { className: 'word' })), ...(about.tabs.length ? [tabs, body] : []));
    if (!about.tabs.length) return;
    this.turn(about.tabs.some(({ name }) => name === this.tab[about.kind]) ? this.tab[about.kind] : about.tabs[0].name, false);
    const back = () => {
      body.scrollTop = had ?? 0;
      if (held) this.hold(body.querySelector(`[data-label="${CSS.escape(held.label)}"]`), held);
    };
    if (['Raw', 'Used'].includes(this.open)) await this.late; // it is read by itself, for few people ever look at it
    if (this.key === key) back();
  }

  /** In which field somebody is, and what they have typed there meanwhile: the fields are made anew after each change, and nothing of that may get lost */
  held(key) {
    const at = document.activeElement;
    if (!at?.dataset.label || !this.place.contains(at)) return null;
    const held = { label: at.dataset.label, typed: this.shown === key && at.was !== undefined && at.value !== at.was ? at.value : null, from: at.selectionStart ?? null, to: at.selectionEnd ?? null };
    at.was = at.value; // this one goes, and must not write anything on its way
    return held;
  }

  hold(box, { typed, from, to }) {
    if (!box) return;
    box.focus();
    if (typed !== null) box.value = typed;
    if (from !== null && box.selectionStart !== null && box.setSelectionRange) box.setSelectionRange(from, to);
  }

  /** chosen: somebody clicked it, and it is opened for the next thing of this kind, too. If a thing doesn't have that tab, its first one only stands in for it */
  turn(name, chosen = true) {
    this.open = name;
    if (chosen) this.tab[this.about.kind] = name;
    for (const button of this.place.querySelectorAll('.tabs button')) {
      button.setAttribute('aria-selected', button.textContent === name);
      button.tabIndex = button.textContent === name ? 0 : -1;
      if (button.textContent === name) button.scrollIntoView({ block: 'nearest', inline: 'nearest' });
    }
    const body = this.place.querySelector('.fields');
    body.replaceChildren();
    if (name === 'Try') { body.append(tries({ ...this.about, key: this.key })); return; }
    if (name === 'Used') {
      this.late = uses(this.key, this.goes).catch((err) => element('p', err.message, { className: 'note' })).then((box) => { if (this.open === name) body.replaceChildren(box); });
      return;
    }
    if (name === 'Raw') {
      const raw = new Raw(this.key, (what, field, values) => this.change({ title: this.about.title, tool: 'set_properties', given: { what } }, field.hand ? { hand: `${this.about.title}: ${field.hand}` } : field, values));
      body.append(raw.box);
      this.late = raw.show().catch((err) => raw.box.replaceChildren(element('p', err.message, { className: 'note' })));
      return;
    }
    const those = this.about.tabs.find((one) => one.name === name).fields;
    const seen = new Set();
    for (const field of those) {
      if (field.kind === 'one') {
        if (!seen.has(field.group)) body.append(this.oneOf(those.filter(({ group }) => group === field.group)));
        seen.add(field.group);
      } else body.append(this.field(field));
    }
    body.scrollTop = 0;
    this.spells(those).catch(() => {}); // a word that nobody looked up is no reason to say anything
  }

  /** Below a text that players read: words that look misspelled, with what was meant. It comes a moment later, for it needs all words of the game */
  async spells(those) {
    const { key, open } = this, read_ = those.filter(({ colors, now }) => colors && /[^\W\d_]{3}|[^\x00-\x7f]/.test(now ?? ''));
    if (!read_.length || key.includes(' ')) return;
    await new Promise((done) => setTimeout(done, 350)); // whoever goes from one to the next waits for nothing
    if (this.key !== key || this.open !== open) return;
    const said = await read('check', `spelling of ${key}`);
    if (this.key !== key || this.open !== open) return;
    for (const field of read_) {
      const row = said[field.label] && this.place.querySelector(`.fields [data-label="${CSS.escape(field.label)}"]`)?.closest('.field');
      if (!row || row.querySelector('.slips')) continue;
      for (const [wrong, right] of said[field.label]) {
        const line = element('p', `${wrong}? `, { className: 'note slips' }), whole = new RegExp(`(?<![\\p{L}\\p{N}_])${wrong}(?![\\p{L}\\p{N}_])`, 'gu');
        for (const [words, does] of [[right, () => this.set(field, { [field.label]: field.now.replace(whole, right) }, row)], ['It is right', async () => { await call('set_properties', { what: 'spelling', values: { [wrong]: true } }); line.remove(); }]]) {
          const button = element('button', words, { type: 'button' });
          button.addEventListener('click', () => does().catch((err) => notice(err.message, { bad: true })));
          line.append(button);
        }
        row.append(line);
      }
    }
  }

  /** Writes it, and says beside the field that it is at work */
  async set(field, values, row) {
    row?.classList.add('busy');
    try { await this.change(this.about, field, values); } finally { row?.classList.remove('busy'); }
  }

  /** A text in the language that was chosen: its own words there, and behind them those that everybody reads who has none. {in: {language: words}, tongue: what the main words are in, if not English} */
  in(words, its) {
    const tongue = its?.in && this.tongue !== (its.tongue ?? 'English') ? this.tongue : '';
    return { tongue, now: tongue ? its.in[tongue] ?? '' : words, behind: !tongue ? '' : its.in[tongue] === null ? 'different' : words };
  }

  /** The list of languages, beside the colors of a text. One choice counts for all texts, so that somebody can go through a whole module with it */
  tongues(its) {
    const first = its.tongue ?? 'English', now = this.tongue || first;
    const mark = element('span', undefined, { className: now === first ? 'tongue' : 'tongue other' }), box = element('select', undefined, { title: 'In which language you write this. A tick: there are words in it already' });
    box.setAttribute('aria-label', 'Language of the text');
    const those = (more) => Object.keys(TONGUES).map((name) => element('option', `${name}${its.in[name + more] === undefined ? '' : ' \u2713'}`, { value: name + more, selected: name + more === now }));
    const women = element('optgroup', undefined, { label: 'Other words for a woman who plays' });
    women.append(...those(WOMEN));
    box.append(...those(''), women);
    box.addEventListener('change', () => {
      this.tongue = box.value;
      const body = this.place.querySelector('.fields'), top = body.scrollTop, at = [...body.querySelectorAll('.tongue')].indexOf(mark);
      this.turn(this.open, false);
      body.scrollTop = top;
      body.querySelectorAll('.tongue')[at]?.lastChild.focus();
    });
    mark.append(element('i', TONGUES[now.replace(WOMEN, '')] + (now.endsWith(WOMEN) ? ' \u2640' : '')), box); // the list lies over the mark, which has room beside the colors
    return mark;
  }

  field(field) {
    const { tongue, now, behind } = this.in(field.now, field);
    if (tongue) field = { ...field, now, label: `${field.label} in ${tongue}`, title: `${label(field)} in ${tongue}`, short: label(field) };
    const row = element('div', undefined, { className: `field ${field.kind}` });
    const made = this[field.kind](field, row);
    const id = `f_${field.label.replace(/\W+/g, '_')}`;
    const said = element(field.kind === 'tick' ? 'span' : 'label', field.short ?? label(field));
    if (made.matches?.('input, select, textarea, button')) { made.id = id; if (said.tagName === 'LABEL') said.htmlFor = id; }
    (made.className === 'both' ? made.firstChild : made).dataset.label = field.label;
    if (field.kind === 'tick') { const whole = element('label'); whole.append(made, said); row.append(whole); } else row.append(said, made);
    if (field.colors) { row.classList.add('colored'); const [bar, seen] = paints(made, field.names); said.after(bar); made.after(seen); if (field.in) bar.prepend(this.tongues(field)); }
    if (behind) made.placeholder = behind;
    if (field.mixed && !tongue) {
      row.classList.add('mixed');
      row.title = 'Not the same in all of them';
      if (field.kind === 'tick') made.indeterminate = true;
      for (const box of row.querySelectorAll('input, textarea')) box.placeholder = 'different';
    }
    if (field.note) row.append(element('p', field.note, { className: 'note' }));
    return row;
  }

  // ---- one kind after the other. Each gives what one types or clicks in ----
  tick(field, row) {
    const box = element('input', undefined, { type: 'checkbox', checked: Boolean(field.now) });
    box.addEventListener('change', () => this.set(field, { [field.label]: box.checked }, row));
    return box;
  }

  /** Some of which only one is in, as a row of buttons */
  oneOf(those) {
    const row = element('div', undefined, { className: 'field one' });
    row.setAttribute('role', 'radiogroup');
    for (const field of those) {
      const button = element('button', label(field), { type: 'button' });
      button.setAttribute('role', 'radio');
      button.setAttribute('aria-checked', Boolean(field.now));
      button.dataset.label = field.label;
      button.addEventListener('click', () => { if (!field.now) this.set(field, { [field.label]: true }, row); });
      row.append(button);
    }
    return row;
  }

  /** A line or many: written when one leaves it or presses Enter, and Escape takes back what was typed */
  typed(box, field, row, value = () => box.value) {
    box.was = box.value;
    const write = () => {
      if (box.value === box.was) return;
      const now = value();
      box.was = box.value; // so it is only written once
      this.set(field, { [field.label]: now }, row);
    };
    for (const when of ['change', 'blur']) box.addEventListener(when, write); // a text that was put back into its field counts as no change of its own
    box.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') { box.value = box.was; box.blur(); event.stopPropagation(); }
      if (event.key === 'Enter' && (box.tagName !== 'TEXTAREA' || event.ctrlKey)) { event.preventDefault(); write(); }
    });
    return box;
  }

  text(field, row) {
    const box = this.typed(element('input', undefined, { type: 'text', value: field.now ?? '', maxLength: field.most ?? 400, spellcheck: false, autocomplete: 'off' }), field, row);
    if (field.hints || field.from) box.addEventListener('focus', () => this.hints(box, field), { once: true });
    if (field.from !== 'script') return box;
    const both = element('div', undefined, { className: 'both' }); // the code of the one that stands there, or a new one for this place
    const own = field.now && this.has(`script:${field.now}.nss`); // most of them are from the game
    const open = element('button', own ? 'Edit' : field.now ? 'Open' : 'New', { type: 'button', title: own ? 'Show me its code' : field.now ? 'Read it, or begin it if nobody has written it yet' : 'Write one for this' });
    open.addEventListener('click', async () => {
      if (field.now) { this.go(`script:${field.now}.nss`, async (name) => { if (name !== field.now) await this.set(field, { [field.label]: name }, row); }, field.label === 'Appears When'); return; }
      const name = await this.begins(field);
      if (!name) return;
      await this.set(field, { [field.label]: name }, row);
      this.go(`script:${name}.nss`);
    });
    both.append(box, open);
    return both;
  }

  /** What the game's functions are called, for a script */
  functions() {
    return functionList();
  }

  /** Where it hangs and what it names, as it is read elsewhere. The code itself stands in the middle */
  page(field) {
    const box = element('div', undefined, { className: 'leaf' });
    read('page', field.now).then(({ parts }) => leaf(box, parts.filter(({ marks }) => marks), () => true, (key) => this.go(key))).catch((err) => { box.textContent = err.message; });
    return box;
  }

  async hints(box, field) {
    const rows = field.hints ?? (await list(field.from)).rows.map(([value]) => value);
    if (!rows.length) return;
    const those = element('datalist', undefined, { id: `${box.id}_hints` });
    those.append(...rows.slice(0, 1500).map((value) => element('option', undefined, { value })));
    box.after(those);
    box.setAttribute('list', those.id);
  }

  long(field, row) {
    const box = element('textarea', undefined, { value: field.now ?? '', rows: Math.min(12, Math.max(3, Math.ceil(String(field.now ?? '').length / 38))) });
    return this.typed(box, field, row);
  }

  number(field, row) {
    const box = element('input', undefined, { type: 'number', value: field.now, min: field.low, max: field.high, step: field.step === 1 ? 1 : 'any' });
    if (field.step !== 1) box.addEventListener('keydown', (event) => { // else the arrows would go by whole meters
      const step = { ArrowUp: 1, ArrowDown: -1 }[event.key];
      if (step) { box.value = Math.round((Number(box.value) + step * field.step) * 1000) / 1000; event.preventDefault(); }
    });
    return this.typed(box, field, row, () => {
      const value = Math.min(field.high, Math.max(field.low, Number(box.value)));
      box.value = value;
      return value;
    });
  }

  list(field, row) {
    if (field.rows) {
      const box = element('select');
      const rows = field.rows.some(([value]) => value === field.now) ? field.rows : [[field.now, field.mixed ? 'different' : field.now === '' || field.now === null ? '' : `${field.now} (not in the list)`], ...field.rows];
      box.append(...rows.map(([value, name]) => element('option', name, { value: JSON.stringify(value), selected: value === field.now })));
      box.addEventListener('change', () => this.set(field, { [field.label]: JSON.parse(box.value) }, row));
      return box;
    }
    const button = element('button', field.mixed ? 'different' : field.shown || '(none)', { type: 'button', className: 'choose' });
    button.append(sign('fold', 'fold'));
    if (field.pictured && !field.mixed) requestAnimationFrame(() => face(field.pictured, field.now, button)); // it stands on the page by then
    button.addEventListener('click', () => this.pick(field, (value) => this.set(field, { [field.label]: value }, row)));
    return button;
  }

  /** What somebody wears, can do and casts */
  said(field) {
    const box = element('div', undefined, { className: 'lines' });
    const rows = String(field.now ?? '').split('\n').filter(Boolean);
    box.append(...(rows.length ? rows : ['None']).map((words) => element('p', words)));
    return box;
  }

  color(field, row) {
    const box = element('input', undefined, { type: 'color', value: String(field.now).toLowerCase() });
    box.addEventListener('change', () => this.set(field, { [field.label]: box.value }, row));
    return box;
  }

  /** One of the game's 176 colors for bodies and clothes, or of those that light has: these have names, and one hue stands below itself from dark to bright */
  dye(field, row) {
    const button = element('button', field.mixed ? 'different' : `Color ${field.now}`, { type: 'button', className: 'choose dye' });
    const spot = element('i');
    button.prepend(spot);
    list(field.from).then(({ colors, names }) => {
      spot.style.background = colors[field.now] ?? 'transparent';
      if (names && !field.mixed) button.lastChild.textContent = names[field.now] ?? `Color ${field.now}`;
    }).catch(() => {});
    button.addEventListener('click', async () => {
      const { colors, names, deep } = await list(field.from);
      const chart = element('div', undefined, { className: names ? 'chart named' : 'chart' }), under = element('p', names?.[field.now] ?? '', { className: 'word' });
      if (names) chart.style.setProperty('--deep', deep);
      colors.forEach((color, n) => {
        const words = names?.[n] ?? `Color ${n}`, one = element('button', undefined, { type: 'button', title: words });
        one.style.background = color;
        one.setAttribute('aria-label', words);
        for (const kind of ['pointerenter', 'focus']) one.addEventListener(kind, () => { under.textContent = words; });
        one.setAttribute('aria-pressed', n === field.now);
        one.addEventListener('click', () => { $('ask').close(); this.set(field, { [field.label]: names?.[n] ?? n }, row); });
        chart.append(one);
      });
      this.over(label(field), chart, ...(names ? [under] : []));
      chart.querySelector('[aria-pressed=true]')?.focus();
    });
    return button;
  }

  /** Each stands for itself: it comes and goes by its own name, and the others stay as they are. counts: it can be there more than once, and once more with each click */
  each(field, row) {
    const many = (name) => (field.now.find(([one]) => one === name)?.[2] ?? 0) + 1;
    const set = (name, on) => this.set(field, field.counts ? { [field.label]: on ? `${name} ${many(name)}` : `no ${name}` } : { [name]: on }, row);
    const box = this.rows(field.now.map(([name, words]) => [words, () => set(name, false)]));
    box.append(this.more('Add', () => this.pick(field, (name) => set(name, true))));
    return box;
  }

  /** What an item can do. A power is chosen first, then how strong it is, and for some of them one thing more */
  powers(field, row) {
    const give = (hand, more) => this.set({ ...field, more }, { [field.label]: hand }, row);
    const box = this.rows(field.now.map(([name]) => [name, () => give(`without ${name}`, { remove_effects: [name] })]));
    const from = `powers of ${field.base}`;
    box.append(this.more('Add', () => this.pick({ from, label: 'Add a power' }, async (effect) => {
      const { rows, more } = await list(`${from} > ${effect}`), wish = { effect };
      const done = () => give(Object.values(wish).join(', '), { effects: [wish] });
      const extra = () => (more.length ? this.pick({ rows: more, label: effect }, (one) => { wish.extra = one; done(); }) : done());
      if (rows.length) this.pick({ rows, label: `${effect}: how much` }, (one) => { wish.value = one; extra(); }); else extra();
    })));
    return box;
  }

  /** What somebody wears and holds, slot by slot */
  worn(field, row) {
    const on = new Map(field.now), box = element('div', undefined, { className: 'rows' });
    for (const slot of [...field.slots, ...[...on.keys()].filter((one) => !field.slots.includes(one))]) {
      const line = element('div', undefined, { className: 'row' }), named = slot[0].toUpperCase() + slot.slice(1);
      const choose = element('button', on.get(slot) ?? 'nothing', { type: 'button', className: on.has(slot) ? 'choose' : 'choose bare', title: on.get(slot) ?? `Choose for: ${slot}` });
      choose.addEventListener('click', () => this.pick({ from: `item for ${slot}`, label: named }, (code) => this.set({ ...field, title: named, more: { wears: [`${slot}: ${code}`] } }, { [slot]: code }, row)));
      line.append(element('span', named), choose);
      if (on.has(slot)) line.append(this.away(named, () => this.set({ ...field, title: named, more: { wears: [`no ${slot}`] } }, { [slot]: 'nothing' }, row)));
      box.append(line);
    }
    return box;
  }

  several(field, row) {
    const box = this.rows(field.now.map((name) => [name, () => this.set(field, { [field.label]: field.now.filter((one) => one !== name).join(', ') || 'none' }, row)]));
    box.append(this.more('Add', () => this.pick(field, (value) => this.set(field, { [field.label]: [...field.now, value].join(', ') }, row))));
    return box;
  }

  /** What lies in a chest, what somebody carries, what a shop sells, and whom an encounter brings */
  things(field, row) {
    const words = ([code, , many, marks]) => `${code}${many > 1 ? ` x${many}` : ''}${marks.length ? ` (${marks.join(', ')})` : ''}`;
    const all = (rows) => this.set(field, { [field.label]: rows.map(words).join(', ') || 'none' }, row);
    const box = this.rows(field.now.map((one) => [`${one[2] > 1 ? `${one[2]} ` : ''}${one[1]}${one[3].length ? ` (${one[3].join(', ')})` : ''}`,
      () => (field.whole ? all(field.now.filter((other) => other !== one)) : this.set(field, { [field.gone]: one[0] }, row)), one[0]]));
    box.append(this.more('Add', () => this.pick(field, (code) => (field.whole ? all([...field.now, [code, '', 1, []]]) : this.set(field, { [field.label]: code }, row)))));
    return box;
  }

  /** What may lie in it besides */
  chances(field, row) {
    return chances(field, { pick: (chosen) => this.pick(field, chosen), write: (said) => this.set(field, { [field.label]: said }, row), away: (...about) => this.away(...about), more: (...about) => this.more(...about) });
  }

  variables(field, row) {
    const said = (name, value) => `${name} = ${typeof value === 'number' ? value : `'${String(value).replaceAll("'", '"')}'`}`;
    const box = this.rows([]);
    for (const [name, value] of field.now) {
      const line = element('div', undefined, { className: 'row' });
      const input = element('input', undefined, { type: 'text', value, spellcheck: false });
      input.setAttribute('aria-label', name);
      input.addEventListener('change', () => this.set(field, { [field.label]: said(name, typeof value === 'number' && input.value.trim() !== '' && !Number.isNaN(Number(input.value)) ? Number(input.value) : input.value) }, row));
      line.append(element('span', name, { title: name }), input, this.away(name, () => this.set(field, { [field.label]: `${name} = none` }, row)));
      box.append(line);
    }
    const line = element('form', undefined, { className: 'row new' });
    const [name, value] = [['Name', 32], ['Value', 400]].map(([placeholder, maxLength]) => element('input', undefined, { type: 'text', placeholder, maxLength, spellcheck: false }));
    line.append(name, value, element('button', 'Add', { type: 'submit' }));
    line.addEventListener('submit', (event) => {
      event.preventDefault();
      if (/^[^\s=]+$/.test(name.value)) this.set(field, { [field.label]: said(name.value, value.value.trim() !== '' && !Number.isNaN(Number(value.value)) ? Number(value.value) : value.value) }, row);
      else name.focus();
    });
    box.append(line);
    return box;
  }

  /** The entries of a quest, by their numbers */
  entries(field, row) {
    const box = this.rows([]);
    for (const [n, main, ends, its] of field.now) {
      const { tongue, now: words, behind } = this.in(main, its);
      const line = element('div', undefined, { className: 'entry' });
      const text = element('textarea', undefined, { value: words, placeholder: behind, rows: Math.max(2, Math.ceil(Math.max(words.length, main.length) / 38)) });
      text.setAttribute('aria-label', `Entry ${n}`);
      let was = words;
      for (const when of ['change', 'blur']) text.addEventListener(when, () => { // a color that was clicked is no change of its own for the browser
        if (text.value === was) return;
        was = text.value;
        this.set(field, { [tongue ? `${n} in ${tongue}` : ends ? `${n} end` : `${n}`]: was }, row);
      });
      const tick = element('label');
      const check = element('input', undefined, { type: 'checkbox', checked: ends });
      check.addEventListener('change', () => this.set(field, { [check.checked ? `${n} end` : `${n} goes on`]: main }, row));
      tick.append(check, 'Ends the quest');
      const head = element('p'), takes = ['Copy', 'Cut'].map((does) => {
        const button = element('button', does, { type: 'button', title: does === 'Cut' ? 'It goes elsewhere: to another number, or into another quest. Lines of conversations that write it go along' : 'Another one like it, here or in another quest' });
        button.addEventListener('click', () => this.takes({ tag: this.shown.slice(6), title: this.about.title, n, cut: does === 'Cut' }));
        return button;
      });
      head.append(element('b', `Entry ${n}`), ...takes, tick, this.away(`entry ${n}`, () => this.set(field, { [n]: 'none' }, row)));
      const [bar, seen] = paints(text);
      bar.prepend(this.tongues(its));
      line.append(head, bar, text, seen);
      box.append(line);
    }
    const next = Math.floor(Math.max(0, ...field.now.map(([n]) => n)) / 10) * 10 + 10;
    const line = element('form', undefined, { className: 'entry' });
    const text = element('textarea', undefined, { rows: 2, placeholder: `What the journal says then` });
    text.setAttribute('aria-label', `Entry ${next}`);
    const [bar, seen] = paints(text);
    line.append(element('p', `New entry ${next}`), bar, text, seen, element('button', 'Add', { type: 'submit' }));
    line.addEventListener('submit', (event) => { event.preventDefault(); if (text.value.trim()) this.set(field, { [next]: text.value }, row); });
    if (this.taken) box.append(this.puts(field, next, row));
    box.append(line);
    return box;
  }

  /** An entry of a quest is taken along: below the entries of each quest it can be put in now */
  takes(one) {
    this.taken = one;
    this.turn(this.open);
    const at = this.place.querySelector('.put input');
    at.scrollIntoView({ block: 'nearest' });
    at.select();
  }

  puts(field, next, row) {
    const { tag, title, n, cut } = this.taken, here = this.shown.slice(6);
    const line = element('form', undefined, { className: 'entry put' }), label = element('label', 'As entry ');
    const at = element('input', undefined, { type: 'number', min: 0, max: 2147483647, required: true, value: field.now.some(([one]) => one === n) ? next : n });
    label.append(at);
    const head = element('p');
    head.append(element('b', `Entry ${n}${tag === here ? '' : ` of ${title}`}`), this.away('what was taken along', () => { this.taken = null; line.remove(); }));
    line.append(head, label, element('button', cut ? 'Put it here' : 'Paste it here', { type: 'submit' }));
    line.addEventListener('submit', (event) => {
      event.preventDefault();
      if (cut) this.taken = null; // it is no longer where it was
      const hand = `${title}, entry ${n} ${tag !== here ? `${cut ? 'put' : 'copied'} into ${this.about.title} as` : cut ? 'made' : 'copied as'} entry ${at.value}`;
      this.change({ ...this.about, given: { what: `journal > ${tag}` } }, { ...field, hand }, { [`${n} ${cut ? 'move' : 'copy'} to`]: `${here} > ${at.value}` });
    });
    return line;
  }

  // ---- what they are made of ----
  /** those: [[words, what takes it away, a second name]] */
  rows(those) {
    const box = element('div', undefined, { className: 'rows' });
    for (const [words, gone, more] of those) {
      const line = element('div', undefined, { className: 'row' });
      line.append(element('span', words, { title: more ?? words }), this.away(words, gone));
      box.append(line);
    }
    return box;
  }

  away(words, gone) {
    const button = element('button', '\u00d7', { type: 'button', className: 'away', title: 'Take it away' });
    button.setAttribute('aria-label', `Take away ${words}`);
    button.addEventListener('click', gone);
    return button;
  }

  more(words, does) {
    const button = element('button', words, { type: 'button', className: 'more' });
    button.addEventListener('click', does);
    return button;
  }

  over(title, ...what) {
    const box = $('ask');
    const close = element('button', 'Close', { type: 'button' });
    close.addEventListener('click', () => box.close());
    const head = element('header');
    head.append(element('h2', title), close);
    box.oncancel = null;
    box.replaceChildren(head, ...what);
    box.className = 'wide';
    if (!box.open) box.showModal();
  }

  /** A long list, with a search over its names. field.bare: its codes mean nothing to anybody, so they aren't shown */
  async pick(field, chosen) {
    const { rows } = field.rows ? field : await list(field.from);
    const search = element('input', undefined, { type: 'search', placeholder: `Search in ${rows.length}`, autocomplete: 'off' });
    search.setAttribute('aria-label', 'Search');
    const box = element('div', undefined, { className: 'picks' }), seen = field.pictured;
    if (seen) box.dataset.shape = shapeOf(seen);
    const draw = () => {
      const pictures = [];
      const parts = plain(search.value).split(/\s+/).filter(Boolean);
      const fits = rows.filter((row) => { const its = plain(row.join(' ')); return parts.every((part) => its.includes(part)); });
      box.replaceChildren(...fits.slice(0, MOST).map(([value, name, more]) => {
        const one = element('button', undefined, { type: 'button' });
        if (seen) { one.append(sign(signOf(seen))); pictures.push([one, value]); }
        one.append(element('span', name), element('i', [more, value !== name && !field.bare ? value : ''].filter((words) => words !== '' && words !== undefined).join(' \u00b7 ')));
        one.setAttribute('aria-pressed', value === field.now);
        one.addEventListener('click', () => { $('ask').close(); chosen(value); });
        if (!heardIn(field.from)) return one;
        const both = element('div');
        both.append(hearing(`row:${field.from}/${value}`, name), one);
        return both;
      }), ...(fits.length > MOST ? [element('p', `And ${fits.length - MOST} more. Type a part of the name.`)] : fits.length ? [] : [element('p', 'Nothing is called so.')]));
      if (seen) shown(seen, pictures);
      if (!parts.length) box.querySelector('[aria-pressed=true]')?.scrollIntoView({ block: 'center' });
    };
    search.addEventListener('input', draw);
    search.addEventListener('keydown', (event) => { if (event.key === 'Enter') box.querySelector('button:not(.hear)')?.click(); });
    this.over(label(field), search, box);
    $('ask').addEventListener('close', quiet, { once: true });
    draw();
    search.focus();
  }
}

/** The lists that depend on what is in the module are asked for anew after a change */
export function forget() {
  for (const name of [...lists.keys()]) if (/^(script|conversation|item|creature|folders|powers|feats|special)/.test(name)) lists.delete(name);
}
