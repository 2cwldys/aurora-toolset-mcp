// What is read and not looked at: a conversation, a script, a quest. Python sends parts and says what stands where (reading.py); here they only get their looks.
import { put } from './colored.js';
import { letters, windowOf } from './ownwindow.js';

const FOLD = 14; // lines of a script that need no tap on a small screen
const SIDES = ['', 'npc', 'you'];
export const PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path class="go" d="M8 5l11 7-11 7z"/><path class="halt" d="M8 6v12M16 6v12"/></svg>';

function element(kind, text, more = {}) {
  const made = Object.assign(document.createElement(kind), more);
  if (text !== undefined) put(made, text);
  return made;
}

/** A small word beside a part. "#3" leads to the part with that number, another key to a row of the list, if there is one */
function mark([words, key], place, has, go) {
  const inside = key?.startsWith('#');
  if (!key || !(inside || has(key))) return element('span', words);
  const button = element('button', words, { type: 'button' });
  button.addEventListener('click', () => {
    if (!inside) { go(key); return; }
    const there = place.querySelector(`[data-no="${Number(key.slice(1))}"]`);
    for (let up = there?.closest('details'); up; up = up.parentElement.closest('details')) up.open = true;
    there?.scrollIntoView({ block: 'center', behavior: 'smooth' });
    there?.classList.add('found');
    setTimeout(() => there?.classList.remove('found'), 1600);
  });
  return button;
}

/** A round button that plays what is said. moved: hears how far it is, from 0 to 1 */
function listen(part, hear, moved) {
  const button = element('button', undefined, { type: 'button', className: 'hear', title: 'Listen' });
  button.setAttribute('aria-label', `Listen to: ${part.text ?? ''}`);
  button.innerHTML = PLAY;
  button.addEventListener('click', (event) => { event.preventDefault(); hear(button, part.hear, { moved }); }); // the line may be what opens and shuts the answers below it
  return button;
}

/** One of several pictures can be taken: [what the agent hears, the words of the button] */
function choice([which, words], take) {
  const button = element('button', words, { type: 'button', className: 'take' });
  button.setAttribute('aria-pressed', 'false');
  button.addEventListener('click', () => take(which, button));
  return button;
}

/** And one of them can be changed: what shall be different is written in the line at the bottom */
function changing(which, words, take) {
  const button = element('button', words, { type: 'button', className: 'take other' });
  button.dataset.change = which;
  button.setAttribute('aria-pressed', 'false');
  button.addEventListener('click', () => take(which, button, true));
  return button;
}

/** A window of the module, to be tried: what a player has filled in and what happens then stands below it */
function shownWindow(its, has, go) {
  const box = element('div', undefined, { className: 'shown-window' }), said = element('p', 'Press its buttons and fill it in, as a player does.', { className: 'note' });
  const draw = () => {
    const drawn = windowOf(its, { tries: { said: (words) => { said.textContent = words; }, opens: (name) => { if (has(`window:${name}.jui`)) go(`window:${name}.jui`); }, ends: draw } });
    box.replaceChildren(drawn, said);
    const fits = () => { const room = (box.clientWidth - 28) / its.w; if (room > 0.1 && room < 1) drawn.style.zoom = room; }; // on a phone it is seen as a whole
    if (box.isConnected) fits(); else requestAnimationFrame(fits);
  };
  draw();
  letters(its.letters).catch(() => {}); // then they are those of the browser
  return box;
}

function piece(part, place, has, go, fold, hear, take) {
  const row = element('div', undefined, { className: `part ${SIDES[part.side ?? 0]}` });
  if (part.no) { row.dataset.no = part.no; row.append(element('b', part.no, { className: 'no' })); }
  const sheet = part.picture && part.hear && hear ? element('div', undefined, { className: 'sheet' }) : null; // the notes of a tune: a line goes along while it plays
  if (part.hear && hear) row.append(listen(part, hear, (far) => sheet?.style.setProperty('--far', far)));
  if (part.by) row.append(element('strong', part.by));
  if (part.picture) {
    const picture = element('img', undefined, { src: part.picture, alt: part.by ?? '' });
    sheet?.append(picture);
    row.append(sheet ?? picture);
  }
  if (part.window) row.append(shownWindow(part.window, has, go));
  if (part.text) row.append(element('p', part.text));
  if (part.take && take) row.append(choice(part.take, take));
  if (part.change && take) row.append(changing(part.take[0], part.change, take));
  if (part.marks) {
    const marks = element('div', undefined, { className: 'marks' });
    marks.append(...part.marks.map((one) => mark(one, place, has, go)));
    row.append(marks);
  }
  if (part.code) {
    const code = element('pre', part.code, { tabIndex: 0 });
    const long = part.code.split('\n').length;
    if (fold && long > FOLD) {
      const all = element('details');
      all.append(element('summary', `All ${long} lines`, { className: 'all' }), code);
      row.append(all);
    } else row.append(code);
  }
  if (!part.below) return row;
  const more = element('details', undefined, { open: !fold });
  const head = element('summary');
  head.append(row);
  const below = element('div', undefined, { className: 'below' });
  below.append(...part.below.map((one) => piece(one, place, has, go, fold, hear, take)));
  more.append(head, below);
  return more;
}

/** has(key): whether the list has that row, go(key): shows it. fold: a small screen shows what comes after an answer, and a long script, only on a tap. hear(button, file): plays a line that has a voice. take(which, button): one of several pictures was taken */
export function read(place, parts, has, go, fold = false, hear = null, take = null) {
  place.replaceChildren(...parts.map((part) => piece(part, place, has, go, fold, hear, take)));
  place.scrollTop = 0;
}
