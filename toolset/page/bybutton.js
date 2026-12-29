// A button of a library below the name of whoever is chosen: a few questions, and the engine says which calls come of the answers. It is asked for both (aurora_mcp/bybutton.py), and nothing here knows what it is about
import { element, read } from './small.js';
import { field, filled } from './newarea.js';

/** One box: a list to choose from, a tick or a line. rows: [[the answer, what one reads, the heading it stands under], ...] */
export function boxOf({ name, words, now, rows, tick }) {
  if (tick) {
    const made = element('label', undefined, { className: 'tick' });
    made.append(element('input', undefined, { type: 'checkbox', name, checked: now === 'yes' }), element('span', words));
    return made;
  }
  if (!rows.length) return field(words, name, { maxLength: 300, value: now });
  const made = field(words, name, {}, 'select'), list = made.querySelector('select'), groups = new Map();
  for (const [value, title, heading] of rows) {
    const one = element('option', title, { value, selected: value === now });
    if (!heading) { list.append(one); continue; }
    if (!groups.has(heading)) { groups.set(heading, element('optgroup', undefined, { label: heading })); list.append(groups.get(heading)); }
    groups.get(heading).append(one);
  }
  return made;
}

/** The boxes, of which some are only asked as long as another one is answered so */
export function boxes(those) {
  const made = new Map(those.map((one) => [one.name, boxOf(one)])), box = (name) => made.get(name).querySelector('select, input');
  const look = () => {
    for (const { name, only } of those) {
      if (!only.length) continue;
      const [other, answers] = only;
      made.get(name).hidden = !answers.includes(box(other).value);
      box(name).disabled = made.get(name).hidden; // so its answer isn't sent either
    }
  };
  for (const { name } of those) box(name).addEventListener('change', look);
  look();
  return [...made.values()];
}

/** -> {steps, says}, or null if they leave it */
export async function asked(name, key) {
  const its = await read('choices', `button ${name} of ${key}`);
  const said = await filled(its.title, 'Do it', ...boxes(its.boxes));
  if (!said) return null;
  return read('choices', `answers of ${name} of ${key} ${JSON.stringify(said)}`);
}
