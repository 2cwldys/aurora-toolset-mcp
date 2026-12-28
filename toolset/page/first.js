// The first page: the modules of the game, and a new one
import { $, element, read } from './small.js';

const size = (bytes) => (bytes < 1e6 ? `${Math.max(1, Math.round(bytes / 1e3))} KB` : `${(bytes / 1e6).toFixed(bytes < 1e7 ? 1 : 0)} MB`);

/** Seconds since 1970 as somebody says it: today 14:05, yesterday, 3 March 2026 */
export function when(seconds) {
  const then = new Date(seconds * 1000);
  const days = Math.round((new Date().setHours(0, 0, 0, 0) - new Date(then).setHours(0, 0, 0, 0)) / 864e5);
  const clock = then.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  return days === 0 ? `today, ${clock}` : days === 1 ? `yesterday, ${clock}` : then.toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' });
}

/** open(name): one was clicked. make(name, area, words): a new one is wanted. all(): what can be made, in pictures */
export async function first(open, make, all) {
  const { folder, modules, last, trouble, lost, line, update } = await read('modules').catch((err) => ({ modules: [], trouble: err.message }));
  const sheet = element('div');
  if (lost) {
    sheet.append(element('h2', 'The game isn\'t there'), element('p', lost, { className: 'lead' }), element('pre', line));
    $('first').replaceChildren(sheet);
    return;
  }
  sheet.append(element('h2', 'Your modules'), element('p', modules.length ? `They lie in ${folder}. A click opens one.` : `There is none in ${folder ?? 'the game\'s folder'} yet.`, { className: 'lead' }));
  const can = element('button', 'See what you can make', { type: 'button', className: 'can', title: 'All of it in pictures, with the sentences that one says for it' });
  can.addEventListener('click', all);
  sheet.append(can);
  if (trouble) sheet.append(element('p', trouble, { className: 'trouble' }));

  const form = element('form');
  const asked = (words, name, hint) => {
    const label = element('label');
    label.append(element('span', words), element('input', undefined, { name, required: true, autocomplete: 'off', maxLength: name === 'name' ? 32 : 300, placeholder: hint }));
    return label;
  };
  form.append(element('h3', 'A new module'), asked('Its name', 'name', 'The Drowned Bell'), asked('Its first place, in your words', 'area', 'a tavern with a taproom, a kitchen and two guest rooms'),
    element('button', 'Make it', { className: 'first' }));
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    make(form.elements.name.value.trim(), form.elements.area.value.trim());
  });
  sheet.append(form);

  const rows = element('div', undefined, { className: 'rows' });
  for (const one of modules) {
    const row = element('button', undefined, { type: 'button' });
    const name = element('b', one.name);
    if (one.name === last) name.append(element('mark', 'open last'));
    row.append(name, element('i', when(Math.max(one.changed, one.copy ?? 0))), element('i', size(one.size), { className: 'size' }));
    row.addEventListener('click', () => open(one.name));
    rows.append(row);
  }
  sheet.append(rows);
  const about = element('p', `Aurora toolset MCP${update ? `, update ${update}` : ''}. Free software under the GNU GPL 3. `, { className: 'about' });
  for (const [words, where] of [['Its wiki', 'wiki'], ['What is new', 'wiki/Patch-notes'], ['Something is wrong?', 'issues']]) about.append(element('a', words, { href: `https://github.com/2cwldys/aurora-toolset-mcp/${where}`, target: '_blank', rel: 'noopener' }), ' ');
  sheet.append(about);
  $('first').replaceChildren(sheet);
  (rows.querySelector('mark')?.closest('button') ?? form.elements.name).focus({ preventScroll: true });
}
