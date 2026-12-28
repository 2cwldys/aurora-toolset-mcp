// The haks of the module: which it has, which of them wins, and what else lies in the game's hak folder. Nothing is written before "Take these"
import { element, notice, read } from './small.js';
import { show } from './handover.js';
import { allFiles } from './allfiles.js';

const MOST = 120; // rows of the folder that are shown at once. The search finds the others

const megabytes = (size) => (size === null ? '' : size < 0.1 ? 'less than 0.1 MB' : `${size < 10 ? size : Math.round(size)} MB`);

/** does(tool, given, hand): one step in the module -> whether it was done. tables: what shows the tables of the game. own: what looks into a hak and makes one. again(their names): all that they hold is read anew */
export async function haks(does, tables, own, again) {
  const { rows, others, folder, tlk, tlks } = await read('choices', 'haks');
  const known = new Map([...rows.map((row) => [row[0], row]), ...others.map(([name, size]) => [name, [name, size, '', []]])]);
  let mine = rows.map(([name]) => name);
  const [list, rest] = ['mine', 'rest'].map((className) => element('div', undefined, { className: `haks ${className}` }));
  const find = element('input', undefined, { type: 'search', placeholder: 'Find a hak', autocomplete: 'off', spellcheck: false });
  find.setAttribute('aria-label', 'Find a hak in your folder');
  const words = element('select'), label = element('label', 'Its own texts, a .tlk file: ');
  words.append(element('option', 'none', { value: '' }), ...[...new Set([...tlks, ...(tlk ? [tlk] : [])])].map((name) => element('option', `${name}.tlk`, { value: name })));
  words.value = tlks.find((name) => name.toLowerCase() === tlk.toLowerCase()) ?? tlk;
  label.append(words);

  const small = (sign, title, run, off = false) => { const one = element('button', sign, { type: 'button', title, disabled: off }); one.setAttribute('aria-label', title); one.addEventListener('click', run); return one; };
  const into = (run) => { document.getElementById('ask').close(); run().catch((err) => notice(err.message, { bad: true, long: 12000 })); };
  const move = (n, by) => { [mine[n], mine[n + by]] = [mine[n + by], mine[n]]; draw(); };
  const row = (name, said, ...buttons) => {
    const one = element('div'), about = element('p');
    one.dataset.hak = name;
    about.append(element('b', name), element('span', said));
    one.append(about, ...buttons);
    return one;
  };
  function draw() {
    list.replaceChildren(...mine.map((name, n) => {
      const [, size, said, areas] = known.get(name), needed = areas.length ? `. ${areas.slice(0, 3).join(', ')}${areas.length > 3 ? ' and others' : ''} ${areas.length > 1 ? 'stand' : 'stands'} on its ground` : '';
      return row(name, [megabytes(size), said].filter(Boolean).join(' \u00b7 ') + needed, small('Look', `What lies in ${name}`, () => into(() => own.look(name)), size === null), small('\u2191', `${name} further up: it wins over those below it`, () => move(n, -1), !n), small('\u2193', `${name} further down`, () => move(n, 1), n === mine.length - 1),
        small('\u00d7', needed ? `${name} can't go while an area stands on its ground` : `Without ${name}`, () => { mine = mine.filter((one) => one !== name); draw(); }, Boolean(needed)));
    }), ...(mine.length ? [] : [element('p', 'None yet. This module only uses what the game has.', { className: 'note' })]));
    const asked = find.value.trim().toLowerCase(), those = [...known.keys()].filter((name) => !mine.includes(name) && name.toLowerCase().includes(asked));
    rest.replaceChildren(...those.slice(0, MOST).map((name) => row(name, megabytes(known.get(name)[1]), small('Add', `${name} into the module, above the others`, () => { mine = [name, ...mine]; draw(); }))),
      ...(those.length > MOST ? [element('p', `And ${those.length - MOST} more. Type a part of the name.`, { className: 'note' })] : those.length ? [] : [element('p', asked ? 'No hak in your folder is called so.' : 'There is no other hak in your folder.', { className: 'note' })]));
  }
  find.addEventListener('input', draw);
  draw();
  const take = () => {
    const values = {};
    if (mine.join() !== rows.map(([name]) => name).join()) values.Haks = mine.join(', ');
    if (words.value.toLowerCase() !== tlk.toLowerCase()) values['Custom Tlk File'] = words.value;
    if (Object.keys(values).length) does('set_properties', { what: 'module', values }, `Haks: ${mine.join(', ') || 'none'}`);
  };
  show('Haks of this module', [element('p', 'A hak brings new looks, creatures, things, sounds or whole tilesets. If two have the same file, the upper one wins.', { className: 'word' }), list, label,
    element('h3', 'In your hak folder'), find, rest, element('p', `One from somebody else? Put its .hak file into ${folder} and open this window again. If a .tlk came with it, that belongs into the folder tlk beside it. After you have put a newer file over an old one: "Read again".`, { className: 'note' })], [['New hak', () => own.fresh().catch((err) => notice(err.message, { bad: true, long: 12000 }))], ['All files', () => allFiles(tables.go, tables.back).catch((err) => notice(err.message, { bad: true, long: 12000 }))], ['Tables', () => tables.pick().catch((err) => notice(err.message, { bad: true, long: 12000 }))], ['Tilesets', () => tables.sets().catch((err) => notice(err.message, { bad: true, long: 12000 }))], ['Read again', () => again(rows.map(([name]) => name).join(', '))], ['Cancel', null], ['Take these', take, true]]);
}
