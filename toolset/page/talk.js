// A conversation in the middle, line by line, as a tree: what they say, and below each line what the player can answer. A line is called by its way from the top, such as 1.2, which is what the engine calls it,
// too (aurora_mcp/talkbook.py). It is added, moved, copied and taken away here, the settings of the chosen one stand at the right, and "Play it through" shows it as in the game
import { put } from '../view/colored.js';
import { filledIn } from './paint.js';
import { show } from './handover.js';
import { once } from './once.js';
import { $, element, notice, read, sign, TONGUES } from './small.js';
import { happened, question } from './try.js';

const above = (way) => way.split('.').slice(0, -1).join('.');
const other = (who) => (who === 'npc' ? 'player' : 'npc');
const MARKS = new Map(); // {file: {ways: those of its marked lines, rows: all its lines as they were then}}, as long as the window is open
const NOTES = { when: (one) => `when ${one}`, does: (one) => `runs ${one}`, quest: (one) => `journal: ${one}`, sound: (one) => `sound ${one}`, comment: () => 'note' };

/** Where marked lines are after a step: they keep to what is said there and below, for their way is another one as soon as something is put in before them. rows: {way, who, words, leads} */
export function followed(marks, before, after) {
  const said = ({ who, words, leads }) => JSON.stringify([who, words, leads]);
  const whole = (rows, { way }) => rows.filter((one) => one.way === way || one.way.startsWith(`${way}.`)).map((one) => one.way.slice(way.length) + said(one)).join('\n');
  const find = (one) => {
    for (const same of [(row) => whole(after, row) === whole(before, one), (row) => said(row) === said(one)]) {
      const all = after.filter((row) => row.who === one.who && same(row));
      if (all.length) return all.find(({ way }) => way === one.way) ?? all[0];
    }
    return before.length === after.length && after.find(({ way }) => way === one.way); // it has other words now
  };
  const now = new Set(marks.map((way) => before.find((one) => one.way === way)).filter(Boolean).map(find).filter(Boolean).map(({ way }) => way));
  return after.map(({ way }) => way).filter((way) => now.has(way));
}

export class Talk {
  /** go(key): something was chosen here. does(tool, given, hand, next): one step in the module, next(what was said) is the key that is chosen then. has(key): whether that is in the module */
  constructor(place, { go, does, has }) {
    Object.assign(this, { place, go, does, has, file: '', way: '', rows: [], held: null, playing: false, shut: new Set() });
    place.addEventListener('click', (event) => this.clicked(event));
    place.addEventListener('dblclick', (event) => { if (event.target.closest('.line')) this.write(); });
  }

  get name() { return this.file.replace(/\.dlg$/, ''); }
  key(way = this.way) { return way ? `line:${this.file}/${way}` : `talk:${this.file}`; }
  get marks() { return MARKS.get(this.file)?.ways ?? []; }
  at(way) { return this.rows.find((row) => row.way === way); }
  below(way) { return this.rows.filter((row) => row.way !== '' && above(row.way) === way); }
  /** Whether a line above it is folded, so that it isn't seen */
  hides(way) { for (let up = above(way); up; up = above(up)) if (this.shut.has(up)) return true; return false; }
  /** Those that have something below them */
  forks() { return this.rows.filter(({ way }) => this.below(way).length).map(({ way }) => way); }
  /** Whose lines stand below this one */
  whose(way) { return way ? other(this.at(way).who) : 'npc'; }

  /** Shows it with one line chosen -> the key of that, or of what is still there of the way to it */
  async show(file, way, anew = false) {
    if (this.file === file && !anew && (!way || this.at(way)) && this.place.querySelector('.talk, .play')) { this.choose(way); return this.key(); }
    const { rows } = await read('choices', `lines of ${file}`);
    if (this.file !== file) { this.held = null; this.playing = false; this.shut.clear(); }
    this.file = file;
    this.rows = rows.map(([way, who, words, speaker, leads, has]) => ({ way, who, words, speaker, leads, has }));
    if (MARKS.has(file)) { const { ways, rows: before } = MARKS.get(file); MARKS.set(file, { ways: followed(ways, before, this.rows), rows: this.rows }); }
    if (this.held && !this.at(this.held.way)) this.held = null;
    while (way && !this.at(way)) way = above(way);
    this.choose(way);
    return this.key();
  }

  choose(way) {
    this.way = way;
    for (let up = above(way ?? ''); up; up = above(up)) this.shut.delete(up); // what is chosen is seen
    if (this.playing) return;
    this.draw();
    this.place.querySelector('[aria-selected=true]')?.scrollIntoView({ block: 'nearest' });
  }

  // ---- how it looks --------------------------------------------------------------------------------
  draw() {
    const typed = this.asking && this.place.querySelector('.line.new input')?.value;
    const deep = new Map([['', 0]]), many = new Map();
    for (const { way } of this.rows) many.set(above(way), (many.get(above(way)) ?? 0) + 1);
    const lines = element('div', undefined, { className: 'talk' });
    lines.setAttribute('role', 'tree');
    lines.setAttribute('aria-label', `The lines of ${this.name}`);
    for (const row of this.rows) {
      const its = deep.get(above(row.way)); // one line after the other stands below each other, and only where there are several ways each has its own farther in
      deep.set(row.way, its + (many.get(above(row.way)) > 1 ? 1 : 0));
      if (!this.hides(row.way)) lines.append(this.line(row, its));
    }
    if (!this.rows.length) lines.append(element('p', 'Nobody says anything yet. "First line" begins it.', { className: 'none' }));
    this.deep = deep;
    this.place.replaceChildren(this.bar(), lines);
    if (typed && this.asking && (!this.asking.way || this.at(this.asking.way))) this.ask(this.asking.way, this.asking.beside, typed); else this.asking = null; // an agent was at work meanwhile, and what is half typed stays
  }

  line({ way, who, words, speaker, leads, has }, deep) {
    const row = element('div', undefined, { className: `line ${who}${leads ? ' leads' : ''}${this.held?.way === way ? ' held' : ''}` });
    row.dataset.way = way;
    row.style.setProperty('--deep-in', deep);
    row.setAttribute('role', 'treeitem');
    row.setAttribute('aria-selected', way === this.way);
    row.setAttribute('aria-level', way.split('.').length);
    const ends = !leads && !this.below(way).length;
    if (this.below(way).length) {
      const shut = this.shut.has(way), fold = element('button', undefined, { type: 'button', className: 'folds', title: shut ? 'Show what is below it (+)' : 'Fold what is below it (-)', tabIndex: -1 });
      fold.append(sign('fold', 'fold'));
      fold.dataset.fold = way;
      row.setAttribute('aria-expanded', !shut);
      row.append(fold);
    }
    row.append(element('i', way, this.marks.includes(way) ? { className: 'kept', title: 'Marked. F2 goes from mark to mark' } : {}), element('b', who === 'player' ? 'Player' : speaker || 'They'));
    row.append(words ? put(element('span'), words) : element('span', ends ? '(the talk ends)' : who === 'player' ? '(Continue)' : '(says nothing)', { className: 'silent' }));
    const notes = element('span', undefined, { className: 'notes' });
    if (leads) { const to = element('button', `goes on at ${leads}`, { type: 'button', title: 'Show me that line' }); to.dataset.to = leads; notes.append(to); }
    for (const [what, one] of Object.entries(has)) {
      const key = what === 'quest' ? `quest:${one.split(', entry ')[0]}` : `script:${one}.nss`;
      const note = element(['when', 'does', 'quest'].includes(what) && this.has(key) ? 'button' : 'em', NOTES[what](one), what === 'comment' ? { title: one } : {});
      if (note.tagName === 'BUTTON') { note.type = 'button'; note.dataset.key = key; note.title = 'Show it to me'; }
      notes.append(note);
    }
    if (this.shut.has(way)) { const many = this.rows.filter((one) => one.way.startsWith(`${way}.`)).length; notes.append(element('em', `${many} ${many === 1 ? 'line' : 'lines'} below`)); }
    if (notes.childNodes.length) row.append(notes);
    return row;
  }

  /** What one can do with the chosen line, in words */
  bar() {
    const bar = element('div', undefined, { className: 'acts' });
    bar.setAttribute('role', 'toolbar');
    bar.setAttribute('aria-label', 'With the chosen line');
    const line = this.at(this.way);
    const add = (words, title, run, off = false) => {
      const button = element('button', words, { type: 'button', title, disabled: off });
      button.addEventListener('click', run);
      bar.append(button);
    };
    if (!line) add('First line', 'What they say first (Insert)', () => this.ask(''));
    else {
      if (!line.leads) add(line.who === 'npc' ? 'Add an answer' : 'Add their reply', 'Below this line (Insert)', () => this.ask(this.way));
      add('Add one beside it', 'After this line (Shift+Insert)', () => this.ask(this.way, true));
      const [n, all] = [Number(this.way.split('.').at(-1)), this.below(above(this.way)).length];
      if (all > 1) {
        add('Up', 'Ctrl+Up', () => this.move('up'), n === 1);
        add('Down', 'Ctrl+Down', () => this.move('down'), n === all);
      }
      add('Copy', 'With all below it (Ctrl+C)', () => this.take());
      add('Take away', 'With all below it (Delete)', () => this.away());
    }
    if (line) add(this.marks.includes(this.way) ? 'Unmark' : 'Mark', 'To find it again (Ctrl+F2)', () => this.mark());
    if (this.marks.some((way) => way !== this.way)) add('Next mark', 'F2, and Shift+F2 for the one before', () => this.leap());
    if (this.held && this.home() !== null) {
      add('Paste', `Another one like ${this.held.way} (Ctrl+V)`, () => this.paste('Copy To'));
      if (this.home()) add('Paste as link', `It goes on at ${this.held.way} from here, too (Ctrl+Shift+V)`, () => this.paste('Leads To'));
      if (!`${this.home()}.`.startsWith(`${this.held.way}.`) && this.home() !== above(this.held.way)) add('Move it here', `${this.held.way}, with all below it (Ctrl+X, then Ctrl+V)`, () => this.paste('Move'));
    }
    const forks = this.forks();
    if (!line && this.rows.length) add('As a text', 'To proofread or translate it in another program, and read it in again', () => this.text());
    if (forks.length > 1) add(this.shut.size ? 'Unfold all' : 'Fold all', this.shut.size ? 'Show every line' : 'Only the first line of each branch', () => this.folds(this.shut.size ? [] : forks));
    add(line ? 'Play' : 'Play it through', 'As a player meets it', () => this.begin(line?.who === 'npc' ? this.way : line ? above(this.way) : ''), !this.rows.length);
    bar.lastChild.className = 'far'; // always at the right end, also where the row breaks before it: a button that jumps from line to line is hard to hit
    return bar;
  }

  // ---- as a text ------------------------------------------------------------------------------------
  /** All of it as a file that any program for texts opens, and such a file read in again: what is other in it is set in one step */
  async text() {
    const { file } = this, link = element('a', 'Write it out', { className: 'button' }), seen = element('pre', undefined, { className: 'asitis' });
    const tongue = element('select', undefined, { title: 'Translators get it in this language. What nobody has translated yet stands there in the first one' });
    tongue.setAttribute('aria-label', 'In which language');
    tongue.append(element('option', 'As it was written', { value: '' }), ...Object.keys(TONGUES).map((name) => element('option', `In ${name}`, { value: name })));
    const fill = async () => {
      const its = tongue.value, { text } = await read('choices', `page of ${file}${its && ` in ${its}`}`);
      if (tongue.value !== its) return; // another one was chosen meanwhile
      URL.revokeObjectURL(link.href);
      link.href = URL.createObjectURL(new Blob([`\ufeff${text.replace(/\n/g, '\r\n')}`], { type: 'text/plain' }));
      link.download = `${this.name}${its && ` ${its}`}.txt`;
      seen.textContent = text.slice(text.search(/^\[/m));
    };
    await fill();
    tongue.addEventListener('change', () => fill().catch((err) => notice(err.message, { bad: true })));
    const pick = element('input', undefined, { type: 'file', accept: '.txt,text/plain', hidden: true }), from = element('button', 'Read one in ...', { type: 'button' }), both = element('p', undefined, { className: 'textways' });
    pick.setAttribute('aria-label', 'The text to be read in');
    from.addEventListener('click', () => pick.click());
    pick.addEventListener('change', async () => {
      const words = await pick.files[0]?.text();
      if (words === undefined) return;
      $('ask').close();
      if (this.file === file) await this.step('', { [`Read In${tongue.value && ` (${tongue.value})`}`]: words }, 'read in from a text', (said) => { // it is told, for in a long talk nobody sees it
        const told = said.match(/\d+ lines? (?:is|are) .*|all words are as they were.*/)?.[0];
        if (told) notice(`${told[0].toUpperCase()}${told.slice(1)}`, { long: 12000 });
      });
    });
    both.append(tongue, link, from, pick);
    $('ask').addEventListener('close', () => URL.revokeObjectURL(link.href), { once: true });
    show(`${this.name} as a text`, [element('p', 'Each line of the talk stands in it behind its number. Change the words with any program, or give it to somebody who translates it. Then read it in again: only what is other changes, new numbers become new lines, and one Undo takes all of it back.'), both,
      seen], [['Close', null]]);
  }

  // ---- what one does --------------------------------------------------------------------------------
  clicked(event) {
    const button = event.target.closest('button');
    if (button?.dataset.fold) this.fold(button.dataset.fold);
    else if (button?.dataset.key) this.go(button.dataset.key);
    else if (button?.dataset.to) this.go(this.key(button.dataset.to));
    else if (!button && event.target.closest('.line')) this.go(this.key(event.target.closest('.line').dataset.way));
  }

  /** What is below a line goes out of sight, and comes back. If the chosen one goes with it, the line that is folded is chosen */
  fold(way, shut = !this.shut.has(way)) {
    if (shut) this.shut.add(way); else this.shut.delete(way);
    if (this.hides(this.way)) this.go(this.key(way)); else this.draw();
  }

  /** The chosen line is marked, or no longer */
  mark(way = this.way) {
    if (!way) return;
    const { marks, rows } = this;
    MARKS.set(this.file, { ways: rows.map((one) => one.way).filter((one) => (one === way) !== marks.includes(one)), rows });
    this.draw();
  }

  /** To the next marked line, or the one before, and around */
  leap(by = 1) {
    if (!this.marks.length) { notice('No line is marked. Ctrl+F2 marks the chosen one.', { long: 5000 }); return; }
    const all = this.rows.map(({ way }) => way), here = all.indexOf(this.way), where = this.marks.map((way) => all.indexOf(way));
    this.go(this.key(all[(by > 0 ? where.find((n) => n > here) : where.findLast((n) => n < here)) ?? where.at(by > 0 ? 0 : -1)]));
  }

  /** Exactly these are folded */
  folds(those) {
    this.shut = new Set(those);
    const top = this.way.split('.')[0];
    if (this.hides(this.way)) this.go(this.key(top)); else this.draw();
  }

  /** One step with a line. way: "" is the talk itself */
  step(way, values, hand, next) {
    return this.does('set_properties', { what: `conversation > ${this.name}${way ? ` > ${way}` : ''}`, values }, `${this.name}, ${hand}`, next);
  }

  /** A new line is typed where it will stand. Enter makes it, and it is chosen then, so that the next one can follow at once */
  ask(way, beside = false, typed = '') {
    this.asking = { way, beside };
    this.place.querySelector('.line.new')?.remove();
    const who = beside ? this.at(way).who : this.whose(way);
    const row = element('form', undefined, { className: `line new ${who}` });
    const box = element('input', undefined, { type: 'text', maxLength: 2000, autocomplete: 'off', value: typed, placeholder: who === 'npc' ? 'What they say' : 'What the player can answer' });
    row.append(element('b', who === 'player' ? 'Player' : 'They'), box, element('button', 'Add', { type: 'submit' }));
    const mine = [...this.place.querySelectorAll('.line')].filter((one) => !way || one.dataset.way === way || one.dataset.way.startsWith(`${way}.`)).at(-1); // it comes last below that line
    row.style.setProperty('--deep-in', this.deep.get(beside ? above(way) : way) ?? 0);
    if (mine) mine.after(row); else this.place.querySelector('.talk').replaceChildren(row);
    row.addEventListener('submit', (event) => {
      event.preventDefault();
      const words = box.value.trim();
      if (!words && who === 'npc') { box.focus(); return; } // an answer without words is "Continue"
      row.classList.add('busy');
      this.asking = null;
      this.step(way, { [beside ? 'Add After' : 'Add']: words }, beside || way ? `a line ${beside ? 'after' : 'below'} ${way}` : 'its first line', this.fresh).finally(() => row.remove());
    });
    box.addEventListener('keydown', (event) => { if (event.key === 'Escape') { this.asking = null; row.remove(); this.place.focus(); event.stopPropagation(); } });
    row.scrollIntoView({ block: 'nearest' });
    box.focus();
  }

  fresh = (said) => { const way = said.match(/(\d[\d.]*) is there/)?.[1] ?? said.match(/ is (\d[\d.]*) now/)?.[1]; return way ? this.key(way) : null; };

  move(where) {
    return this.step(this.way, { Move: where }, `line ${this.way} ${where}`, this.fresh);
  }

  away = once(() => {
    const all = this.below(above(this.way)).length, n = Number(this.way.split('.').at(-1));
    const next = n < all ? this.way : n > 1 ? [...above(this.way).split('.').filter(Boolean), n - 1].join('.') : above(this.way);
    return this.step(this.way, { Remove: true }, `line ${this.way} taken away`, () => this.key(next));
  });

  take(cut = false) {
    this.held = { way: this.way, who: this.at(this.way).who, cut };
    this.draw();
    notice(`Now choose the line ${this.held.who === 'npc' ? 'of the player after which they shall say it' : 'after which the player shall be able to say it'}, and ${cut ? 'press Ctrl+V' : 'paste it'}.`, { long: 6000 });
  }

  /** Below which line the held one can stand from here: below the chosen one, or beside it. null: nowhere */
  home() {
    const line = this.at(this.way);
    if (!line) return this.held.who === 'npc' ? '' : null;
    if (line.who === this.held.who) return above(this.way);
    return line.leads ? null : this.way;
  }

  async paste(how) {
    const [home, { way }] = [this.home(), this.held];
    if (home === null) return;
    if (how === 'Leads To') await this.step(home, { [how]: way }, `line ${home} leads to ${way}`);
    else await this.step(way, { [how]: home || 'top' }, how === 'Move' ? `line ${way} moved` : `line ${way} copied`, this.fresh);
    if (how === 'Move') { this.held = null; this.draw(); }
  }

  /** To the words of the chosen line, at the right */
  write() {
    document.querySelector('#right [data-label=Text]')?.focus();
  }

  /** -> whether the key was for a line */
  typed(event) {
    if (event.defaultPrevented) return false;
    if (this.playing) return this.answer(event.key);
    const rows = this.rows.filter(({ way }) => !this.hides(way)), n = rows.findIndex(({ way }) => way === this.way), line = rows[n];
    const choose = (row) => row && this.go(this.key(row.way));
    const name = `${event.ctrlKey ? 'Ctrl+' : ''}${event.shiftKey ? 'Shift+' : ''}${event.key.length === 1 ? event.key.toLowerCase() : event.key}`;
    const keys = { Insert: () => { if (!line?.leads) this.ask(this.way); }, ArrowDown: () => choose(rows[n + 1]), ArrowUp: () => choose(rows[n - 1]), ArrowLeft: () => choose(this.at(above(this.way))),
      ArrowRight: () => choose(this.below(this.way)[0]), F2: () => this.leap(), 'Shift+F2': () => this.leap(-1), 'Ctrl+F2': () => this.mark() };
    if (line && this.below(line.way).length) Object.assign(keys, { '-': () => this.fold(line.way, true), '+': () => this.fold(line.way, false) });
    if (line) Object.assign(keys, { 'Shift+Insert': () => this.ask(this.way, true), Enter: () => this.write(), Delete: () => this.away(), 'Ctrl+c': () => this.take(), 'Ctrl+x': () => this.take(true),
      'Ctrl+ArrowUp': () => { if (!this.way.endsWith('.1') && this.way !== '1') this.move('up'); }, 'Ctrl+ArrowDown': () => { if (this.below(above(this.way)).at(-1).way !== this.way) this.move('down'); } });
    if (this.held) Object.assign(keys, { 'Ctrl+v': () => this.paste(this.held.cut ? 'Move' : 'Copy To'), 'Ctrl+Shift+v': () => this.paste('Leads To') });
    keys[name]?.();
    return Boolean(keys[name]);
  }

  // ---- as a player meets it ---------------------------------------------------------------------------
  /** From a line on, with the scripts behind the lines: the engine plays them (libraries/gamescripts/talking.py). It gets there with the answers that stand above this line */
  async begin(way) {
    this.playing = true;
    this.gave = {};
    const steps = way.split('.');
    await this.perform(steps.map((_, n) => steps.slice(0, n + 1).join('.')).filter((one) => one && this.at(one)?.who === 'player'), way);
  }

  /** path: what the player has answered so far. wanted: the line at which it shall begin */
  async perform(path, wanted = '') {
    const turn = this.turn = (this.turn ?? 0) + 1;
    let now;
    try { now = await read('choices', `talk of ${this.file} ${JSON.stringify({ 'what if': this.gave, path: path.slice(-200) })}`); } catch { /* it is played by hand then */ }
    if (!this.playing || turn !== this.turn) return;
    if (!now?.by) { this.play(wanted); return; }
    this.path = now.path;
    const { says, open, lines, asked, wrong } = now, last = this.path.at(-1), said = last ? this.at(last)?.words || 'Continue' : '';
    if (says) this.now = says.way;
    const what = says ? [element('b', says.who || this.owner || now.by), put(element('p', undefined, { className: 'says' }), says.words || '...')] : [element('p', last ? 'The talk ends here.' : 'They say nothing: no first line has a condition that says yes.', { className: 'end' })];
    if (says?.sound) what.push(element('em', NOTES.sound(says.sound)));
    if (lines.length || wrong) what.push(happened(lines, wrong));
    if (wanted && ![says?.way, last].includes(wanted)) what.push(element('p', `As things are, the talk doesn't come to line ${wanted}.${asked.length ? ' Try another answer below.' : ''}`, { className: 'end' }));
    const can = open.filter((one) => one.shown), off = open.filter((one) => !one.shown), more = [];
    if (off.length) {
      const list = element('ul', undefined, { className: 'hidden' });
      list.append(element('b', 'The player does not see'), ...off.map((one) => put(element('li', undefined, { title: `Line ${one.way}` }), `${one.words || 'Continue'}`)));
      [...list.querySelectorAll('li')].forEach((row, n) => row.append(element('em', `${off[n].when} says no`)));
      more.push(list);
    }
    const late = open.find((one) => one.late);
    if (late) more.push(element('p', `Whether "${late.words || 'Continue'}" is seen depends on what this line does, and the game may ask ${late.when} before that is done.`, { className: 'end' }));
    if (asked.length) {
      const box = element('div', undefined, { className: 'asks' });
      box.append(element('b', 'What if?'), ...asked.map((one) => question(one, (value) => { this.gave[one.key] = value; this.perform(this.path, wanted); })));
      more.push(box);
    }
    const ends = says && !open.length;
    this.stage(said, what, can.length ? can.map((one) => ['', one, () => this.perform([...this.path, one.way])]) : ends || !says ? [['', { words: '(the talk ends)' }, () => this.stop()]] : [], more);
  }

  /** The same by hand, where the game's own list of functions isn't there. They say the first line whose condition is true, and whoever plays it says which one that is */
  play(way, said = '') {
    this.playing = true;
    const line = way && this.at(way);
    if (line?.who === 'npc') { this.scene(line, said); return; }
    const those = this.below(way), sure = those.findIndex(({ has }) => !has.when);
    const can = sure < 0 ? those : those.slice(0, sure + 1);
    if (!can.length) this.stage(said, [element('p', 'The talk ends here.', { className: 'end' })], []);
    else if (can.length === 1 && !can[0].has.when) this.scene(can[0], said);
    else this.stage(said, [element('p', 'What they say now depends on the scripts. Which one is it?')], [...can.map((one) => [one.has.when ? `When ${one.has.when} says yes` : 'When none of them does', one, () => this.scene(one, said)]),
      ...(sure < 0 ? [['When none of them does', { words: '' }, () => this.stage(said, [element('p', 'They say nothing, and the talk ends.', { className: 'end' })], [])]] : [])]);
  }

  scene(line, said) {
    const here = line.leads ? this.at(line.leads) : line;
    const answers = this.below(here.way), words = put(element('p', undefined, { className: 'says' }), here.words || '...');
    const what = [element('b', here.speaker || this.owner || 'They'), words, ...['does', 'quest', 'sound'].filter((one) => here.has[one]).map((one) => element('em', NOTES[one](here.has[one])))];
    this.now = here.way;
    const next = (one) => this.play(one.leads || one.way, one.words || 'Continue');
    this.stage(said, what, answers.length ? answers.map((one) => [one.has.when ? `only when ${one.has.when} says yes` : '', one, () => next(one)]) : [['', { words: '(the talk ends)' }, () => this.stop()]]);
  }

  /** said: what the player has just answered. choices: [[a word before it, the line, what a click does]] */
  stage(said, what, choices, more = []) {
    const box = element('div', undefined, { className: 'play' });
    if (said) box.append(put(element('p', undefined, { className: 'said' }), said));
    box.append(...what);
    const list = element('ol');
    this.answers = choices.map(([, , run]) => run);
    for (const [when, line, run] of choices) {
      const button = element('button', undefined, { type: 'button' });
      if (when) button.append(element('em', when));
      if (line.words || !when) button.append(put(element('span'), line.words || 'Continue'));
      button.addEventListener('click', run);
      const row = element('li');
      row.append(button);
      list.append(row);
    }
    box.append(list, ...more);
    const bar = element('div', undefined, { className: 'acts' });
    for (const [words, title, run] of [['Back to its lines', 'Esc', () => this.stop()], ['From the start', '', () => this.begin('')]]) {
      const button = element('button', words, { type: 'button', title });
      button.addEventListener('click', run);
      bar.append(button);
    }
    this.place.replaceChildren(bar, box);
    filledIn(box); // as somebody hears it: "Welcome, Mira!"
    this.place.scrollTop = 0;
  }

  answer(key) {
    if (key === 'Escape') this.stop();
    else if (/^[1-9]$/.test(key) && this.answers[key - 1]) this.answers[key - 1]();
    else return false;
    return true;
  }

  /** Back to its lines, at the one that was said last: that is the one to change, if something was wrong with it */
  stop() {
    this.playing = false;
    const now = this.now;
    this.now = '';
    if (now && this.at(now)) this.go(this.key(now)); else this.draw();
  }
}
