// Who works where: several people build on one module, and each puts down which area is theirs for now. It is a list in a folder that all of them reach, and no lock. The engine reads and writes it, see
// shelf.CREW and share_work: an agent hears of it before it changes such an area, and here it stands in the tree
import { call, during, element, notice, read } from './small.js';
import { show } from './handover.js';

const bare = (words) => words.trim().toLowerCase().replace(/^(the|a|an|my|our)\s+/, '').replace(/[^\p{L}\p{N}]+/gu, '');
const line = (words, className = '') => element('p', words, { className });
const wrong = (err) => notice(err.message, { bad: true, long: 12000 });

/** Who works in the area with this name -> [{who, since, mine}] */
export const at = (crew, title) => (crew?.works ?? []).filter(([what]) => bare(what) === bare(title)).map(([, who, since, mine]) => ({ who, since, mine }));

/** Anna since Friday, and Ben since today */
export const spoken = (those) => those.map(({ who, since, mine }) => `${mine ? 'You' : who} ${since}`).join(', and ');

const says = (what, hand) => during('Telling the others', call('share_work', { what }, { hand }));

/** The user begins there. If somebody else is at it already, they are asked first. after(): what is shown then */
export async function begins(title, after) {
  const said = await says(`I work on ${title}`, `${title}: I work here`);
  if (!/^LOOK, somebody works there already/m.test(said)) return after();
  const { works } = await read('choices', 'crew');
  show(`Somebody is at ${title} already`, [line(`${spoken(at({ works }, title).filter(({ mine }) => !mine))}. What both of you change there has to be decided later, thing by thing.`)],
    [['Not now', null], ['I work there, too', () => says(`I work on ${title} too`, `${title}: I work here, too`).then(() => after()).catch(wrong), true]]);
}

export const ends = (title, after) => says(`${title} is done`, `${title}: I am done here`).then(() => after());

/** The buttons of an area. Without a shared folder there is nobody to tell, and so there are none */
export function buttons(crew, title, after) {
  if (!crew?.there || !crew.me) return [];
  const mine = at(crew, title).some((one) => one.mine), button = element('button', mine ? 'I am done here' : 'I work here', { type: 'button',
    title: mine ? 'Your name goes from it, and the others see that it is free' : 'The others see your name at it, and their agents tell them before they change it' });
  button.addEventListener('click', () => (mine ? ends(title, after) : begins(title, after)).catch(wrong));
  return [button];
}

/** The window: the folder and the name, or all that is put down. on: as in files.js. home: back to the File window */
export async function whoWorks(on, home) {
  const crew = await during('Looking who works where', read('choices', 'crew'));
  if (crew.folder && crew.me && crew.there) return listed(crew, on, home);
  return setUp(crew, on, home);
}

function listed(crew, on, home) {
  const list = element('div', undefined, { className: 'haks' });
  for (const [what, who, since, mine] of crew.works.toSorted((a, b) => a[0].localeCompare(b[0]))) {
    const row = element('div'), words = element('p'), area = on.areas().find(({ title }) => bare(title) === bare(what));
    words.append(element('b', what), element('span', `${mine ? 'You' : who}, ${since}${area ? '' : '. It is not in your module yet'}`));
    row.append(words);
    const button = (name, does) => { const one = element('button', name, { type: 'button' }); one.addEventListener('click', does); row.append(one); };
    if (area) button('Go there', () => { document.getElementById('ask').close(); on.go(`area:${area.code}`); });
    if (mine) button('I am done', () => ends(what, on.crewed).then(() => whoWorks(on, home)).catch(wrong));
    list.append(row);
  }
  if (!crew.works.length) list.append(line('Nobody has put down anything yet. Choose an area, and press "I work here" below its name.', 'note'));
  show('Who works where', [line('It is a list and no lock: everybody can still change everything. Whoever does so in an area of somebody else is told.', 'word'), list],
    [['Back', home], ['Another folder or name', () => setUp(crew, on, home)], ['Good', null, true]]);
}

/** The folder that all of them reach, and how the others shall call the user */
function setUp(crew, on, home) {
  const field = (words, value, placeholder) => {
    const label = element('label', words, { className: 'named' }), input = element('input', undefined, { value, placeholder, maxLength: 300, autocomplete: 'off', spellcheck: false });
    label.append(input);
    return [label, input];
  };
  const [place, where] = field('A folder that all of you reach: in your network, in a cloud folder, or a cloned repository', crew.folder, 'D:\\our module');
  const [called, name] = field('Your name, as the others know you', crew.me, 'Anna');
  const keep = async () => {
    const [its, who] = [where.value.trim().replace(/"/g, ''), name.value.trim()];
    if (!its || !who) { notice('Both are needed: the folder, and your name.', { bad: true }); return setUp({ ...crew, folder: its, me: who }, on, home); }
    await during('Keeping it', (async () => {
      await call('prefer', { what: 'shared folder', choice: its });
      await call('prefer', { what: 'my name', choice: who });
      await call('share_work', { what: 'who works where' }, { hand: 'Who works where' }); // the first time the engine asks whether it may use that folder
    })());
    on.crewed();
    return whoWorks(on, home);
  };
  show('Who works where', [line('Several of you build on one module? Put down which area is yours for now, and the others see it in their tree.', 'word'),
    crew.folder && crew.me && crew.there === false && line(`${crew.folder} doesn't answer now.`, 'trouble'), place, called,
    crew.there !== false && line('You are asked once whether the toolset may use that folder. With "Always this folder" the names are in your tree the next time, too.', 'note')], [['Back', home], ['Keep it', () => keep().catch(wrong), true]]);
}
