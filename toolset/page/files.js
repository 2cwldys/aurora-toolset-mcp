// The File window: the module under another name, how it was earlier, and .erf files in and out. Nothing is written before the last button of each
import { FAR, call, during, element, notice, read, sayings } from './small.js';
import { whoWorks } from './crew.js';
import { gallery } from './gallery.js';
import { folder } from './gitfolder.js';
import { together } from './together.js';
import { show } from './handover.js';
import { inTheGame } from './realgame.js';
import { onPhone } from './onphone.js';
import { copied as copies } from '../view/copied.js';
import { options } from './options.js';

const MOST = 150; // rows that are shown at once. The search finds the others
const lower = (words) => words[0].toLowerCase() + words.slice(1);
const note = (words) => element('p', words, { className: 'note' });

/** A list with a search above it. rows: [[value, name, more words]], picked(row, its button) */
export function listed(rows, picked, words, empty, most = MOST) {
  const box = element('div', undefined, { className: 'haks pick' });
  const find = element('input', undefined, { type: 'search', placeholder: words, autocomplete: 'off', spellcheck: false });
  find.setAttribute('aria-label', words);
  const draw = () => {
    const asked = find.value.trim().toLowerCase().split(/\s+/);
    const those = rows.filter((row) => asked.every((word) => `${row[1]} ${row[2]}`.toLowerCase().includes(word)));
    box.replaceChildren(...those.slice(0, most).flatMap((row, n) => {
      const one = element('button', undefined, { type: 'button' });
      one.dataset.value = row[0];
      const [more, ...below] = row[2].split('\n'), its = element('span', more);
      its.append(...below.map((line) => element('i', line)));
      one.append(element('b', row[1]), its);
      one.addEventListener('click', () => picked(row, one));
      picked(row, one, true);
      return row[3] && row[3] !== those[n - 1]?.[3] ? [element('h3', row[3]), one] : [one];
    }), ...(those.length > most ? [note(`And ${those.length - most} more. Type a part of the name.`)] : those.length ? [] : [note(rows.length ? 'Nothing is called so.' : empty)]));
  };
  find.addEventListener('input', draw);
  draw();
  return rows.length > 8 ? [find, box] : [box];
}

/** What is told in lines, once it is there */
function told(box, work, none) {
  box.replaceChildren(note('Looking ...'));
  return work.then(({ lines }) => { box.replaceChildren(...(lines.length ? lines : [none]).map((line) => element('p', line))); return true; }, (err) => { box.replaceChildren(element('p', err.message, { className: 'trouble' })); return false; });
}

export const WAYS = [
  ['Save under another name', 'All of it once more, as a module of its own'],
  ['How it was earlier', 'Look what has changed since, and go back'],
  ['Bring in an .erf', 'Areas, people, things and scripts that somebody packed'],
  ['Give away as an .erf', 'What you pick, with all that belongs to it'],
  ['Pack it for players', 'A folder and a .zip with all that the module needs, and a text for them'],
  ['Play it in the game', 'Neverwinter Nights starts with it, in a window of its own'],
  ['Play it with others', 'Friends on your server get your haks by themselves, or a server of its own on Linux'],
  ['On my phone', 'This same toolset on your phone, at home: scan a code, and it is there'],
  ['A folder for git', 'Every part of it as text: who has changed what, and several people on one module'],
  ['Who works where', 'Which area is whose for now, if several of you build on it'],
  ['Compile all scripts', 'As after a change in one that others take in'],
  ['What nobody uses', 'Scripts, talks, blueprints and areas that nothing else names'],
  ['Does it survive a save?', 'Every value is written anew in a copy, and compared'],
  ['What was said', 'Every message so far, if one was gone too soon'],
  ['Options', 'What the program does by itself, and when it asks'],
  ['What you can make', 'All of it in pictures, with the sentences that one says for it'],
  ['Another module', 'All modules of your game, and a new one']];

const ON_THE_COMPUTER = ['Play it in the game', 'On my phone']; // what a phone can't do from where it is

/** on: {name of the module, does(tool, given, hand), open(name), back(moment), modules(), go(key), renew(), all(), areas(), crewed(): who works where is another now}. at: one of WAYS that is wanted at once */
export function files(on, at = '') {
  const wrong = (err) => notice(err.message, { bad: true, long: 12000 });
  const home = () => files(on);
  const list = element('div', undefined, { className: 'ways' });
  const runs = [another, earlier, bring, give, pack, () => inTheGame(home), () => together(home, pack), () => onPhone(home), () => folder(on, home), () => whoWorks(on, home), compiled, idle, round, messages, () => options(home), () => gallery(home, on.wish), on.modules, on.all];
  if (at) { Promise.resolve(runs[WAYS.findIndex(([title]) => title === at)]()).catch(wrong); return; }
  for (const [n, [title, words]] of [...WAYS, ['All that you can do now', 'In one list, to be found by a word (Ctrl+K)']].entries()) {
    if (FAR && ON_THE_COMPUTER.includes(title)) continue;
    const run = runs[n];
    const one = element('button', undefined, { type: 'button' });
    one.append(element('b', title), element('span', words));
    one.addEventListener('click', () => { document.getElementById('ask').close(); Promise.resolve(run()).catch(wrong); });
    list.append(one);
  }
  show(on.name, [element('p', 'Each step that you do is saved at once, so there is nothing to save by hand.', { className: 'word' }), list], [['Close', null]]);

  function asked(title, parts, label, value, does, words) {
    const field = element('label', label), input = element('input', undefined, { value, maxLength: 32, autocomplete: 'off', spellcheck: false });
    field.className = 'named';
    field.append(input);
    const go = () => { const name = input.value.trim(); if (name) does(name).catch(wrong); };
    show(title, [...parts, field], [['Back', home], [words, go, true]]);
    input.addEventListener('keydown', (event) => { if (event.key === 'Enter') { event.preventDefault(); document.querySelector('#ask .answers .first').click(); } });
    input.select();
  }

  function another() {
    asked('Save under another name', [element('p', `${on.name} stays as it is. You go on in the new one.`)], 'Its name', `${on.name} 2`.slice(-32), async (name) => {
      await during(`Writing ${name}`, call('save_module', { name }, { hand: `Saved under the name ${name}` }));
      await on.open(name);
      notice(`You are in ${name} now. ${on.name} is as it was.`, { long: 7000 });
    }, 'Save it');
  }

  /** The module with its haks, texts and music, each in the folder where a player's game looks for it, see aurora_mcp/release.py */
  async function pack() {
    const { rows } = await during('Looking what it needs', read('choices', 'haks'));
    const without = new Set(rows.filter(([, size]) => size === null).map(([name]) => name));
    const line = (words, one) => { const label = element('label', words, { className: 'named' }); label.append(one); return label; };
    const version = element('input', undefined, { maxLength: 20, autocomplete: 'off', spellcheck: false, placeholder: '1.0, and one more each time' });
    const about = element('textarea', undefined, { rows: 4, maxLength: 4000, placeholder: 'What it is about, for how many players and which level. Empty: the description of the module' });
    const ticks = rows.filter(([name]) => !without.has(name)).map(([name, size]) => {
      const label = element('label', undefined, { className: 'takes' }), box = element('input', undefined, { type: 'checkbox', checked: true });
      box.addEventListener('change', () => (box.checked ? without.delete(name) : without.add(name)));
      label.append(box, element('span', `${name}.hak, ${size < 0.1 ? 'less than 0.1' : size} MB`));
      return label;
    });
    show('Pack it for players', [element('p', 'Players unzip it into their Neverwinter Nights folder, and all is where it belongs.'), line('Version', version), line('For the players', about),
      ...(ticks.length ? [element('p', 'These haks go with it. Take the tick away from what players get elsewhere, such as the CEP: the text tells them that they need it.'), ...ticks] : [])],
    [['Back', home], ['Pack it', () => written(version.value.trim(), about.value.trim(), [...without].filter((name) => rows.find(([one, size]) => one === name && size !== null))).catch(wrong), true]]);
  }

  async function written(version, about, away) {
    const said = await during('Packing it', call('make_release', { version, about, leave_out: away }));
    const [first, holds, ...rest] = said.split('\n'), whole = first.startsWith('Ready');
    const others = /^Not made with this tool: ([^.]+)\./m.exec(said)?.[1];
    const box = element('div', undefined, { className: 'packed' });
    box.append(...[element('p', first.replace(/^[A-Z][A-Za-z ]+: /, ''), { className: 'word' }),
      ...rest.filter((line) => /^MISSING OR BROKEN|^Note:/.test(line)).map((line) => element('p', line.replace(/^MISSING OR BROKEN: /, 'Missing or broken: ').replace(/^Note: /, ''))),
      others ? element('p', `Somebody else made ${others}? Then ask them whether you may pass it on, or pack it again without it.`) : null,
      ...rest.filter((line) => line.startsWith('From other modules')).map((line) => element('p', line)),
      note(holds), note('Try it once as a player would: in a game folder that has none of your haks.')].filter(Boolean));
    show(whole ? 'It is packed' : 'It is packed, but something is missing', [box], [['Back', home], ['Good', null, true]]);
  }

  /** Every script goes through the compiler. Those that it doesn't understand stand there with what is wrong, and a click goes to them */
  async function compiled() {
    const said = await during('Compiling', call('compile_script', { name: '*' }, { hand: 'All scripts compiled' }));
    const [first, ...rest] = said.split('\n');
    const box = element('div', undefined, { className: 'haks pick' });
    for (const [, name, line, words] of said.matchAll(/^(\w+)\.nss\((\d+)\): (?:ERROR: )?(.+)$/gm)) {
      const one = element('button', undefined, { type: 'button' });
      one.append(element('b', name), element('span', `Line ${line}: ${words[0]}${words.slice(1).toLowerCase()}`));
      one.addEventListener('click', () => { document.getElementById('ask').close(); on.go(`script:${name}.nss`); });
      box.append(one);
    }
    const [good, all] = first.match(/\d+/g) ?? [];
    show('Compile all scripts', [element('p', box.childNodes.length ? `${good} of ${all} are in order. These are not. A click opens one:` : `All ${all} are in order.`, { className: 'word' }), box.childNodes.length ? box : null,
      ...rest.filter((line) => /^(?:Other than|None is|Without)/.test(line)).map(note)], [['Back', home], ['Good', null, true]]);
    await on.renew();
  }

  /** A click goes there, and there it can be taken away. Nothing goes by itself: a script of a server or a hak may still use it */
  async function idle() {
    const { rows } = await during('Looking who uses what', read('choices', 'unused'));
    const go = ([key], _, drawn) => { if (!drawn) { document.getElementById('ask').close(); on.go(key); } };
    show('What nobody uses', [element('p', rows.length ? `${rows.length === 1 ? 'One thing' : `${rows.length} things`} that nothing else in this module names. A click goes there, and Delete takes it away.` : 'Everything here is used by something else.', { className: 'word' }),
      ...(rows.length ? listed(rows, go, 'Search in them', '') : []), rows.length ? note('A name that a script puts together, or that a hak or a server uses, can\'t be known here.') : null], [['Back', home], ['Close', null]]);
  }

  /** The messages at the lower edge go after some seconds. Here all of them stay */
  function messages() {
    const rows = sayings.map(([when, words, bad], n) => [n, words, `${when.toTimeString().slice(0, 5)}${bad ? ', it went wrong' : ''}`]);
    const copied = ([, words], one, drawn) => { if (drawn) one.title = 'A click copies it'; else copies(words).then(() => { one.lastChild.textContent = 'copied'; }, () => {}); };
    show('What was said', [...listed(rows, copied, 'Search in it', 'Nothing yet. What the program says stands at the lower edge for some seconds, and then here.')], [['Back', home], ['Close', null]]);
  }

  /** A copy is taken apart, written anew and compared with the module. What didn't come through would get lost with the first change of that thing */
  async function round() {
    const { fine, files: many, older, said, lines } = await during('Writing a copy of all of it anew', read('choices', 'round trip'));
    const all = many.toLocaleString('en');
    show('Does it survive a save?', [element('p', fine ? `Yes. All ${all} files of this module were written anew in a copy, and nothing in them was lost or changed.` : said, { className: 'word' }),
      older ? element('p', `${older.toLocaleString('en')} places in it are written as older toolsets did it. They get the form of today as soon as something changes there. Aurora does the same, and nobody sees a difference.`) : null,
      ...lines.map((line) => element('p', line)), note(fine ? 'Your module was only read.' : 'Your module was only read, and nothing in it has changed. Before you change one of these things, keep a copy of the module.')], [['Back', home], ['Good', null, true]]);
  }

  async function earlier() {
    const { rows } = await during('Looking for earlier states', read('choices', 'earlier'));
    let moment = null;
    const since = element('div', undefined, { className: 'since' });
    const spoken = (stamp) => { const then = new Date(stamp.replace(' ', 'T')); return `${then.toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' })}, ${stamp.slice(11, 16)}`; };
    const picked = (row, one, drawn) => {
      if (!drawn) {
        [moment] = row;
        for (const other of document.querySelectorAll('#ask .pick button')) other.setAttribute('aria-pressed', other === one);
        const its = moment;
        const back = document.querySelector('#ask .answers .first');
        back.disabled = true;
        told(since, read('choices', `since ${moment}`), 'Nothing has changed since then.').then((good) => { if (its === moment) back.disabled = !good; });
      } else one.setAttribute('aria-pressed', row[0] === moment);
    };
    show('How it was earlier', [element('p', 'A state is kept each time you open the module, and every few minutes while you work. A click says what has changed since.'),
      ...listed(rows.map(([stamp, ago, size]) => [stamp, spoken(stamp), `${ago.startsWith('0 ') ? 'just now' : ago}, ${size} MB`]), picked, 'Find a day', 'There is none yet.'), since], [['Back', home], ['Go back to that', () => on.back(moment).catch(wrong), true]]);
    document.querySelector('#ask .answers .first').disabled = true;
    since.append(note('How it is now is kept as well, so you can come back.'));
  }

  async function bring() {
    const { rows, folder } = await during('Looking for .erf files', read('choices', 'packs'));
    let pack = null;
    const holds = element('div', undefined, { className: 'since' });
    const picked = (row, one, drawn) => {
      if (drawn) { one.setAttribute('aria-pressed', row[0] === pack); return; }
      [pack] = row;
      const its = pack, take = document.querySelector('#ask .answers .first');
      for (const other of document.querySelectorAll('#ask .pick button')) other.setAttribute('aria-pressed', other === one);
      take.disabled = true;
      told(holds, read('choices', `inside ${pack}`), 'Nothing that a module could take.').then((good) => { if (its === pack) take.disabled = !good; });
    };
    show('Bring in an .erf', [element('p', 'All that is in it comes into this module. Nothing of yours is replaced: what has the same name gets a free one. Undo takes it out again.'),
      ...listed(rows.map(([name, size]) => [name, name, size < 0.1 ? 'less than 0.1 MB' : `${size} MB`]), picked, 'Find an .erf', `There is none in ${folder} yet.`), holds, note(`A new one? Put it into ${folder} and open this window again.`)],
    [['Back', home], ['Bring it in', () => on.does('install_custom_content', { source: `${pack}.erf`, into_module: true }, `${pack}.erf came in`), true]]);
    document.querySelector('#ask .answers .first').disabled = true;
  }

  async function give() {
    const { rows } = await during('Looking what there is', read('choices', 'parts'));
    const mine = new Set();
    const count = note('Nothing is picked yet.');
    const picked = (row, one, drawn) => {
      if (!drawn) { if (!mine.delete(row[0])) mine.add(row[0]); }
      one.setAttribute('aria-pressed', mine.has(row[0]));
      count.textContent = mine.size ? `${mine.size} picked. All of this module that belongs to ${mine.size > 1 ? 'them' : 'it'} comes along: who stands there, what they carry, their talks and scripts.` : 'Nothing is picked yet.';
      const next = document.querySelector('#ask .answers .first');
      if (next && !drawn) next.disabled = !mine.size;
    };
    show('Give away as an .erf', [element('p', 'Other modules can take such a file, here and in every toolset. Click on all that it shall hold.'),
      ...listed(rows, picked, 'Find an area, somebody, something', 'This module has nothing yet.'), count], [['Back', home], ['Go on', () => {
      const first = rows.find(([file]) => mine.has(file))[1];
      asked('Give away as an .erf', [element('p', count.textContent)], 'The name of the file', lower(first).replace(/[^\w-]+/g, '_').slice(0, 32), async (name) => {
        const said = await during(`Writing ${name}.erf`, call('make_hak', { hak: `${name}.erf`, files: [...mine] }));
        const [, path, about] = /^Made (.+?\.erf) (with .+?)\.(?: |$)/s.exec(said) ?? [null, '', ''];
        show('It is written', [element('p', path || said, { className: 'word' }), about ? element('p', `It is one file, ${about}.`) : null, ...(/needs these haks[^:]*: ([^.]+)/.exec(said) ? [element('p', `Whoever takes it needs these haks, too: ${/needs these haks[^:]*: ([^.]+)/.exec(said)[1]}.`)] : [])], [['Good', null, true]]);
      }, 'Write it');
    }, true]]);
    document.querySelector('#ask .answers .first').disabled = true;
  }
}
