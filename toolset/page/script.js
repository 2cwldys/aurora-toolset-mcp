// A script in the middle: its code to be written, with colors, line numbers and the functions of the game at hand. It is written and compiled with F7 or Ctrl+S, and when one leaves it: then the lines that the
// compiler doesn't understand stand below it, and a click goes there. What the compiler and the engine say of it comes from make_script, which an agent calls, too
import { $, element, notice, quieten, read } from './small.js';
import { Trial } from './try.js';

const WORDS = /\/\/.*|\/\*[\s\S]*?(?:\*\/|$)|"(?:\\.|[^"\\\n])*"?|\b\d+(?:\.\d+)?f?\b|#include\b|\b[A-Za-z_]\w*\b/g;
const KEYS = new Set('break case const continue default do else for if return struct switch while'.split(' '));
const KINDS = new Set('action effect event float int itemproperty json location object sqlquery string talent vector void cassowary'.split(' '));
const NAMES = 8; // that are offered while one types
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

export class Script {
  /** does(tool, given, hand, next): one step in the module, next hears what the engine said */
  constructor(place, { does }) {
    Object.assign(this, { place, does, file: '', was: '', faults: [], known: new Map() });
    addEventListener('beforeunload', (event) => { if (this.open()) event.preventDefault(); });
    document.addEventListener('insert', ({ detail }) => { if (this.box?.isConnected) this.insert(detail); });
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
    bar.append(this.save, this.goes, this.help);
    this.box = element('textarea', undefined, { value: code, spellcheck: false, wrap: 'off', autocapitalize: 'off' });
    this.box.setAttribute('aria-label', `The code of ${this.name}. Esc, and then Tab, leaves it`);
    this.under = element('pre');
    this.lines = element('pre', undefined, { className: 'numbers' });
    for (const one of [this.under, this.lines]) one.setAttribute('aria-hidden', true);
    this.offer = element('div', undefined, { className: 'offer', hidden: true });
    this.sheet = element('div', undefined, { className: 'code' });
    const both = element('div', undefined, { className: 'both' });
    both.append(this.under, this.box, this.offer);
    this.sheet.append(this.lines, both);
    this.list = element('div', undefined, { className: 'faults', hidden: true });
    this.box.addEventListener('input', () => { this.draw(); this.names(); });
    this.box.addEventListener('keydown', (event) => this.typed(event));
    for (const when of ['keyup', 'click']) this.box.addEventListener(when, () => this.tell());
    this.box.addEventListener('blur', () => { this.offer.hidden = true; this.tab = false; });
    this.trial = new Trial(element('section'), () => this.box.focus());
    this.place.replaceChildren(bar, this.sheet, this.list, this.trial.place);
    this.place.scrollTop = 0;
  }

  draw() {
    const code = this.box.value, all = code.split('\n'), wrong = new Set(this.faults.map(([line]) => line));
    this.under.replaceChildren(...painted(code, this.known), '\n');
    this.lines.replaceChildren(...all.map((_, n) => element('span', `${n + 1}\n`, { className: wrong.has(n + 1) ? 'wrong' : '' })));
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

  /** Before something else is shown here */
  async leave() {
    if (this.open()) await this.write();
  }

  /** The mistakes in an answer: [[line, or 0 if it is in none of these, what is wrong, why that may be]] */
  told(said) {
    const out = [];
    for (const [, file, line, words, more] of said.matchAll(/^(\w+)\.nss\((\d+)\): (?:ERROR: )?(.+)((?:\n {2}.+)*)/gm)) {
      const cause = more.match(/^ {2}(?:Likely cause: )(.+)/m)?.[1] ?? '';
      const plain = words[0] + words.slice(1).toLowerCase();
      if (file === this.name) out.push([Number(line), plain, cause]);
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
