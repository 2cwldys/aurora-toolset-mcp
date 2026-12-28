// A whole quest from a few questions: who asks for what, where it is and what it brings. The answers become one sentence for make_quest, which an agent has, too. That writes the journal and what everybody says, and makes who and what is missing
import { element } from './small.js';
import { field, filled } from './newarea.js';
import { count, only, pick } from './wizards.js';

const plain = (words = '') => words.replace(/^[\s,;:.]+|[\s.]+$/g, '').replace(/\s*[,;:"“”]\s*/g, ' '); // a comma would begin the next part of the sentence
const quoted = (words) => (words.includes('"') ? `“${words.replace(/[“”]/g, "'")}”` : `"${words}"`);
const at = (where) => (where ? ` in ${where}` : '');

/** What players have to do: its words in the list, and the beginning of the sentence */
const GOALS = {
  fetch: ['Find something that was lost', ({ who, what, where }) => `${who} has lost ${what}${at(where)}`],
  kill: ['Get rid of somebody, or of monsters', ({ who, what, many, where }) => `${who} wants ${many ? `${many} ` : ''}${what} dead${at(where)}`],
  gather: ['Collect several of a kind', ({ who, what, many, where }) => `${who} collects ${Math.max(2, Number(many ?? 5))} ${what}${at(where)}`],
  bring: ['Bring something to somebody', ({ who, what, to }) => `${who} wants ${what} brought to ${to}`],
  talk: ['Talk to somebody', ({ who, to }) => `${who} asks players to talk to ${to}`],
  reach: ['Go somewhere', ({ who, where }) => `${who} asks players to explore ${where}`],
  home: ['Bring somebody home', ({ who, what, where }) => `${who} wants ${what} brought home from ${where}`],
};

/** Their answers as one sentence, for make_quest */
export function inWords({ goal, who, what, to, where, many, gold, xp, gives, name, begins, ends, after, level }) {
  const paid = [gold && `${gold} gold`, xp && `${xp} xp`].filter(Boolean).join(' and ');
  return [GOALS[goal][1]({ who: plain(who), what: plain(what), to: plain(to), where, many }), paid ? `for ${paid}` : !gives && 'without a reward', gives && `the reward is ${plain(gives)}`, after && `only after ${quoted(after)}`,
    level && `for level ${level}`, name && `called ${quoted(name)}`, begins && `asks: ${quoted(begins)}`, ends && `thanks: ${quoted(ends)}`].filter(Boolean).join(', ');
}

/** What a person wants to know of the answer. The journal and the words stand there already, and what came along with it is one step with it */
export const shortly = (said) => said.split('\n').filter((line) => line.trim() && !/^(Journal: |They say: |OK: |Made '|Placed in |new item |'.+': took )/.test(line))
  .map((line) => line.replace(/^Quest (.+?) \([A-Z0-9_]+\): /, '$1: ').replace(/^Tell the user: (.)/, (_, first) => first.toUpperCase())).join('\n');

/** Whether only somebody with this name can be meant, and nobody is called so: then make_quest can't know who they are. "An old hermit" says enough to make them. names: of all who stand somewhere */
export function unknown(words, names) {
  const said = words.trim().replace(/^(an?|the)\s+/i, ''), parts = (one) => one.toLowerCase().split(/[^\p{L}\p{N}]+/u).filter((part) => part.length > 2), known = new Set(names.flatMap(parts));
  return /^\p{Lu}/u.test(said) && !parts(said).some((part) => known.has(part));
}

/** Somebody who is there already can be chosen, and somebody new can be described */
function somebody(words, name, module, more) {
  const made = field(words, name, { required: true, maxLength: 60, ...more }), box = made.lastElementChild, those = element('datalist', undefined, { id: `quest_${name}` });
  const names = module.areas.flatMap(({ title, things }) => things.filter(([kind]) => kind === 'creature').map(([, , called]) => [called, title]));
  box.addEventListener('input', () => box.setCustomValidity(unknown(box.value, names.map(([called]) => called)) ? 'Nobody in this module is called so. Choose somebody from the list, or say in small letters who is new, such as: an old hermit' : ''));
  those.append(...new Map(names).entries().map(([called, title]) => element('option', title, { value: called })));
  box.before(those);
  box.setAttribute('list', those.id);
  return made;
}

/** -> [tool, what it is told, what the step is called], or null after "Not now". who: the name of somebody who is chosen, and asks for it */
export async function quest(module, who = '') {
  const places = module.areas.map(({ title }) => [title, title]), needed = { required: true, maxLength: 80 };
  const goal = pick('What players shall do', 'goal', [...(who ? [] : [['', 'I write it myself: only the journal']]), ...Object.entries(GOALS).map(([value, [words]]) => [value, words])]);
  const those = (goals, ...parts) => only(goal, (value) => goals.split(' ').includes(value), ...parts).slice(1);
  const more = element('details', undefined, { className: 'further' }), rest = element('div'), paid = element('div', undefined, { className: 'size' });
  paid.append(count('Gold as a reward', 'gold', 1000000, { placeholder: '200' }), count('and experience', 'xp', 100000));
  rest.append(field('Its name, as players read it. Empty: it gets one', 'name', { maxLength: 60, placeholder: 'The ring in the crypt' }), field('What they say when they ask for it. Empty: words are found', 'begins', { rows: 2, maxLength: 600 }, 'textarea'),
    field('What they say when it is done', 'ends', { rows: 2, maxLength: 600 }, 'textarea'), pick('It begins', 'after', [['', 'At any time'], ...module.quests.map(([, title]) => [title, `After "${title}"`])]), count('Only for players from which level on', 'level', 40, { min: 1 }));
  more.append(element('summary', 'More: its name, their own words, and when it begins'), rest);
  more.addEventListener('invalid', () => { more.open = true; }, true); // else nobody would see what is wrong
  const said = await filled(who ? `${who} asks for something` : 'A new quest', 'Make it', goal,
    ...those('', field('Its name, as players read it', 'name', { required: true, maxLength: 60, placeholder: 'Rats in the cellar' }), field('What the journal says first', 'text', { required: true, rows: 3, maxLength: 2000, placeholder: 'The innkeeper wants the rats gone.' }, 'textarea')),
    ...those(Object.keys(GOALS).join(' '), somebody('Who asks for it. Somebody of the module, or somebody new, such as: an old hermit', 'who', module, { value: who, placeholder: 'an old hermit' })),
    ...those('fetch', field('What was lost', 'what', { ...needed, placeholder: 'a silver ring' })), ...those('kill', field('Who has to go. Whoever is missing is made', 'what', { ...needed, placeholder: 'goblins' })),
    ...those('gather', field('What they want', 'what', { ...needed, placeholder: 'wolf pelts' })), ...those('bring', field('What is brought', 'what', { ...needed, placeholder: 'a sealed letter' })), ...those('home', field('Who comes home', 'what', { ...needed, placeholder: 'her daughter' })),
    ...those('kill', count('How many. Empty: all of them', 'many', 60, { min: 1 })), ...those('gather', count('How many', 'many', 60, { min: 2, value: 5 })),
    ...those('bring talk', somebody('To whom. Somebody of the module, or somebody new, such as: a smith', 'to', module, { placeholder: 'a smith' })),
    ...those('fetch kill gather', pick('Where', 'where', [['', 'Where it fits'], ...places])), ...those('reach home', pick('Where', 'where', places, { required: true })),
    ...those(Object.keys(GOALS).join(' '), paid, field('and a thing', 'gives', { maxLength: 80, placeholder: 'a silver dagger' }), more));
  if (!said) return null;
  return said.goal ? ['make_quest', { what: inWords(said) }, said.name ? `New quest ${said.name}` : `New quest of ${said.who}`] : ['set_properties', { what: `journal > ${said.name}`, values: { 10: said.text } }, `New quest ${said.name}`];
}
