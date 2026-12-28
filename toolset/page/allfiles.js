// All files that the module can use, wherever they are from: the module itself, its haks, your own folders and the game. A click shows one: the picture, the model, how it sounds or what is written in it.
// Which files there are, and where each is from, says aurora_mcp/allfiles.py. Nothing is changed here
import { $, during, element, notice, read, thingsOf } from './small.js';
import { show } from './handover.js';
import { quiet, voices } from './hear.js';
import { small } from './narrow.js';
import { Pictures } from './pictures.js';

const DOTS = 720; // of the picture of one of them, each way
const SOON = 180; // ms after the last letter
const TURNED = 24; // so many are remembered as they were drawn
const thousands = (n) => n.toLocaleString('en');
const size = (bytes) => (bytes < 2048 ? `${bytes} bytes` : bytes < 2e6 ? `${Math.round(bytes / 1024)} KB` : `${(bytes / 1e6).toFixed(1)} MB`);

let pictures; // it draws with the graphics card, and there can be only a few of these in a page
let last = { group: '', words: '' }; // as it was when the window was shut

/** go(key): opens a table or something of the module. back(): the window that this one was opened from */
export async function allFiles(go, back) {
  pictures ??= new Pictures(null, thingsOf, () => $('work').classList.contains('busy'), DOTS);
  const find = element('input', undefined, { type: 'search', placeholder: 'A part of its name, such as dragon', autocomplete: 'off', spellcheck: false, value: last.words });
  find.setAttribute('aria-label', 'Find a file');
  const kinds = element('select');
  kinds.setAttribute('aria-label', 'Which kind of files');
  const list = element('div', undefined, { className: 'haks pick long' }), one = element('div', undefined, { className: 'onefile' }), many = element('p', undefined, { className: 'note' });
  let at = '', round = 0, soon;

  async function look() {
    const mine = round += 1;
    last = { group: kinds.value, words: find.value };
    const got = await read('choices', `files of ${last.group} with ${last.words.trim()}`);
    if (mine !== round) return;
    const all = got.groups.reduce((sum, [, n]) => sum + n, 0);
    kinds.replaceChildren(element('option', `All kinds (${thousands(all)})`, { value: '' }), ...got.groups.map(([name, n]) => element('option', `${name} (${thousands(n)})`, { value: name })),
      ...(last.group && !got.groups.some(([name]) => name === last.group) ? [element('option', `${last.group} (0)`, { value: last.group })] : []));
    kinds.value = last.group;
    list.replaceChildren(...got.rows.map(([name, kind, from]) => {
      const row = element('button', undefined, { type: 'button' });
      row.dataset.value = name;
      row.append(element('b', name), element('span', `${kind} \u00b7 ${from}`));
      row.setAttribute('aria-pressed', name === at);
      row.addEventListener('click', () => open(name).catch(wrong));
      return row;
    }));
    list.scrollTop = 0;
    many.textContent = !got.many ? 'No file is called so.' : got.many > got.rows.length ? `${thousands(got.many)} files, and the first ${got.rows.length} stand here. Type a part of the name.` : `${thousands(got.many)} ${got.many === 1 ? 'file' : 'files'}`;
  }

  const shown = () => { if (small.matches) one.scrollIntoView({ block: 'nearest' }); }; // there it stands below the list

  async function open(name) {
    at = name;
    quiet();
    for (const row of list.children) row.setAttribute('aria-pressed', row.dataset.value === name);
    const its = await during(`Looking at ${name}`, read('choices', `file ${name}`));
    if (at !== name) return; // another one was clicked meanwhile
    const parts = [element('h3', name), element('p', `${its.kind[0].toUpperCase()}${its.kind.slice(1)}, ${size(its.size)}, ${its.said}.`, { className: 'word' })];
    if (its.where.length > 1) parts.push(element('p', `This is the one from ${its.where[0]}.`, { className: 'note' }));
    if (its.opens) {
      const button = element('button', its.opens.startsWith('table:') ? 'Open the table' : 'Open it', { type: 'button' });
      button.addEventListener('click', () => { $('ask').close(); go(its.opens); });
      parts.push(button);
    }
    if (its.hear) parts.push(voices(its.hear));
    if (its.text !== undefined) parts.push(element('pre', its.text + (its.more ? '\n...' : '')));
    one.replaceChildren(...parts);
    shown();
    if (its.see) await seen(name, its.see);
  }

  /** Its picture, or the model as it stands there */
  async function seen(name, key) {
    const place = element('p', 'Drawing it ...', { className: 'note' });
    one.append(place);
    if (!pictures.known.has(key)) {
      if (pictures.known.size >= TURNED) pictures.forget([pictures.known.keys().next().value]);
      try { pictures.known.set(key, await pictures.take(key)); } catch (err) { // what went wrong once may go well the next time
        if (place.isConnected) place.textContent = `It can't be drawn: ${err.message}`;
        return;
      }
    }
    if (at !== name || !place.isConnected) return;
    const drawn = pictures.known.get(key);
    if (!drawn) { place.textContent = 'There is nothing to be seen of it by itself.'; return; }
    drawn.setAttribute('role', 'img');
    drawn.setAttribute('aria-label', `How ${name} looks`);
    place.replaceWith(drawn);
    shown();
  }

  const wrong = (err) => notice(err.message, { bad: true, long: 12000 });
  find.addEventListener('input', () => { clearTimeout(soon); soon = setTimeout(() => look().catch(wrong), SOON); });
  kinds.addEventListener('change', () => look().catch(wrong));
  one.append(element('p', 'Click a file, and you see or hear it here.', { className: 'note' }));
  const bar = element('div', undefined, { className: 'acts' }), both = element('div', undefined, { className: 'allfiles' }), left = element('div');
  kinds.append(element('option', last.group || 'All kinds', { value: last.group }));
  bar.append(find, kinds);
  left.append(list, many);
  both.append(left, one);
  await during('Looking through all files', look());
  show('All files', [element('p', 'Everything that this module can use, what is its own first. If two are called the same, only one of them counts.', { className: 'word' }), bar, both], [['Back', back], ['Close', null]]);
  $('ask').classList.add('broad');
  $('ask').addEventListener('close', quiet, { once: true });
  find.focus();
}
