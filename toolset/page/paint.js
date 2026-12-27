// Color for the texts that players read. Mark some words, click on a color, and below the box stands what the game will show. In the box it is written as an agent writes it, <gold>Hilda</gold>;
// colortext.py makes the game's own signs of that. Nobody has to type such a thing here
import { put } from '../view/colored.js';
import { element, notice, read } from './small.js';

const FIRST = ['red', 'orange', 'gold', 'green', 'blue', 'purple', 'pink', 'gray']; // as buttons. All others and the styles are in the list behind them
const TAG = /<(\/?)([#\w]*)>/g;
let table = null; // [[name, "#rrggbb", "color", "style" or "also", which is one more word for a color]] as the engine has them

/** -> [[a letter, its color or ''], ...] and how many letters stand before each place of the text as it is written. What is no color stays text, such as <FirstName> */
export function apart(text, known) {
  const letters = [], before = new Array(text.length + 1).fill(0), held = [];
  const color = (name) => (known[name.toLowerCase()] || /^#([\da-f]{3}|[\da-f]{6})$/i.test(name) ? name.toLowerCase() : '');
  let at = 0;
  const upTo = (end) => { for (; at < end; at += 1) { before[at] = letters.length; letters.push([text[at], held.at(-1) ?? '']); } };
  for (const hit of text.matchAll(TAG)) {
    const [all, ends, name] = hit;
    if (ends ? !(name ? color(name) : held.length) : !color(name)) continue; // the end of nothing is taken away, as the engine does it
    upTo(hit.index);
    for (; at < hit.index + all.length; at += 1) before[at] = letters.length;
    if (ends) held.pop(); else held.push(color(name));
  }
  upTo(text.length);
  before[text.length] = letters.length;
  return { letters, before };
}

/** The same as one writes it: each run of a color between its signs */
export function write(letters) {
  let [out, now] = ['', ''];
  for (const [letter, color] of letters) {
    if (color !== now) out += `${now && `</${now}>`}${color && `<${color}>`}`;
    now = color;
    out += letter;
  }
  return out + (now && `</${now}>`);
}

/** What stands from start to end of a text gets this color, '' takes it away. Nothing marked means all of it -> [the text, start, end of the same words] */
export function painted(text, start, end, color, known) {
  const { letters, before } = apart(text, known);
  let [from, to] = start === end ? [0, letters.length] : [before[start], before[end]];
  while (from < to && !letters[from][0].trim()) from += 1; // a space has no color to see
  while (to > from && !letters[to - 1][0].trim()) to -= 1;
  for (let n = from; n < to; n += 1) letters[n] = [letters[n][0], color];
  const all = write(letters), { before: now } = apart(all, known);
  return start === end ? [all, all.length, all.length] : [all, now.lastIndexOf(from), now.indexOf(to)];
}

/** As colored.js wants it, <#ff4848>Beware!</> */
export function shown(text, known) {
  const { letters } = apart(text, known);
  const hex = (color) => known[color] ?? (color.length === 4 ? `#${[...color.slice(1)].map((one) => one + one).join('')}` : color);
  return write(letters.map(([letter, color]) => [letter, color && hex(color)])).replace(/<\/#[\da-f]{6}>/g, '</>');
}

/** -> [a row of colors, the text as the game shows it] for a box that somebody types in. What is changed here is written when one leaves the box, as if it had been typed */
export function paints(box) {
  const bar = element('div', undefined, { className: 'colors' }), seen = element('p', undefined, { className: 'seen', hidden: true });
  bar.setAttribute('role', 'toolbar');
  bar.setAttribute('aria-label', 'Colors: of what is marked, or of all of it');
  bar.addEventListener('mousedown', (event) => { if (event.target.closest('button')) event.preventDefault(); }); // so the box keeps what is marked in it
  table ??= read('choices', 'text colors').then(({ rows }) => rows);
  table.then((rows) => filled(box, bar, seen, rows)).catch(() => { table = null; }); // without the colors it is a box as any other
  return [bar, seen];
}

function filled(box, bar, seen, rows) {
  const known = Object.fromEntries(rows.map(([name, hex]) => [name, hex]));
  const draw = () => {
    seen.hidden = !apart(box.value, known).letters.some(([, color]) => color);
    if (!seen.hidden) put(seen, shown(box.value, known));
  };
  const does = (color) => {
    const [text, start, end] = painted(box.value, box.selectionStart, box.selectionEnd, color, known);
    if (box.maxLength > 0 && text.length > box.maxLength) { notice('With one more color this text is too long.', { bad: true }); return; }
    box.focus();
    box.value = text;
    box.setSelectionRange(start, end);
    draw();
  };
  const button = (name, color, words) => {
    const one = element('button', undefined, { type: 'button', title: words, className: color ? '' : 'off', style: color ? `--its: ${known[color]}` : '' });
    one.setAttribute('aria-label', name);
    one.dataset.color = color;
    one.addEventListener('click', () => does(color));
    return one;
  };
  const more = element('select', undefined, { title: 'More colors, and styles that say what a text is' });
  more.setAttribute('aria-label', 'More colors and styles');
  more.append(element('option', '', { value: '', selected: true }));
  for (const [sort, words] of [['style', 'What it is'], ['color', 'Colors']]) {
    const group = element('optgroup', undefined, { label: words });
    group.append(...rows.filter(([name, , its]) => its === sort && !FIRST.includes(name)).map(([name, hex]) => element('option', name, { value: name, style: `color: ${hex}` })));
    more.append(group);
  }
  more.addEventListener('change', () => { const color = more.value; more.value = ''; does(color); });
  bar.append(...FIRST.map((name) => button(name, name, `${name[0].toUpperCase()}${name.slice(1)}, for what is marked or for all of it`)), more, button('No color', '', 'No color, for what is marked or for all of it'));
  box.addEventListener('input', draw);
  box.addEventListener('blur', draw); // Escape has put the old text back
  draw();
}
