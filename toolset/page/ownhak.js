// What lies in a hak, and what a person puts into one of their own or takes out again. Files come from this computer, dropped here or chosen, or out of another hak. make_hak writes them and keeps the hak as it was
// (aurora_mcp/hakbox.py). A hak of somebody else is only looked into
import { $, element, during, notice, put, read } from './small.js';
import { show } from './handover.js';

const MOST = 200; // rows of a list that are shown at once. The search finds the others
const NAMED = /^\w{1,16}\.[a-z0-9]{2,3}$/i; // as the game takes a file
const HAK = /^\w{1,16}$/; // and a hak: whoever hears it only after all files were sent has to bring them again
const BOXES = { hak: 'is a hak itself: put it into your hak folder, and add it in the list of haks', erf: 'comes in with File, Bring in an .erf', mod: 'is a whole module', zip: 'is packed: unpack it first', rar: 'is packed: unpack it first', '7z': 'is packed: unpack it first' };
const note = (words) => element('p', words, { className: 'note' });
const files = (many) => (many === 1 ? '1 file' : `${many} files`);

for (const one of ['dragover', 'drop']) addEventListener(one, (event) => { if (event.dataTransfer?.types.includes('Files')) event.preventDefault(); }); // beside its place a file would open here instead of the toolset

/** Why a file can't go into a hak, or nothing. endings: those that the game takes. One Thumbs.db in a folder would hold up all the others */
const fault = (name, endings) => {
  const ending = name.split('.').at(-1).toLowerCase();
  return BOXES[ending] ?? (!NAMED.test(name) ? 'has a name that the game can\'t read: up to 16 letters, digits and underscores, and an ending' : endings.includes(ending) ? '' : `is nothing for the game: it takes no .${ending}`);
};

/** All files of what was dropped, those in its folders, too */
async function dropped(items) {
  const out = [];
  const into = async (entry) => {
    if (entry?.isFile) out.push(await new Promise((good, bad) => { entry.file(good, bad); }));
    if (!entry?.isDirectory) return;
    const reader = entry.createReader(); // it gives a hundred at a time
    for (let some = [0]; some.length;) { some = await new Promise((good, bad) => { reader.readEntries(good, bad); }); for (const one of some) await into(one); }
  };
  const those = [...items].filter((one) => one.kind === 'file').map((one) => [one.webkitGetAsEntry(), one.getAsFile()]); // both at once: after the first wait the browser has forgotten them
  for (const [entry, file] of those) { if (entry) await into(entry); else if (file) out.push(file); }
  return out;
}

export class OwnHak {
  /** does(tool, given, hand): one step -> whether it was done. go(key): shows that. back(): the window with the haks */
  constructor({ go, does, back }) { Object.assign(this, { go, does, back }); }

  /** What lies in one. A table opens with a click, if it is the one that counts. What is ticked is taken out, or copied into a hak of one's own */
  async look(hak) {
    const its = await during(`Looking into ${hak}`, read('choices', `hak ${hak}`)), { rows, many, ours, there, size } = its;
    const lost = ([, , said]) => said.startsWith("doesn't count"), both = rows.filter(lost).length, ticked = new Set();
    const box = element('div', undefined, { className: 'haks pick long held' }), bar = element('div', undefined, { className: 'acts' });
    const find = element('input', undefined, { type: 'search', placeholder: 'Find a file', autocomplete: 'off', spellcheck: false });
    find.setAttribute('aria-label', 'Find a file');
    const button = (words, title, run) => { const one = element('button', words, { type: 'button', title }); one.addEventListener('click', () => { $('ask').close(); run().catch((err) => notice(err.message, { bad: true, long: 12000 })); }); return one; };
    const [out, copy] = [button('', 'They are gone from this hak. A copy of it as it is now stays among the backups', () => this.out(hak, [...ticked])),
      button('', 'This hak stays as it is', () => this.copy(hak, [...ticked], its))];
    const told = () => {
      for (const [one, words] of [[out, 'Take out'], [copy, 'Copy into a hak of my own']]) { one.textContent = ticked.size ? `${words}: ${files(ticked.size)}` : words; one.disabled = !ticked.size; }
    };
    const draw = () => {
      const asked = find.value.toLowerCase().split(/\s+/).filter(Boolean), those = rows.filter((row) => asked.every((part) => row.join(' ').toLowerCase().includes(part)));
      box.replaceChildren(...those.slice(0, MOST).map((row) => {
        const [file, kind, said] = row, goes = file.endsWith('.2da') && there && !lost(row), line = element('div'), one = element('button', undefined, { type: 'button', disabled: !goes });
        const tick = element('input', undefined, { type: 'checkbox', checked: ticked.has(file) });
        tick.setAttribute('aria-label', `Take ${file}`);
        tick.addEventListener('change', () => { if (tick.checked) ticked.add(file); else ticked.delete(file); told(); });
        one.dataset.value = file;
        one.append(element('b', file), element('span', [kind, said].filter(Boolean).join(' \u00b7 ')));
        if (goes) one.addEventListener('click', () => { $('ask').close(); this.go(`table:${file.slice(0, -4)}`); });
        line.append(tick, one);
        return line;
      }), ...(those.length > MOST ? [note(`And ${those.length - MOST} more. Type a part of the name.`)] : those.length ? [] : [note(rows.length ? 'Nothing is called so.' : 'It is empty.')]));
    };
    find.addEventListener('input', draw);
    draw();
    told();
    bar.append(find, ...(ours ? [button('Put files in', 'From this computer', () => this.bring(hak, rows.map(([file]) => file), its.endings)), out] : []), copy,
      ...(ours && its.text ? [button(`Make ${its.text === 1 ? '1 model' : `${its.text} models`} ready`, 'They are text now, and the game works out the rest each time it loads one. Ready (compiled) they load sooner. The hak as it is now stays among the backups', () => this.ready(hak, its.text))] : []));
    show(hak, [element('p', `${files(many)}, ${size < 0.1 ? 'less than 0.1' : size} MB, made ${ours ? 'here' : 'by somebody else'}.${both ? ` ${both} of them ${both === 1 ? "doesn't" : "don't"} count, for a hak above has the same.` : ''}`, { className: 'word' }), bar, box],
      [['Back', this.back], ['Close', null]]);
    $('ask').classList.add('broad');
    find.focus();
  }

  /** A new one. It needs a file, for an empty hak brings nothing */
  async fresh() {
    const { into, endings } = await read('choices', 'own hak');
    await this.bring('', [], endings, into);
  }

  /** Files of this computer go into it. hak: '' for a new one, whose name is asked for. held: what is in it already */
  async bring(hak, held, endings, name = '') {
    const chosen = new Map(), twice = new Set(), input = element('input', undefined, { type: 'file', multiple: true, hidden: true }), named = element('input', undefined, { value: name, maxLength: 16, autocomplete: 'off', spellcheck: false });
    const place = element('div', undefined, { className: 'drop' }), list = element('div', undefined, { className: 'haks' }), pick = element('button', 'Choose files', { type: 'button' }), label = element('label', 'Its name', { className: 'named' });
    const good = () => [...chosen.values()].filter((file) => !fault(file.name, endings));
    const draw = () => {
      list.hidden = !chosen.size;
      list.replaceChildren(...[...chosen].slice(0, MOST).map(([key, file]) => {
        const row = element('div'), about = element('p'), why = fault(file.name, endings), away = element('button', '\u00d7', { type: 'button', title: `Without ${file.name}` });
        about.append(element('b', file.name), element('span', why ? `${why}. It stays out` : [twice.has(key) ? 'two of them are called so, and the last one goes in' : '', held.includes(key) ? 'instead of the one that is in it' : ''].filter(Boolean).join(', '), { className: why ? 'broken' : '' }));
        away.setAttribute('aria-label', away.title);
        away.addEventListener('click', () => { chosen.delete(key); twice.delete(key); draw(); });
        row.append(about, away);
        return row;
      }), ...(chosen.size > MOST ? [note(`And ${chosen.size - MOST} more.`)] : []));
      const go = document.querySelector('#ask .answers .first');
      go.disabled = !good().length || !hak && !HAK.test(named.value.trim());
      go.textContent = good().length ? `Put ${files(good().length)} in` : 'Put them in';
    };
    const take = (some) => { for (const file of some) { const key = file.name.toLowerCase(), was = chosen.get(key); if (was && (was.size !== file.size || was.lastModified !== file.lastModified)) twice.add(key); chosen.set(key, file); } draw(); };
    pick.addEventListener('click', () => input.click());
    input.addEventListener('change', () => { take(input.files); input.value = ''; });
    named.addEventListener('input', draw);
    place.addEventListener('dragover', () => place.classList.add('over'));
    place.addEventListener('dragleave', () => place.classList.remove('over'));
    place.addEventListener('drop', async (event) => { place.classList.remove('over'); const all = [...event.dataTransfer.files]; take(await dropped(event.dataTransfer.items).catch(() => all)); });
    place.append(element('p', 'Drop files or a whole folder here: models, pictures, sounds, tables, scripts.'), pick, input);
    label.append(named);
    show(hak ? `Into ${hak}` : 'A hak of your own', [element('p', hak ? 'What is called like a file in it takes its place.' : 'It holds what you or others made for the game. This module gets it above the others, and whoever plays the module needs it, too.', { className: 'word' }),
      ...(hak ? [] : [label]), place, list, note('Did somebody else make them? Then ask whether you may pass them on.')],
    [['Back', hak ? () => this.look(hak) : this.back], ['Put them in', () => this.sent(hak || named.value.trim(), good(), !hak).catch((err) => notice(err.message, { bad: true, long: 12000 })), true]]);
    draw();
  }

  async sent(hak, those, fresh) {
    const pile = Math.random().toString(36).slice(2, 12).padEnd(10, '0');
    let folder = '';
    await during(`Reading ${files(those.length)}`, (async () => { for (const file of those) ({ folder } = await put(pile, file)); })());
    await this.write(hak, { files: [folder] }, `${files(those.length)} into ${hak}`, fresh);
  }

  /** The models that are text become what the game itself has: compiled ones */
  async ready(hak, many) { await this.write(hak, { files: ['compiled'] }, `${many === 1 ? '1 model' : `${many} models`} of ${hak} made ready`); }

  async out(hak, those) { await this.write(hak, { remove: those }, `${files(those.length)} out of ${hak}`); }

  async copy(from, those, { into: [own, there] }) {
    const hak = own === from ? '' : own, input = element('input', undefined, { value: hak, maxLength: 16, autocomplete: 'off', spellcheck: false }), label = element('label', 'The hak of your own', { className: 'named' });
    label.append(input);
    show(`Copy ${files(those.length)}`, [element('p', `${those.slice(0, 8).join(', ')}${those.length > 8 ? ' ...' : ''}. ${from} stays as it is.`, { className: 'word' }), label, note('Somebody made them. Ask whether you may pass them on in a hak of yours.')],
      [['Back', () => this.look(from)], ['Copy them', () => { const name = input.value.trim(); this.write(name, { files: those.map((file) => `${from} > ${file}`) }, `${files(those.length)} into ${name}`, !there || name !== own).catch((err) => notice(err.message, { bad: true, long: 12000 })); }, true]]);
    const named = () => { document.querySelector('#ask .answers .first').disabled = !HAK.test(input.value.trim()); };
    input.addEventListener('input', named);
    named();
    input.select();
  }

  /** It is written, and shown as it is then. fresh: the module gets it above the others, if it has it not */
  async write(hak, given, hand, fresh = false) {
    if (!await this.does('make_hak', { hak, ...given }, hand)) return;
    const { rows } = fresh ? await read('choices', 'haks') : { rows: [] }, names = rows.map(([name]) => name);
    if (fresh && !names.some((name) => name.toLowerCase() === hak.toLowerCase())) await this.does('set_properties', { what: 'module', values: { Haks: [hak, ...names].join(', ') } }, `Haks: ${hak} on top`);
    await this.look(hak);
  }
}
