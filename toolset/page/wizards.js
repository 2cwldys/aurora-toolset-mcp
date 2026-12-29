// Somebody, an item, a placeable, a door, a shop, a waypoint, a sound, a trigger or an encounter of one's own, from a few questions. What they answered is written with the tools that an agent has, too, and then it hangs at the mouse
import { element, lookOf, looks, read, sign } from './small.js';
import { field, filled } from './newarea.js';

export const pick = (words, name, rows, more = {}) => {
  const made = field(words, name, more, 'select');
  made.querySelector('select').append(...rows.map(([value, title]) => element('option', title, { value })));
  return made;
};
const tick = (words, name) => {
  const made = element('label', undefined, { className: 'tick' });
  made.append(element('input', undefined, { type: 'checkbox', name }), element('span', words));
  return made;
};
/** These are only asked as long as the first one is answered so. Then nobody has to fill them in, either */
export const only = (asks, fits, ...those) => {
  const one = asks.querySelector('select, input');
  const look = () => { for (const each of those) { each.hidden = !fits(one.type === 'checkbox' ? one.checked : one.value); for (const box of each.querySelectorAll('input, select, textarea')) box.disabled = each.hidden; } };
  one.addEventListener('change', look);
  look();
  return [asks, ...those];
};
export const count = (words, name, max, more = {}) => field(words, name, { type: 'number', min: 0, max, ...more });
const long = (words, name, more = {}) => field(words, name, { rows: 2, maxLength: 2000, ...more }, 'textarea');
/** The tag that Aurora would give it, too. Without one it would keep that of what it began as, and a script would find both */
const named = (name) => name.replace(/<[^>]*>/g, '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toUpperCase().replace(/[^A-Z0-9]+/g, '_').replace(/^_|_$/g, '').slice(0, 32);
const tagged = (words = 'Its tag, for scripts. Without one it gets its own') => field(words, 'tag', { maxLength: 32, pattern: '[A-Za-z0-9_]+' });

const LONG = 12; // so many one sees at once, without a search
let small = null;
/** Only a form with a look needs what draws, so what the forms make of the answers can be tested without a browser */
const pictures = async () => { small ??= new (await import('./pictures.js')).Pictures(null, (key) => lookOf(...key.slice(4).split('/')), () => false); return small; };
const lower = (words) => String(words).toLowerCase();

/** What it is like in the beginning: one of the palette, in the folders in which it lies there. The game has 2755 items, so a long list has a search, and what has a look is seen before it is made */
async function like(kind, words) {
  const { rows } = await read('choices', `palette of ${kind}`), made = pick(words, 'like', []), box = made.querySelector('select');
  if (!rows.length) throw new Error('Neither the game nor this module nor its haks have one to begin with.');
  const folders = () => {
    const groups = new Map();
    for (const [code, title, where = ''] of rows) {
      if (!groups.has(where)) groups.set(where, element('optgroup', undefined, { label: where || 'Without a folder' }));
      groups.get(where).append(element('option', title, { value: code }));
    }
    return [...groups.values()];
  };
  box.append(...folders());
  if (rows.length > LONG) {
    const search = element('input', undefined, { type: 'search', placeholder: `Search in ${rows.length}`, autocomplete: 'off' });
    search.setAttribute('aria-label', `Search: ${words}`);
    box.required = true; // where nothing is called so there is nothing to begin with
    search.addEventListener('input', () => {
      const typed = lower(search.value.trim()), parts = typed.split(/\s+/).filter(Boolean), now = box.value;
      const fits = parts.length ? rows.filter((row) => { const its = lower(row.join(' ')); return parts.every((part) => its.includes(part)); }) : [];
      const near = ([, title]) => (lower(title) === typed ? 0 : lower(title).startsWith(typed) ? 1 : lower(title).includes(typed) ? 2 : 3);
      fits.sort((a, b) => near(a) - near(b));
      const called = Map.groupBy(fits, ([, title]) => title); // the game has nineteen chests that are all called Chest
      box.replaceChildren(...(!parts.length ? folders() : fits.length ? fits.map(([code, title, where]) => element('option', [title, called.get(title).length > 1 && code, where].filter(Boolean).join(' \u00b7 '), { value: code })) : [element('option', 'Nothing is called so.', { value: '' })]));
      box.size = fits.length > 1 ? Math.min(4, fits.length) : 1; // what was found lies open
      box.value = fits[0]?.[0] ?? (parts.length ? '' : now || rows[0][0]);
      box.dispatchEvent(new Event('change'));
    });
    search.addEventListener('keydown', (event) => { if (event.key === 'Enter') event.preventDefault(); }); // it found something, and the rest isn't filled in yet
    box.before(search);
  }
  if (!looks(kind)) return made;
  const its = element('div', undefined, { className: 'begins' }), seen = element('span', undefined, { className: 'likeness' });
  its.append(seen, made);
  let turn = 0;
  const look = async () => {
    const one = turn += 1;
    await new Promise((done) => setTimeout(done, 200)); // whoever goes through the list with the keys waits for no picture on the way
    if (one !== turn || !box.value) return;
    const picture = await pictures().then((its) => its.take(`put:${kind}/${box.value}`)).catch(() => null);
    if (one === turn) seen.replaceChildren(picture ?? sign(kind));
  };
  seen.append(sign(kind));
  box.addEventListener('change', look);
  look();
  return its;
}

/** The classes, those of players first */
async function classes(words) {
  const { rows } = await read('choices', 'classes'), made = pick(words, 'job', [['', 'As that one is']]);
  for (const sort of new Set(rows.map(([, , which]) => which))) {
    const group = element('optgroup', undefined, { label: sort });
    group.append(...rows.filter(([, , which]) => which === sort).map(([value, title]) => element('option', title, { value })));
    made.querySelector('select').append(group);
  }
  return made;
}

/** ask(area): the questions. gives(said): [tool, what it is told] */
export const WIZARDS = {
  creature: { title: 'A new creature', ask: async (area, { factions }) => [field('Their first name', 'name', { required: true, maxLength: 60, placeholder: 'Berta' }), field('and their last name', 'last', { maxLength: 60, placeholder: 'Millwright' }),
    await like('creature', 'They begin as. Looks, clothes and voice are those'), pick('Woman or man', 'gender', [['', 'As that one is'], ['Female', 'Woman'], ['Male', 'Man']]),
    ...only(await classes('What they are'), Boolean, count('and of which level', 'level', 40, { min: 1, placeholder: '1' })),
    pick('Whose side they are on', 'side', [['', 'As that one is'], ...factions.filter((one) => one !== 'PC').map((one) => [one, one])]), tagged('Their tag, for scripts. Without one they get their own')],
  gives: ({ name, last, like: copy, gender, job, level, side, tag }) => ['edit_blueprint', { name, kind: 'creature', copy_of: copy, values: { Tag: tag || named(name), 'Last Name': last ?? '', ...(gender && { Gender: gender }),
    ...(job && { Classes: `${job} ${level || 1}` }), ...(side && { Faction: side }) } }] },
  item: { title: 'A new item', ask: async () => [field('Its name', 'name', { required: true, maxLength: 60, placeholder: 'Lantern of the Deep' }), await like('item', 'It begins as'), long('What one reads about it', 'about', { placeholder: 'It never went out, not even below.' }),
    ...only(tick('Players have to find out first what it is', 'secret'), Boolean, long('What one reads before that', 'before', { placeholder: 'An old lantern. It is cold.' })), count('How much more it costs, in gold', 'dearer', 100000000),
    tick('It can neither be sold nor destroyed', 'plot'), tagged()],
  gives: ({ name, like: copy, about, secret, before, dearer, plot, tag }) => ['edit_blueprint', { name, kind: 'item', copy_of: copy, values: { Tag: tag || named(name), ...(about && { 'Identified Description': about }),
    ...(secret && { Identified: false, 'Unidentified Description': before ?? '' }), ...(dearer && { 'Additional Cost': Number(dearer) }), ...(plot && { 'Plot Item': true }) } }] },
  placeable: { title: 'A new placeable', ask: async (area, { scripts }) => [field('Its name', 'name', { required: true, maxLength: 60, placeholder: 'The iron chest' }), await like('placeable', 'It looks like'),
    ...only(pick('What players can do with it', 'use', [['', 'What they can with that one'], ['see', 'Look at it. It is scenery'], ['open', 'Open it, for things lie in it'], ['click', 'Click it, and a script runs']]), (value) => value === 'click',
      pick('Which script', 'script', [['', 'None yet'], ...scripts.map(([file]) => file.replace(/\.nss$/, '')).map((code) => [code, code])])), long('What one reads about it', 'about', { placeholder: 'Somebody has scratched a name into the lid.' }),
    count('How hard its lock is to pick. Empty: it is not locked', 'hard', 250, { min: 1 }), tagged()],
  gives: ({ name, like: copy, use, script, about, hard, tag }) => ['edit_blueprint', { name, kind: 'placeable', copy_of: copy, values: { Tag: tag || named(name), ...(use && { Static: use === 'see', Useable: use !== 'see', 'Has Inventory': use === 'open' }),
    ...(script && { OnUsed: script }), ...(about && { Description: about }), ...(hard && { Locked: true, 'Can be relocked': true, 'Open Lock DC': Number(hard) }) } }] },
  door: { title: 'A new door', ask: async () => [field('Its name', 'name', { required: true, maxLength: 60, placeholder: 'The iron door' }), await like('door', 'It looks like'),
    ...only(pick('Is it locked?', 'lock', [['', 'No'], ['pick', 'Yes, and somebody skilled can pick the lock'], ['key', 'Yes, and only its key opens it']]), Boolean, count('How hard the lock is to pick', 'hard', 250, { placeholder: '20' }),
      field('The tag of its key', 'key', { maxLength: 32, placeholder: 'IRON_KEY' })), tagged()],
  gives: ({ name, like: copy, lock, hard, key, tag }) => {
    if (lock === 'key' && !key) throw new Error('Which key opens it? Write the tag of the key');
    return ['edit_blueprint', { name, kind: 'door', copy_of: copy, values: { Tag: tag || named(name), ...(lock && { Locked: true, 'Can be relocked': true }), ...(lock === 'pick' && { 'Open Lock DC': Number(hard ?? 20) }),
      ...(lock === 'key' && { 'Key required to unlock or lock': true }), ...(lock && key && { 'Key Tag': key }) } }];
  } },
  merchant: { title: 'A new shop', ask: async () => [field('Its name', 'name', { required: true, maxLength: 60, placeholder: 'The Copper Kettle' }), await like('merchant', 'It begins with the wares of'),
    count('What it asks, in percent of what a thing is worth', 'asks', 10000, { value: 120 }), count('What it pays for what players bring, in percent', 'pays', 10000, { value: 40 }),
    count('How much gold it has. Empty: as much as it needs', 'gold', 100000000), tick('It buys stolen goods, too', 'stolen'), tagged()],
  gives: ({ name, like: copy, asks, pays, gold, stolen, tag }) => ['edit_blueprint', { name, kind: 'merchant', copy_of: copy, values: { Tag: tag || named(name), ...(asks && { 'Sell Mark Up': Number(asks) }), ...(pays && { 'Buy Mark Down': Number(pays) }),
    'Gold Amount': gold ? Number(gold) : -1, 'Buy Stolen Goods': stolen } }] },
  waypoint: { title: 'A new waypoint', ask: async () => [field('Its name', 'name', { required: true, maxLength: 60, placeholder: 'By the old well' }), tagged('Its tag, by which scripts, walks and doors find it. Without one it gets its own'),
    field('What players read at this spot of their map. Empty: nothing', 'note', { maxLength: 200, placeholder: 'The old well' }), await like('waypoint', 'You see it here as')],
  gives: ({ name, like: copy, tag, note }) => ['edit_blueprint', { name, kind: 'waypoint', copy_of: copy, values: { Tag: tag || named(name), ...(note && { 'Map Note Text': note, 'Waypoint Contains a Map Note': true, 'Map Note Enabled': true }) } }] },
  sound: { title: 'A new sound', ask: async () => [field('Its name', 'name', { required: true, maxLength: 60, placeholder: 'The brook' }), field('What one hears', 'what', { required: true, maxLength: 200, placeholder: 'a small waterfall' }),
    pick('How often', 'often', [['on and on', 'On and on'], ['now and then', 'Now and then'], ['for scripts', 'Only when a script plays it']]), pick('When', 'when', [['', 'Always'], ['by day', 'By day'], ['at night', 'At night']]),
    pick('How loud', 'loud', [['', 'As it should be'], ['loud', 'Loud'], ['quietly', 'Quietly'], ['very quietly', 'Very quietly']]), count('How far away one hears it, in meters', 'far', 200, { min: 1, placeholder: '15' })],
  gives: ({ name, what, often, when, loud, far }) => ['make_sound', { name, what: [what, often, when, loud, far && `heard ${far} m far`].filter(Boolean).join(', ') }] },
  trigger: { title: 'A new trigger', ask: async (area, { scripts }) => {
    return [field('Its name', 'name', { required: true, maxLength: 60, placeholder: 'At the altar' }),
      pick('What happens when somebody walks in', 'script', [['', 'Nothing yet'], ...scripts.map(([file]) => file.replace(/\.nss$/, '')).map((code) => [code, `The script ${code}`])]), tagged('Its tag, for scripts'),
      ...only(tick('It is a trap', 'trap'), Boolean, count('How hard the trap is to find', 'find', 250, { placeholder: '20' }), count('How hard it is to take apart', 'apart', 250, { placeholder: '20' })), await like('trigger', 'It begins as')];
  },
  gives: ({ name, like: copy, script, tag, trap, find, apart }) => ['edit_blueprint', { name, kind: 'trigger', copy_of: copy, values: { Tag: tag || named(name), ...(script && { OnEnter: script }),
    ...(trap && { 'Trigger Type': 'Trap', 'Is Trapped': true, Detectable: true, Disarmable: true, 'Detection DC': Number(find ?? 20), 'Disarm DC': Number(apart ?? 20) }) } }] },
  encounter: { title: 'A new encounter', ask: async () => {
    const how = pick('Where they come', 'how', [['draw', 'I draw on the ground where it lies'], ['say', 'I say it in words']]);
    const mine = [field('Its name', 'name', { required: true, maxLength: 60, placeholder: 'Wolves by the road' }), field('Who comes, as they are called in the palette. (single): only one of that kind', 'those', { required: true, maxLength: 300, placeholder: 'Wolf, Dire Wolf (single)' }),
      count('How many at least', 'least', 64, { min: 1, value: 1 }), count('and at most', 'most', 64, { min: 1, value: 4 }), tick('They come again when somebody walks in later', 'again_too'), await like('encounter', 'It begins as')];
    const words = [field('Who comes', 'who', { required: true, maxLength: 200, placeholder: 'four wolves and a big one' }), field('Where. Something that stands there, or a room', 'where', { required: true, maxLength: 120, placeholder: 'at the bridge' }),
      pick('When', 'when', [['', 'At any time'], ['only at night', 'Only at night'], ['only by day', 'Only by day']]), count('Minutes until they come again. Empty: only once', 'again', 1440)];
    return [...only(how, (value) => value === 'draw', ...mine), ...only(how, (value) => value === 'say', ...words).slice(1)];
  },
  gives: ({ how, name, like: copy, those, least, most, again_too: more, who, where, when, again }, area) => (how === 'say'
    ? ['make_encounter', { area, what: [`${who} ${where}`, when, again ? `comes back after ${again} minutes` : 'only once'].filter(Boolean).join(', ') }]
    : ['edit_blueprint', { name, kind: 'encounter', copy_of: copy, values: { Creatures: those, 'Minimum Creatures': Math.min(Number(least ?? 1), Number(most ?? 4)), 'Maximum Creatures': Number(most ?? 4), 'Spawn Option': more ? 'Continuous' : 'Single Shot', 'Encounter Respawns': Boolean(more) } }]) },
};

/** -> what is to be done with their answers, or null after "Not now". held: what they have chosen in the palette, so they begin with that */
export async function wizard(kind, area, module, held) {
  const { title, ask, gives } = WIZARDS[kind], asks = await ask(area, module), box = asks.map((one) => one.querySelector('[name=like]')).find(Boolean);
  if (held && [...box?.options ?? []].some(({ value }) => value === held)) { box.value = held; box.dispatchEvent(new Event('change')); }
  const said = await filled(title, 'Make it', ...asks);
  return said && { name: said.name ?? said.who, given: gives(said, area) };
}

/** The answers about a shop as one sentence, for make_shop */
export const sells = (who, area, said) => ({ area, what: [`${who} sells ${said.sells}`, said.level && `for level ${said.level}`, said.dear, said.open, said.stolen && 'buys stolen goods'].filter(Boolean).join(', ') });

/** Whoever is chosen opens a shop -> what make_shop is told, or null */
export async function opensShop(who, area) {
  const said = await filled(`${who} opens a shop`, 'Open it', field('What they sell', 'sells', { required: true, rows: 2, maxLength: 400, placeholder: 'weapons, armor and ten healing potions' }, 'textarea'),
    count('For players of which level. Empty: as the area is', 'level', 40, { min: 1 }), pick('How dear', 'dear', [['', 'As usual'], ['20 percent cheaper', 'A little cheaper'], ['50 percent dearer', 'Dear']]),
    pick('When it is open', 'open', [['', 'Always'], ['open from 8 to 18', 'By day, from 8 to 18'], ['open from 20 to 4', 'At night, from 20 to 4']]), tick('They buy stolen goods, too', 'stolen'));
  return said && sells(who, area, said);
}
