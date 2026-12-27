// A new area. Its name is enough, and whoever wants more says it in their own words
import { $, element, read } from './small.js';

const LEAST = 2; // tiles each way, as the game allows them
const MOST = 32;

function field(words, name, more = {}, kind = 'input') {
  const label = element('label');
  label.append(element('span', words), element(kind, undefined, { name, autocomplete: 'off', ...more }));
  return label;
}

/** -> what new_area is told, or null. behind: {what, name} of a door or a cave mouth that is chosen: the new area can lie behind it */
export async function newArea(behind) {
  const { rows } = await read('choices', 'tilesets');
  const form = element('form', undefined, { method: 'dialog' });
  const tilesets = field('Tileset', 'tileset', {}, 'select');
  const list = tilesets.querySelector('select');
  list.append(element('option', 'What fits the words', { value: '' }));
  for (const [where, title] of [['inside', 'Inside'], ['outside', 'Outside']]) {
    const group = element('optgroup', undefined, { label: title });
    group.append(...rows.filter(([, , lies]) => lies === where).map(([code, name]) => element('option', name, { value: code, title: code })));
    list.append(group);
  }
  const size = element('div', undefined, { className: 'size' });
  size.append(...[['Tiles from west to east', 'width'], ['and from south to north', 'height']].map(([words, name]) => field(words, name, { type: 'number', min: LEAST, max: MOST, placeholder: 'by itself' })));
  const answers = element('div', undefined, { className: 'answers' });
  const not = element('button', 'Not now', { type: 'button' });
  answers.append(not, element('button', 'Make it', { className: 'first' }));
  form.append(field('Its name', 'name', { required: true, maxLength: 60, placeholder: 'The Old Mill' }),
    field('What is there, in your words', 'rooms', { rows: 3, maxLength: 1500, placeholder: 'a mill with a grinding room, a storeroom and a bedroom above, two sacks of flour at the door' }, 'textarea'),
    field('Its mood', 'mood', { maxLength: 300, placeholder: 'dim, with dust in the light' }), tilesets, size);
  if (behind) {
    const tick = element('label', undefined, { className: 'tick' });
    tick.append(element('input', undefined, { type: 'checkbox', name: 'behind' }), element('span', `It lies behind ${behind.name}, and the way leads there and back`));
    form.append(tick);
  }
  form.append(answers);
  const box = $('ask');
  box.className = 'form';
  box.replaceChildren(element('h2', 'A new area'), form);
  box.showModal();
  form.elements.name.focus();
  return new Promise((done) => {
    const end = (given) => { box.oncancel = null; if (box.open) box.close(); done(given); };
    box.oncancel = () => end(null);
    not.addEventListener('click', () => end(null));
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      const said = Object.fromEntries(['name', 'rooms', 'mood', 'tileset'].map((name) => [name, form.elements[name].value.trim()]).filter(([, words]) => words));
      for (const name of ['width', 'height']) if (form.elements[name].value) said[name] = Number(form.elements[name].value);
      if (form.elements.behind?.checked) said.inside_of = behind.what;
      end(said);
    });
  });
}
