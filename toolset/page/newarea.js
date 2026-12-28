// What begins with a question: a new area, a conversation, a quest. The name is enough for an area, and whoever wants more says it in their own words
import { $, element, notice, read } from './small.js';
import { scriptWizard } from './scriptwizard.js';

const LEAST = 2; // tiles each way, as the game allows them
const MOST = 32;

export function field(words, name, more = {}, kind = 'input') {
  const label = element('label');
  label.append(element('span', words), element(kind, undefined, { name, autocomplete: 'off', ...more }));
  return label;
}

/** -> what new_area is told, or null. behind: {what, name} of a door or a cave mouth that is chosen: the new area can lie behind it */
export async function newArea(behind) {
  const { rows } = await read('choices', 'tilesets');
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
  const parts = [field('Its name', 'name', { required: true, maxLength: 60, placeholder: 'The Old Mill' }),
    field('What is there, in your words', 'rooms', { rows: 3, maxLength: 1500, placeholder: 'a mill with a grinding room, a storeroom and a bedroom above, two sacks of flour at the door' }, 'textarea'),
    field('Its mood', 'mood', { maxLength: 300, placeholder: 'dim, with dust in the light' }), tilesets, size];
  if (behind) {
    const tick = element('label', undefined, { className: 'tick' });
    tick.append(element('input', undefined, { type: 'checkbox', name: 'behind' }), element('span', `It lies behind ${behind.name}, and the way leads there and back`));
    parts.push(tick);
  }
  const said = await filled('A new area', 'Make it', ...parts);
  if (!said) return null;
  for (const name of ['width', 'height']) if (said[name]) said[name] = Number(said[name]);
  if (said.behind) said.inside_of = behind.what;
  delete said.behind;
  return said;
}

/** -> what write_conversation is told, or null. who: {tag, name} of somebody who is chosen */
export async function newTalk(who) {
  const said = await filled('A new conversation', 'Begin it', field('Its name', 'name', { required: true, maxLength: 60, value: who ? `${who.name}` : '', placeholder: 'The innkeeper' }),
    field('What they say first', 'text', { required: true, rows: 2, maxLength: 2000, placeholder: 'Welcome! Do you want a bed?' }, 'textarea'),
    field('Who says it: a name or a tag. It can stay empty for now', 'speaker', { maxLength: 60, value: who?.tag || who?.name || '' }));
  return said && { name: said.name, lines: [{ text: said.text }], ...(said.speaker ? { speaker: said.speaker } : {}) };
}

const KINDS = [ // what a script is for, and how it begins
  ['Something shall happen', 'void main()\n{\n    object oPC = GetPCSpeaker();\n\n}\n'.replace('    object oPC = GetPCSpeaker();\n\n', '    \n')],
  ['A line of a talk asks whether it may be said', 'int StartingConditional()\n{\n    object oPC = GetPCSpeaker();\n    return TRUE;\n}\n'],
  ['Functions that several scripts take in', '// Taken in with #include\n\n']];

const WIZARD = [['Something shall happen', 'does'], ['A line of a talk may be said only sometimes', 'asks']]; // see scriptwizard.js

/** -> what make_script is told, or null. asks: it is for the condition of a line, and not for something that happens */
/** taken(name): whether there is one already. It would be written over */
export async function newScript(asks = false, called = '', taken = () => false) {
  const kinds = field('What it is for', 'kind', {}, 'select'), [chosen, written] = [WIZARD, KINDS].map((those, n) => {
    const group = element('optgroup', undefined, { label: n ? 'I write it myself' : 'I choose from a list' });
    group.append(...those.map(([words, value], k) => element('option', words, { value: n ? k : value, selected: n === 1 && k === Number(asks) })));
    return group;
  });
  kinds.querySelector('select').append(chosen, written);
  const said = await filled('A new script', 'Begin it', field('Its name: up to 16 letters, digits and _', 'name', { required: true, maxLength: 16, pattern: '[A-Za-z0-9_]+', placeholder: 'open_the_gate', value: called }), kinds);
  if (!said) return null;
  const name = said.name.toLowerCase();
  if (taken(name)) {
    notice(`There is a script ${name} already, and it was not written over. Take another name.`, { bad: true });
    return null;
  }
  return KINDS[said.kind] ? { name, code: KINDS[said.kind][1] } : scriptWizard(name, said.kind === 'asks');
}

/** -> [its name, what its first entry says] or null */
export async function newQuest() {
  const said = await filled('A new quest', 'Begin it', field('Its name, as players read it', 'name', { required: true, maxLength: 60, placeholder: 'Rats in the cellar' }),
    field('What the journal says first', 'text', { required: true, rows: 3, maxLength: 2000, placeholder: 'The innkeeper wants the rats gone.' }, 'textarea'));
  return said && [said.name, said.text];
}

/** -> its name, and the faction that it begins like, or null. those: the names of all there are, the first is that of the players */
export async function newFaction(those) {
  const like = field('In the beginning it thinks of others, and they of it, like', 'like', {}, 'select');
  like.querySelector('select').append(...those.slice(1).map((name) => element('option', name, { value: name })));
  const said = await filled('A new faction', 'Make it', field('Its name', 'name', { required: true, maxLength: 32, placeholder: 'The Millers' }), like);
  return said && [said.name, said.like];
}

/** A dialog with these fields -> what stands in them, without the empty ones, or null after "Not now" */
export function filled(title, does, ...parts) {
  const form = element('form', undefined, { method: 'dialog' });
  const answers = element('div', undefined, { className: 'answers' });
  const not = element('button', 'Not now', { type: 'button' });
  answers.append(not, element('button', does, { className: 'first' }));
  form.append(...parts, answers);
  const box = $('ask');
  box.className = 'form';
  box.replaceChildren(element('h2', title), form);
  box.showModal();
  form.elements[0].focus();
  form.elements[0].select?.();
  return new Promise((done) => {
    const end = (given) => { box.oncancel = null; if (box.open) box.close(); done(given); };
    box.oncancel = () => end(null);
    not.addEventListener('click', () => end(null));
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      end(Object.fromEntries([...form.elements].filter((one) => one.name && !one.disabled).map((one) => [one.name, one.type === 'checkbox' ? one.checked : one.value.trim()]).filter(([, words]) => words)));
    });
  });
}
