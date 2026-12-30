// A script in the middle: its code to be written, with colors, line numbers and the functions of the game at hand. It is written and compiled with F7 or Ctrl+S, and when one leaves it: then the lines that the
// compiler doesn't understand stand below it, and a click goes there. What the compiler and the engine say of it comes from make_script, which an agent calls, too
import { $, FAR, element, notice, outside, quieten, read } from './small.js';
import { Trial } from './try.js';

const WORDS = /\/\/.*|\/\*[\s\S]*?(?:\*\/|$)|"(?:\\.|[^"\\\n])*"?|\b\d+(?:\.\d+)?f?\b|#include\b|\b[A-Za-z_]\w*\b/g;
const KEYS = new Set('break case const continue default do else for if return struct switch while'.split(' '));
const KINDS = new Set('action effect event float int itemproperty json location object sqlquery string talent vector void cassowary'.split(' '));
const NAMES = 8; // that are offered while one types
const MARKS = new Map(); // {file: the numbers of its marked lines}, as long as the window is open
const names = { rows: null }; // the functions and constants of the game: {name: [name, how it is called, what it does]}

export async function functions() {
  names.rows ??= read('choices', 'functions').then(({ rows }) => new Map(rows.map((row) => [row[0], row])));
  try { return await names.rows; } catch { names.rows = null; return new Map(); }
}

/** The code as pieces in color. known: the names that the game has */
export function painted(code, known) {
  const out = [];
  let at = 0;
  for (const { 0: word, index } of code.matchAll(WORDS)) {
    const kind = word.startsWith('//') || word.startsWith('/*') ? 'comment' : word[0] === '"' ? 'text' : /^\d/.test(word) ? 'number' : KEYS.has(word) || word[0] === '#' ? 'key' : KINDS.has(word) ? 'kind'
      : known.has(word) ? (/^[A-Z][A-Z\d_]+$/.test(word) ? 'number' : 'known') : '';
    if (!kind) continue;
    out.push(code.slice(at, index), element('span', word, { className: kind }));
    at = index + word.length;
  }
  return [...out, code.slice(at)];
}

/** The function in whose brackets a place of the code stands, or "" */
export function calling(code, at) {
  let deep = 0;
  for (let n = at - 1; n >= 0 && at - n < 1500; n -= 1) {
    if (code[n] === ')') deep += 1;
    else if (/[;{}]/.test(code[n])) return '';
    else if (code[n] === '(' && deep) deep -= 1;
    else if (code[n] === '(') return code.slice(0, n).match(/([A-Za-z_]\w*)\s*$/)?.[1] ?? '';
  }
  return '';
}

/** The names of the game with what they do, to look for one and to put it into the code */
export function functionList() {
  const place = element('div', undefined, { className: 'functions' });
  const search = element('input', undefined, { type: 'search', placeholder: 'A name, or what it shall do', autocomplete: 'off' });
  search.setAttribute('aria-label', 'Search in the functions and constants of the game');
  const box = element('div', undefined, { className: 'picks' });
  place.append(search, box);
  const draw = async () => {
    const parts = search.value.toLowerCase().split(/\s+/).filter(Boolean), rows = [...(await functions()).values()];
    const mark = ([name, call, does]) => { // a name that begins so stands first, then one that has it in it, then what is only said of it
      const [low, all] = [name.toLowerCase(), `${name} ${does}`.toLowerCase()];
      return parts.every((part) => all.includes(part)) ? (low.startsWith(parts[0]) ? 3 : 0) + (parts.every((part) => low.includes(part)) ? 2 : 0) + (call.includes('(') ? 1 : 0) + 1 - name.length / 100 : -1;
    };
    const fits = parts.length ? rows.map((row) => [mark(row), row]).filter(([much]) => much >= 0).sort((a, b) => b[0] - a[0]).slice(0, 60).map(([, row]) => row) : [];
    box.replaceChildren(...fits.map(([name, call, does]) => {
      const one = element('details');
      const head = element('summary', name);
      const put = element('button', 'Put it in', { type: 'button', title: 'Where the caret is in the code' });
      put.addEventListener('mousedown', (event) => event.preventDefault());
      put.addEventListener('click', () => document.dispatchEvent(new CustomEvent('insert', { detail: name })));
      one.append(head, element('code', call), element('p', does), put);
      return one;
    }), ...(fits.length ? [] : [element('p', parts.length ? 'Nothing in the game is called so.' : `${rows.length} functions and constants. Try "gold", or "open a door".`, { className: 'note' })]));
  };
  search.addEventListener('input', draw);
  draw();
  return place;
}

/** Where marked lines are after somebody has written: they keep to their words, and not to their number */
export function moved(marks, before, after) {
  let from = 0, end = 0;
  while (from < Math.min(before.length, after.length) && before[from] === after[from]) from += 1;
  while (end < Math.min(before.length, after.length) - from && before.at(-1 - end) === after.at(-1 - end)) end += 1;
  const by = after.length - before.length;
  return [...new Set(marks.map((line) => (line <= from ? line : line > before.length - end ? line + by : Math.min(line, Math.max(1, after.length - end)))))].sort((a, b) => a - b);
}

/** The line in which a name begins to be: its function with what it does, else where it is told beforehand, else the last value of that name before a line. 0: nowhere here */
export function definedIn(code, name, before = Infinity) {
  const plain = code.replace(/\/\/.*|\/\*[\s\S]*?\*\/|"(?:\\.|[^"\\\n])*"/g, (one) => one.replace(/[^\n]/g, ' ')); // what is only said there doesn't count, and each line stays where it is
  const lines = { does: [], told: [], value: [] };
  for (const one of plain.matchAll(new RegExp(`\\b(\\w+)\\s+(${name})\\s*(\\([^()]*(?:\\([^()]*\\)[^()]*)*\\)\\s*(\\{)?|[=;,)])`, 'g'))) {
    if (['return', 'else', 'case', 'new'].includes(one[1])) continue;
    lines[one[4] ? 'does' : one[3][0] === '(' ? 'told' : 'value'].push(plain.slice(0, one.index + one[0].indexOf(name, one[1].length)).split('\n').length);
  }
  return lines.does[0] ?? lines.told[0] ?? lines.value.findLast((line) => line <= before) ?? lines.value[0] ?? 0;
}

const taken = (code) => [...code.matchAll(/^\s*#include\s+"(\w+)"/gm)].map(([, name]) => name.toLowerCase());

export class Script {
  /** does(tool, given, hand, next): one step in the module, next hears what the engine said */
  /** opens(name, line): another script, at that line. finds(word): where else it stands */
  constructor(place, { does, opens, finds }) {
    Object.assign(this, { place, does, opens, finds, from: [], file: '', was: '', faults: [], known: new Map(), lent: new Set() });
    addEventListener('beforeunload', (event) => { if (this.open()) event.preventDefault(); });
    document.addEventListener('insert', ({ detail }) => { if (this.box?.isConnected) this.insert(detail); });
    addEventListener('beforeprint', () => this.paper());
    addEventListener('afterprint', () => this.printed?.remove());
  }

  get name() { return this.file.replace(/\.nss$/, ''); }
  /** Whether something is written here that isn't in the module */
  open() { return Boolean(this.box?.isConnected) && this.box.value !== this.was; }

  async show(file) {
    const { code, faults } = await read('choices', `code of ${file}`);
    if (this.file === file && this.box?.isConnected) {
      if (code === this.was) return;
      if (this.open()) { this.was = code; notice('Somebody else has changed this script. What you have written stays here, and stands in the module when you leave it. Undo brings theirs back.', { long: 12000 }); return; }
      Object.assign(this, { was: code, faults: this.told(faults.join('\n')) });
      this.box.value = code;
      this.draw();
      return;
    }
    Object.assign(this, { file, was: code });
    this.faults = this.told(faults.join('\n'));
    this.make(code);
    this.known = await functions();
    this.draw();
  }

  make(code) {
    const bar = element('div', undefined, { className: 'acts' });
    this.save = element('button', 'Save and compile', { type: 'button', title: 'F7 or Ctrl+S. It is done by itself, too, when you go on to something else' });
    this.save.addEventListener('click', () => this.write());
    this.help = element('p', '', { className: 'help' });
    this.goes = element('button', 'Try it', { type: 'button', title: 'F9: see at once what it does, without the game. It is saved and compiled first' });
    this.goes.addEventListener('click', () => this.tries());
    const seek = element('button', 'Find', { type: 'button', title: 'Find and replace in this script (Ctrl+F, F3 for the next one). Ctrl+/ makes the marked lines a comment' });
    seek.addEventListener('click', () => this.seek(this.finder.hidden));
    this.other = element('button', 'Other editor', { type: 'button', hidden: FAR }); // it opens on the computer
    this.other.addEventListener('click', () => this.lends().catch((err) => notice(err.message, { bad: true })));
    this.lies();
    bar.append(this.save, this.goes, seek, this.other, this.help);
    this.box = element('textarea', undefined, { value: code, spellcheck: false, wrap: 'off', autocapitalize: 'off' });
    this.box.setAttribute('aria-label', `The code of ${this.name}. Esc, and then Tab, leaves it`);
    this.under = element('pre');
    this.finder = this.finding();
    this.lines = element('pre', undefined, { className: 'numbers' });
    for (const one of [this.under, this.lines]) one.setAttribute('aria-hidden', true);
    this.lines.title = 'A click marks the line, and F2 goes from mark to mark';
    this.lines.addEventListener('click', (event) => { const n = [...this.lines.children].indexOf(event.target.closest('span')); if (n >= 0) this.mark(n + 1); });
    this.had = null;
    this.offer = element('div', undefined, { className: 'offer', hidden: true });
    this.sheet = element('div', undefined, { className: 'code' });
    const both = element('div', undefined, { className: 'both' });
    both.append(this.under, this.box, this.offer);
    this.sheet.append(this.lines, both);
    this.list = element('div', undefined, { className: 'faults', hidden: true });
    this.box.addEventListener('input', () => { this.draw(); this.names(); });
    this.box.addEventListener('keydown', (event) => this.typed(event));
    this.box.addEventListener('click', (event) => { if (event.ctrlKey) this.leads(); });
    for (const when of ['keyup', 'click']) this.box.addEventListener(when, () => this.tell());
    this.box.addEventListener('blur', () => { this.offer.hidden = true; this.tab = false; });
    this.trial = new Trial(element('section'), () => this.box.focus());
    this.place.replaceChildren(bar, this.finder, this.sheet, this.list, this.trial.place);
    this.place.scrollTop = 0;
  }

  draw() {
    const code = this.box.value, all = code.split('\n'), wrong = new Set(this.faults.map(([line]) => line));
    this.under.replaceChildren(...painted(code, this.known), '\n');
    if (this.had && MARKS.has(this.file)) MARKS.set(this.file, moved(MARKS.get(this.file), this.had, all));
    this.had = all;
    const marked = new Set(MARKS.get(this.file));
    this.lines.replaceChildren(...all.map((_, n) => element('span', `${n + 1}\n`, { className: [wrong.has(n + 1) ? 'wrong' : '', marked.has(n + 1) ? 'kept' : ''].join(' ').trim() })));
    this.box.style.width = `max(100%, ${Math.max(...all.map((one) => one.replaceAll('\t', '    ').length)) + 3}ch)`;
    this.box.style.height = `${(all.length + 2) * 1.5}em`;
    this.save.disabled = !this.open() && !this.faults.length;
    this.list.hidden = !this.faults.length;
    this.list.replaceChildren(...this.faults.map(([line, words, cause]) => {
      const one = element(line ? 'button' : 'p', undefined, line ? { type: 'button' } : {});
      one.append(element('b', line ? `Line ${line}` : ''), ` ${words}`, ...(cause ? [element('i', `Often: ${cause}`)] : []));
      if (line) one.addEventListener('click', () => this.go(line));
      return one;
    }));
  }

  // ---- marked lines, and paper ----------------------------------------------------------------
  /** The number of the line with the caret */
  line() { return this.box.value.slice(0, this.box.selectionStart).split('\n').length; }

  mark(line = this.line()) {
    const marks = MARKS.get(this.file) ?? [];
    MARKS.set(this.file, marks.includes(line) ? marks.filter((one) => one !== line) : [...marks, line].sort((a, b) => a - b));
    this.draw();
  }

  /** To the next marked line, or the one before, and around */
  leap(way = 1) {
    const marks = MARKS.get(this.file) ?? [], here = this.line();
    if (!marks.length) { notice('No line is marked. Ctrl+F2 marks the one with the caret, and so does a click on its number.', { long: 5000 }); return; }
    this.go((way > 0 ? marks.find((one) => one > here) : marks.findLast((one) => one < here)) ?? marks.at(way > 0 ? 0 : -1));
  }

  /** What is printed: this script alone, in black on white. Else a printer would get a dark window with a piece of it */
  paper() {
    this.printed?.remove();
    if (!this.box?.isConnected) return;
    const list = element('ol');
    this.printed = element('section', undefined, { id: 'paper' });
    list.append(...this.box.value.replace(/\s+$/, '').split('\n').map((line) => element('li', line || ' ')));
    this.printed.append(element('h1', this.name), list);
    document.body.append(this.printed);
  }

  // ---- find and replace -----------------------------------------------------------------------
  finding() {
    const form = element('form', undefined, { className: 'inside', hidden: true });
    const box = (words, name) => { const one = element('input', undefined, { type: 'text', placeholder: words, name, autocomplete: 'off', spellcheck: false }); one.setAttribute('aria-label', words); return one; };
    const button = (words, title, run) => { const one = element('button', words, { type: 'button', title }); one.addEventListener('click', run); return one; };
    this.find = box('Find', 'find');
    this.instead = box('Put this in its place', 'instead');
    this.count = element('span', '', { className: 'note' });
    this.count.setAttribute('role', 'status');
    form.append(this.find, button('\u2191', 'The one before (Shift+F3)', () => this.next(-1)), button('\u2193', 'The next one (F3 or Enter)', () => this.next()), this.count, this.instead, button('Replace', 'This one, and on to the next', () => this.replace()),
      button('All', 'All of them. Ctrl+Z in the code takes it back', () => this.replaceAll()), button('\u00d7', 'Esc', () => this.seek(false)));
    this.find.addEventListener('input', () => this.counts());
    form.addEventListener('submit', (event) => event.preventDefault());
    form.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') this.seek(false);
      else if (event.key === 'F3' || event.key === 'Enter' && event.target === this.find) this.next(event.shiftKey ? -1 : 1);
      else if (event.key === 'Enter' && event.target === this.instead) this.replace();
      else return;
      event.preventDefault();
      event.stopPropagation();
    });
    return form;
  }

  /** Where the word stands in the code. A word in small letters is found in capitals, too */
  hits() {
    const [word, code] = [this.find.value, this.box.value], same = word !== word.toLowerCase();
    const out = [], [all, one] = same ? [code, word] : [code.toLowerCase(), word];
    if (one) for (let at = all.indexOf(one); at >= 0; at = all.indexOf(one, at + one.length)) out.push(at);
    return out;
  }

  counts(at = -1) {
    const many = this.hits().length;
    this.count.textContent = !this.find.value ? '' : !many ? 'not there' : at >= 0 ? `${at + 1} of ${many}` : `${many}`;
  }

  seek(on) {
    this.finder.hidden = !on;
    if (!on) { this.box.focus(); return; }
    const marked = this.box.value.slice(this.box.selectionStart, this.box.selectionEnd);
    if (marked && !marked.includes('\n')) this.find.value = marked;
    this.find.focus();
    this.find.select();
    this.counts();
  }

  /** Marks the next one after the caret, and begins again at the top. way: -1 is the one before. stay: whoever types in the line above stays there */
  next(way = 1, stay = !this.finder.hidden && this.finder.contains(document.activeElement)) {
    const all = this.hits(), from = document.activeElement;
    if (!all.length) { this.counts(); return false; }
    const here = way > 0 ? all.findIndex((at) => at >= this.box.selectionEnd) : all.findLastIndex((at) => at < this.box.selectionStart);
    const n = here < 0 ? (way > 0 ? 0 : all.length - 1) : here;
    this.box.focus();
    this.box.setSelectionRange(all[n], all[n] + this.find.value.length);
    this.lines.children[this.box.value.slice(0, all[n]).split('\n').length - 1]?.scrollIntoView({ block: 'nearest' });
    if (stay) from.focus();
    this.counts(n);
    return true;
  }

  replace() {
    const from = this.box.selectionStart;
    if (this.hits().includes(from) && this.box.selectionEnd - from === this.find.value.length) this.insert(this.instead.value);
    if (this.next()) this.instead.focus();
  }

  /** In one step, so that one Ctrl+Z takes all of it back */
  replaceAll() {
    const all = this.hits(), code = this.box.value, long = this.find.value.length;
    if (!all.length) { this.counts(); return; }
    const pieces = all.map((at, n) => code.slice(n ? all[n - 1] + long : 0, at));
    this.box.focus();
    this.box.select();
    this.insert([...pieces, code.slice(all.at(-1) + long)].join(this.instead.value));
    this.count.textContent = `${all.length} replaced`;
  }

  /** The marked lines as a comment, and back */
  remark() {
    const code = this.box.value, from = code.lastIndexOf('\n', this.box.selectionStart - 1) + 1;
    const end = code.indexOf('\n', Math.max(from, this.box.selectionEnd - (this.box.selectionEnd > this.box.selectionStart ? 1 : 0))), to = end < 0 ? code.length : end;
    const lines = code.slice(from, to).split('\n'), full = lines.filter((line) => line.trim());
    const off = full.length > 0 && full.every((line) => /^\s*\/\//.test(line));
    const made = lines.map((line) => (off ? line.replace(/^(\s*)\/\/ ?/, '$1') : line.trim() ? line.replace(/^(\s*)/, '$1// ') : line)).join('\n');
    this.box.setSelectionRange(from, to);
    this.insert(made);
    this.box.setSelectionRange(from, from + made.length);
  }

  /** To a line, with the whole of it marked */
  go(line) {
    const all = this.box.value.split('\n');
    const from = all.slice(0, line - 1).join('\n').length + (line > 1 ? 1 : 0);
    this.box.focus();
    this.box.setSelectionRange(from, from + (all[line - 1] ?? '').length);
    this.lines.children[line - 1]?.scrollIntoView({ block: 'center' });
  }

  /** Into the module, and through the compiler. What doesn't compile yet is kept as well */
  async write() {
    if (!this.open() && !this.faults.length) return;
    const code = this.box.value, { name, file } = this;
    await this.does('make_script', { name, code }, `The script ${name}`, (said) => { if (this.file === file) { this.was = code; this.hear(said); } return null; });
  }

  /** Plays it. What doesn't compile can't be played, and then its mistakes stand there already */
  async tries() {
    await this.write();
    if (this.faults.length || !this.box?.isConnected) return;
    quieten(); // that it was compiled is seen by what stands there now
    try { await this.trial.show(this.file); } catch (err) { notice(err.message, { bad: true }); }
  }

  // ---- in an editor of their own -------------------------------------------------------------
  /** Into the program that opens such files on this computer, or no longer */
  async lends() {
    const { name } = this;
    if (this.lent.has(name)) { await outside({ do: 'end', name }); notice(`${name} is only here again. What you saved in the other editor is in the module.`, { long: 6000 }); return; }
    await this.write();
    await outside({ do: 'open', name, code: this.box.value });
    notice(`${name} opens in your other editor. Each time you save it there, it goes into the module and is compiled. If your computer asks which program shall open it, choose the one that you write with.`, { long: 12000 });
  }

  /** names: the scripts that lie there now */
  lies(names) {
    if (names) this.lent = new Set(names);
    if (!this.other) return;
    const there = this.lent.has(this.name);
    this.other.setAttribute('aria-pressed', there);
    this.other.title = there ? 'It lies in your other editor, too. Press this to end that' : 'Opens it in the program that opens .nss files on this computer, such as VS Code. What you save there goes into the module and is compiled';
  }

  /** It was saved there, and is in the module. said: what the compiler says. both: it had been changed here as well */
  returned(name, said, both) {
    if (this.name === name && this.box?.checkVisibility() && !this.open()) this.hear(said);
    else { const [first] = this.told(said, name); notice(first ? `${name} came from your other editor, and does not compile yet${first[0] ? `. Line ${first[0]}` : ''}: ${first[1]}` : `${name} came from your other editor, and is compiled.`, { bad: Boolean(first), long: 8000 }); }
    if (both) notice(`${name} had been changed here, too, while the module was closed there. What you saved in the other editor counts now, and Undo brings back what stood here.`, { long: 15000 });
  }

  /** Before something else is shown here */
  async leave() {
    if (this.open()) await this.write();
  }

  /** The mistakes in an answer: [[line, or 0 if it is in none of these, what is wrong, why that may be]] */
  told(said, name = this.name) {
    const out = [];
    for (const [, file, line, words, more] of said.matchAll(/^(\w+)\.nss\((\d+)\): (?:ERROR: )?(.+)((?:\n {2}.+)*)/gm)) {
      const cause = more.match(/^ {2}(?:Likely cause: )(.+)/m)?.[1] ?? '';
      const plain = words[0] + words.slice(1).toLowerCase();
      if (file === name) out.push([Number(line), plain, cause]);
      else out.push([0, `${plain}, in line ${line} of ${file}, which it takes in`, cause]);
    }
    return out.length || !said.includes('NOT COMPILED') ? out : [[0, said.split('\n').slice(1, 3).join(' ') || said.split('\n')[0]]];
  }

  hear(said) {
    this.faults = this.told(said);
    if (this.faults.length) notice('It is saved, but it does not compile yet. Until then the game knows nothing of what is new in it.', { bad: true, long: 8000 });
    else notice(said.match(/^COMPILED: \d+ Errors\. Script '\w+' (?:compiled successfully(?:\. )?)?(.*)/m)?.[1].replace(/^has /, 'It has ') || 'Compiled, and in the module.', { long: 5000 });
    this.draw();
  }

  // ---- while one types ----------------------------------------------------------------------
  /** Text at the caret, as if it was typed, so that the browser's own Ctrl+Z takes it back */
  insert(text, back = 0) {
    this.box.focus();
    if (back) this.box.setSelectionRange(this.box.selectionStart - back, this.box.selectionStart);
    document.execCommand('insertText', false, text);
  }

  word() {
    return this.box.selectionStart === this.box.selectionEnd ? this.box.value.slice(0, this.box.selectionStart).match(/[A-Za-z_]\w*$/)?.[0] ?? '' : '';
  }

  /** To where the name at the caret comes from: in this script, in one that it takes in, or in one that those take in. What the game itself has says what it does */
  async leads() {
    const { value, selectionStart: at } = this.box, name = value.slice(0, at).match(/\w*$/)[0] + value.slice(at).match(/^\w*/)[0], here = this.line(), was = [this.name, here];
    if (!/^[A-Za-z_]/.test(name)) return;
    const asked = value.split('\n')[here - 1].match(/^\s*#include\s+"(\w+)"/)?.[1].toLowerCase();
    const line = !asked && definedIn(value, name, here);
    if (line) { if (line !== here) { this.from.push(was); this.go(line); } return; }
    const rest = asked ? [asked] : taken(value), seen = new Set(rest);
    for (const one of rest) {
      const { code } = asked ? {} : await read('choices', `code of ${one}.nss`), there = asked ? 1 : definedIn(code ?? '', name);
      if (there) { this.from.push(was); await this.opens(one, there); return; }
      for (const more of taken(code ?? '')) if (!seen.has(more)) { seen.add(more); rest.push(more); }
    }
    const [, call, does] = this.known.get(name) ?? [];
    notice(call ? `The game itself has it: ${call}. ${does ?? ''}` : `${name} begins neither here nor in what this script takes in.`, { long: 9000 });
  }

  /** Back to where F12 was pressed */
  async back() {
    const [name, line] = this.from.pop() ?? [];
    if (!name) return;
    if (name === this.name) this.go(line); else await this.opens(name, line);
  }

  /** The names that begin like the word before the caret, those of this script first */
  names() {
    const word = this.word(), low = word.toLowerCase();
    const mine = new Set(this.box.value.match(/\b[A-Za-z_]\w{2,}\b/g));
    const fits = low.length < 3 ? [] : [...new Set([...mine, ...this.known.keys()])].filter((one) => one.toLowerCase().startsWith(low) && one !== word).sort((a, b) => a.length - b.length || a.localeCompare(b)).slice(0, NAMES);
    this.offer.hidden = !fits.length;
    this.at = 0;
    this.offer.replaceChildren(...fits.map((one, n) => {
      const button = element('button', one, { type: 'button', tabIndex: -1, title: this.known.get(one)?.[1] ?? 'In this script' });
      button.setAttribute('aria-pressed', n === 0);
      button.addEventListener('mousedown', (event) => { event.preventDefault(); this.take(one); });
      return button;
    }));
    const before = this.box.value.slice(0, this.box.selectionStart).split('\n');
    this.offer.style.transform = `translate(${before.at(-1).replaceAll('\t', '    ').length - word.length}ch, ${before.length * 1.5}em)`;
    this.tell();
  }

  take(name) {
    this.insert(name, this.word().length);
    this.offer.hidden = true;
  }

  /** What the function wants whose brackets are open */
  tell() {
    const [, call, does] = this.known.get(calling(this.box.value, this.box.selectionStart)) ?? this.known.get(this.word()) ?? [];
    this.help.replaceChildren(...(call ? [element('b', call), ` ${does ?? ''}`] : []));
    this.help.title = call ? `${call}\n${does ?? ''}` : '';
  }

  typed(event) {
    const offered = !this.offer.hidden && [...this.offer.children];
    const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    if (event.key === 'F7' || event.ctrlKey && event.key.toLowerCase() === 's') this.write();
    else if (event.key === 'F9') this.tries();
    else if (event.ctrlKey && ['f', 'h'].includes(event.key.toLowerCase())) this.seek(true);
    else if (event.key === 'F2') { if (event.ctrlKey) this.mark(); else this.leap(event.shiftKey ? -1 : 1); }
    else if (event.key === 'F12') { if (event.shiftKey) this.finds(this.box.value.slice(0, this.box.selectionStart).match(/\w*$/)[0] + this.box.value.slice(this.box.selectionStart).match(/^\w*/)[0]); else this.leads().catch((err) => notice(err.message, { bad: true })); }
    else if (event.altKey && event.key === 'ArrowLeft') this.back();
    else if (event.key === 'F3') { if (this.find.value) this.next(event.shiftKey ? -1 : 1, false); else this.seek(true); }
    else if (event.ctrlKey && event.key === '/') this.remark();
    else if (offered && step) {
      this.at = (this.at + step + offered.length) % offered.length;
      offered.forEach((one, n) => one.setAttribute('aria-pressed', n === this.at));
    } else if (offered && ['Enter', 'Tab'].includes(event.key)) this.take(offered[this.at].textContent);
    else if (event.key === 'Escape') { this.offer.hidden = true; this.tab = true; } // after Esc the Tab key goes on to the next thing on the page, for those who have only the keys
    else if (event.key === 'Tab' && !this.tab && !event.shiftKey) this.insert('    ');
    else if (event.key === 'Enter' && !event.ctrlKey) {
      const line = this.box.value.slice(0, this.box.selectionStart).split('\n').at(-1);
      this.insert(`\n${line.match(/^\s*/)[0]}${/\{\s*$/.test(line) ? '    ' : ''}`);
      this.lines.children[this.box.value.slice(0, this.box.selectionStart).split('\n').length - 1]?.scrollIntoView({ block: 'nearest' });
    } else if (event.key === '}' && /(^|\n) {4,}$/.test(this.box.value.slice(0, this.box.selectionStart))) this.insert('}', 4); // the end of a block stands below its beginning
    else return;
    event.preventDefault();
  }
}
