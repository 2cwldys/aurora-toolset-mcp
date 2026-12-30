// The menus above: all that a person does here by hand, where the menus of the Aurora toolset have it, and each with the name that it has there. So whoever comes from there finds it again, and whoever is
// new sees what there is. What can't be done just now stays in its place, gray, and says what is missing. The list of Ctrl+K finds all of it by a word, see commands.js
import { $, FAR, element, sign } from './small.js';
import { listed } from './files.js';
import { show } from './handover.js';
import { LETTERS, scaled } from './size.js';

const CHOOSE = 'First choose something, in the picture or in the list at the left';
const AREA = 'First an area has to be in the picture';
/** The kinds that are written and not put somewhere: [the heading of the tree, its sign, its name above, what it is for, its name in Aurora, the key there] */
export const BOOKS = [
  ['scripts', 'script', 'Scripts', 'What happens by itself, and when: a door that falls shut, a chest that bites, somebody who remembers you. Write one here, or begin with a few questions.', 'Tools > Script Editor', 'S'],
  ['talks', 'talk', 'Conversations', 'What people say, and what players may answer.', 'Tools > Conversation Editor', 'V'],
  ['quests', 'quest', 'Journal', 'What players read in their journal. A whole quest with its giver and its reward begins here, too.', 'Tools > Journal Editor', 'J'],
  ['factions', 'faction', 'Factions', 'Who is whose friend, and who is an enemy.', 'Tools > Faction Editor', 'F'],
  ['windows', 'window', 'Windows', 'Windows of your own that players see in the game: a notice, a list, a question.', '', '']];
const IN_AURORA = { creature: 'Wizards > Creature Wizard', item: 'Wizards > Item Wizard', placeable: 'Wizards > Placeable Wizard', door: 'Wizards > Door Wizard', merchant: 'Wizards > Merchant Wizard', waypoint: 'Wizards > Waypoint Wizard',
  sound: 'Wizards > Sound Wizard', trigger: 'Wizards > Trigger Wizard', encounter: 'Wizards > Encounter Wizard' };
const KEYS = { creature: 'Ctrl+Alt+C', item: 'Ctrl+Alt+I' };

/** What there is of one of BOOKS, and a new one above: so the editors of Aurora begin. node: its heading in the tree. go(key), added(): what the desk does then */
export function book(node, [, kind, title, about], { go, added }) {
  const fresh = element('button', undefined, { type: 'button', className: 'first fresh' });
  fresh.append(sign(kind), element('b', node.add));
  fresh.addEventListener('click', () => { $('ask').close(); added(); });
  const list = listed(node.below.map(({ key, title: name, said, code }) => [key, name, said || (code && code !== name ? code : '')]), ([key], _, drawn) => { if (!drawn) { $('ask').close(); go(key); } }, `Search in ${node.below.length} ${title.toLowerCase()}`, 'There are none yet.');
  show(title, [element('p', about, { className: 'word' }), fresh, ...list], [['Close', null]]);
  (list.length > 1 ? list[0] : fresh).focus();
}

/** [[a menu, [row, ...]], ...]. A row is a heading, or { words, key, aurora, run, not, now }: not says why it can't be done now, now whether it is the one that counts.
    on: what the desk does, by name, and can(name): "" or why not */
export function rows(on) {
  const by = (id, words, key, aurora = '', why = AREA) => { // a button of the page does it
    const its = $(id);
    return { words, key, aurora, run: () => its.click(), not: its.hidden || its.disabled || its.closest('[hidden]') ? why : '', ...(its.hasAttribute('aria-pressed') ? { now: its.getAttribute('aria-pressed') === 'true' } : {}) };
  };
  const file = (words, aurora = '', key = '') => ({ words, aurora, key, run: () => on.file(words) });
  const keys = (words, key, press, aurora, not) => ({ words, key, aurora, run: () => on.press(...press), not });
  const light = (name, words) => { const its = document.querySelector(`#tools [data-light=${name}]`); return { words, now: its.getAttribute('aria-pressed') === 'true', run: () => its.click(), not: on.area ? '' : AREA, aurora: name === 'work' ? 'Environment > Use Area Lighting' : '' }; };
  return [
    ['File', [file('Another module', 'File > New, File > Open, File > Close'), file('Save under another name', 'File > Save As'), file('How it was earlier'),
      'In and out', file('Bring in an .erf', 'File > Import'), file('Give away as an .erf', 'File > Export'), file('Pack it for players'), file('A folder for git'),
      'This program', ...(FAR ? [] : [file('On my phone')]), file('Options', 'Tools > Options'), { words: 'All of File, and what each is for', run: () => $('file').click() }]],
    ['Edit', [by('undo', 'Undo', 'Ctrl+Z', 'Edit > Undo', 'Nothing was done yet'), by('redo', 'Redo', 'Ctrl+Y', 'Edit > Redo', 'Nothing was taken back'),
      'What is chosen', keys('Cut', 'Ctrl+X', ['x', { ctrlKey: true }], 'Edit > Cut', on.chosen ? '' : CHOOSE), keys('Copy', 'Ctrl+C', ['c', { ctrlKey: true }], 'Edit > Copy', on.chosen ? '' : CHOOSE),
      keys('Paste', 'Ctrl+V', ['v', { ctrlKey: true }], 'Edit > Paste', on.kept ? '' : 'First copy something, or cut it out'), keys('Take away', 'Del', ['Delete'], 'Edit > Delete', on.chosen ? '' : CHOOSE),
      keys('Choose all that is in the area', 'Ctrl+A', ['a', { ctrlKey: true }], 'Edit > Select All', on.area ? '' : AREA),
      'Find and set', { words: 'Search in the module', key: '/', aurora: 'Edit > Find Instance', run: () => on.search() }, { words: 'Settings of the module', aurora: 'Edit > Module Properties', run: () => on.go('module') },
      { words: 'Settings of this area', aurora: 'Edit > Area Properties, Resize Area, Rotate Area', run: () => on.go(`area:${on.area}`), not: on.area ? '' : AREA }]],
    ['View', ['Light', light('work', 'Bright'), light('day', 'Day'), light('dusk', 'Dusk'), light('night', 'Night'),
      'The picture', by('near', 'Go to what is chosen', 'F', 'Focus on Object', CHOOSE), by('home', 'All of the area', 'Home'), by('layered', 'What the picture shows', '', 'View > Object Filters, Environment > Display Grid, Shadows, Fog, Render AABB Nodes'),
      by('roomy', 'Only the picture', 'H', 'View > Full Screen, Interface Panels'), { words: on.beside ? 'Only one area again' : 'Another area beside this one', run: () => on.besides(), not: on.many > 1 ? '' : 'There is only one area yet' },
      'At the left', { words: 'All that is in the module', key: 'P', aurora: 'View > Interface Panels > Module Contents', now: on.side === 'tree', run: () => on.shows('tree') },
      { words: 'The palettes', key: 'P', aurora: 'View > Interface Panels > Palette', now: on.side === 'palette', run: () => on.shows('palette') },
      'Letters and buttons', ...Object.keys(LETTERS).map((name) => ({ words: name[0].toUpperCase() + name.slice(1), now: on.letters === name, run: () => on.sized(name) }))]],
    ['Make', ['Write', { words: 'A new script', aurora: 'Tools > Script Editor > New', run: () => on.added('scripts') }, { words: 'A new conversation', aurora: 'Tools > Conversation Editor > New', run: () => on.added('talks') },
      { words: 'A new quest', key: 'Ctrl+Alt+P', aurora: 'Wizards > Plot Wizard, Journal Editor > Add', run: () => on.added('quests') }, { words: 'A new faction', aurora: 'Faction Editor > Add Faction', run: () => on.added('factions') },
      { words: 'A new window in the game', run: () => on.added('windows') },
      'From a few questions', { words: 'A new area', key: 'Ctrl+Alt+A', aurora: 'Wizards > Area Wizard', run: () => on.added('areas') },
      ...Object.entries(on.wizards).map(([kind, { title }]) => ({ words: title, key: KEYS[kind] ?? '', aurora: IN_AURORA[kind], run: () => on.own(kind) })),
      'Something else', { words: 'Something in your own words', run: () => on.words() }, { words: 'Where players begin', aurora: 'Palette > Paint Start Location', run: () => document.querySelector('#kit [data-kit=start]').click() }]],
    ['Tools', ['Open', ...BOOKS.map(([key, , title, , aurora, letter]) => ({ words: title === 'Windows' ? 'Windows in the game' : title, key: letter && `Ctrl+Alt+${letter}`, aurora, run: () => on.book(key) })),
      { words: 'Haks, and their order', aurora: 'Module Properties > Custom Content', run: () => on.haks() },
      'Look it over', by('check', 'Check', 'F9', '', ''), file('Compile all scripts', 'Build > Build Module'), file('What nobody uses'), file('Does it survive a save?'), file('Who works where')]],
    ['Play', ['Here in this window', by('plays', 'Walk about in it', '', 'Build > Test Module'), by('hears', 'Hear it', '', 'Environment > Play Ambient Sound, Play Ambient Music'),
      'In the game', ...(FAR ? [] : [file('Play it in the game', 'Build > Test Module')]), file('Play it with others'), by('hand', 'Hand over', '', '', '')]],
    ['Help', [{ words: 'How do I ...?', aurora: 'Help > Contents', run: () => document.querySelector('#bar > [data-find]').click() }, { words: 'All that you can do now', key: 'Ctrl+K', run: () => on.every() }, { words: 'Where everything is', run: () => on.where() },
      file('What you can make'), file('What was said')]],
  ];
}

export class Menus {
  /** its(): the rows as they are now. before(): what is done before anything of it */
  constructor(place, its, before) {
    Object.assign(this, { place, its, before, at: -1 });
    this.box = element('div', undefined, { id: 'drop', hidden: true, tabIndex: -1 });
    this.box.setAttribute('role', 'menu');
    document.body.append(this.box);
    place.addEventListener('keydown', (event) => this.typed(event));
    this.box.addEventListener('keydown', (event) => this.typed(event));
    addEventListener('pointerdown', ({ target }) => { if (this.at >= 0 && !target.closest('#drop, #menus')) this.shut(); }, true);
    for (const event of ['blur', 'sized']) addEventListener(event, () => this.shut());
  }

  /** The names above. They stay the same as long as the window is open */
  draw(names) {
    this.heads = names.map((name, n) => {
      const one = element('button', name, { type: 'button', tabIndex: n ? -1 : 0 });
      one.setAttribute('role', 'menuitem');
      one.setAttribute('aria-haspopup', 'menu');
      one.setAttribute('aria-expanded', false);
      one.addEventListener('click', () => (this.at === n ? this.shut() : this.open(n)));
      one.addEventListener('pointerenter', () => { if (this.at >= 0 && this.at !== n) this.open(n); });
      return one;
    });
    this.place.replaceChildren(...this.heads);
  }

  open(n) {
    if ($('ask').open) return;
    this.shut();
    const [name, those] = this.its()[n], head = this.heads[n];
    this.at = n;
    head.setAttribute('aria-expanded', true);
    this.box.setAttribute('aria-label', name);
    this.box.replaceChildren(...those.map((row) => (typeof row === 'string' ? element('h3', row) : this.row(row))));
    this.box.hidden = false;
    head.focus(); // so the keys go on from here
    const { left, bottom } = head.getBoundingClientRect(), wide = this.box.offsetWidth;
    Object.assign(this.box.style, { left: `${Math.max(6, Math.min(scaled(left), scaled(innerWidth) - wide - 6))}px`, top: `${scaled(bottom) + 5}px` });
  }

  row({ words, key = '', aurora = '', run, not = '', now }) {
    const one = element('button', undefined, { type: 'button', tabIndex: -1, title: [not && `${not}.`, aurora && `In the Aurora toolset: ${aurora}`].filter(Boolean).join('\n') });
    one.setAttribute('role', now === undefined ? 'menuitem' : 'menuitemradio');
    if (now !== undefined) one.setAttribute('aria-checked', now);
    if (not) one.setAttribute('aria-disabled', true);
    one.append(element('span', words), element('kbd', key));
    one.addEventListener('click', () => { if (not) return; this.shut(); this.before(); run(); });
    return one;
  }

  shut(back = false) {
    if (this.at < 0) return;
    const head = this.heads[this.at];
    this.at = -1;
    this.box.hidden = true;
    head.setAttribute('aria-expanded', false);
    if (back) head.focus();
  }

  typed(event) {
    const { key } = event, inside = this.box.contains(document.activeElement), all = [...this.box.querySelectorAll('button')], n = all.indexOf(document.activeElement);
    const here = inside || this.at >= 0 ? this.at : this.heads.indexOf(document.activeElement), beside = { ArrowRight: 1, ArrowLeft: -1 }[key];
    if (event.ctrlKey || event.altKey || event.metaKey) return;
    if (beside) {
      const to = (here + beside + this.heads.length) % this.heads.length, was = this.at >= 0;
      this.heads[to].focus();
      if (was) { this.open(to); if (inside) this.box.querySelector('button')?.focus(); }
    } else if (key === 'Escape' && this.at >= 0) this.shut(true);
    else if (key === 'Tab') { this.shut(true); return; } // on from its name above
    else if (!inside && key === 'ArrowDown') { if (this.at < 0) this.open(here); this.box.querySelector('button')?.focus(); }
    else if (inside && ['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(key)) all.at({ ArrowDown: (n + 1) % all.length, ArrowUp: n - 1, Home: 0, End: -1 }[key]).focus();
    else if (inside && /^\p{L}$/u.test(key)) [...all.slice(n + 1), ...all.slice(0, n + 1)].find((one) => one.innerText.toLowerCase().startsWith(key.toLowerCase()))?.focus();
    else if (['Enter', ' '].includes(key)) { event.stopPropagation(); return; } // the button does it
    else return;
    event.preventDefault();
    event.stopPropagation();
  }
}
