// All that one can do right now, in one list: somebody types a word, and Enter does it. It is read off the buttons of the page itself, so a new button is in it from its first day, and what can't be done now isn't
import { $, element } from './small.js';
import { WAYS, files, listed } from './files.js';
import { show } from './handover.js';

const WHERE = { does: 'With what is chosen', right: 'With what is chosen', kit: 'Put into the area', tools: 'The picture', bar: 'Above', sides: 'At the left', say: 'Say what you want' }; // what fits the chosen thing comes first
const cased = (words) => words.trim().replace(/\s+/g, ' ');

/** keys: [[words, its key, what it does]] for what has a key and no button. file: what files() wants to know */
export function commands(keys, file) {
  const all = keys.map(([words, key, run]) => [words, key, run]);
  for (const [place, where] of Object.entries(WHERE)) for (const button of $(place).querySelectorAll(place === 'right' ? '.acts button, .arrange button' : 'button')) {
    if (button.disabled || !button.checkVisibility() || ['file', 'all'].includes(button.id) || !cased(button.innerText)) continue; // what is behind File stands here by itself
    const title = cased(button.title || ''), words = cased(button.innerText);
    all.push([words, title && title !== words ? title.replace(`${words} (`, '(').replace(/^\((.+)\)$/, '$1') : where, () => button.click()]);
  }
  for (const [words, more] of WAYS) all.push([words, `File: ${more}`, () => files(file, words)]);
  const rows = all.map(([words, more], n) => [n, words, more]);
  const run = ([n], _, drawn) => { if (!drawn) { $('ask').close(); all[n][2](); } };
  const list = listed(rows, run, 'What do you want to do?', '');
  const [find, box] = list;
  box.classList.add('long');
  find.addEventListener('keydown', (event) => {
    if (event.key === 'Enter') { event.preventDefault(); box.querySelector('button')?.click(); }
    if (event.key === 'ArrowDown') { event.preventDefault(); box.querySelector('button')?.focus(); }
  });
  box.addEventListener('keydown', (event) => {
    const next = { ArrowDown: 'nextElementSibling', ArrowUp: 'previousElementSibling' }[event.key];
    if (next) { event.preventDefault(); (document.activeElement[next] ?? find).focus(); }
  });
  show('What you can do now', [element('p', 'Type a word of it. Enter does the first one.', { className: 'word' }), ...list], [['Close', null]]);
  find.focus();
}
