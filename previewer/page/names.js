// What the movements of the game are called on the page, the most telling ones first. All others keep the name they have in the file.
const EACH = [
  ['Stands', 'pause1 cpause1 default'], ['Stands at ease', 'pause2'], ['Walks', 'walk cwalk'], ['Runs', 'run crun'], ['Talks', 'tlknorm'], ['Talks loudly', 'tlkforce'], ['Pleads', 'tlkplead'], ['Laughs', 'tlklaugh'],
  ['Greets', 'greeting'], ['Bows', 'bow'], ['Salutes', 'salute'], ['Taunts', 'taunt ctaunt'], ['Cheers', 'victoryfr'], ['Drinks', 'drink'], ['Reads', 'read'], ['Looks around', 'lookfar chturnl'], ['Sits', 'sit'],
  ['Sits on the ground', 'sitcrossps'], ['Kneels', 'kneel'], ['Meditates', 'meditate'], ['Prays', 'worship'], ['Gathers magic', 'conjure1 cconjure1'], ['Casts', 'castoutlp ccastoutlp'], ['Is ready', 'creadyr'],
  ['Strikes left', 'ca1slashl'], ['Strikes right', 'ca1slashr'], ['Thrusts', 'ca1stab'], ['Bites', 'ccloseh'], ['Reaches', 'creach'], ['Parries', 'cparryr'], ['Shoots', 'bowshot xbowshot'], ['Aims', 'bowrdy xbowrdy'], ['Throws', 'throwr'],
  ['Dodges', 'dodges cdodges'], ['Is hit', 'damages cdamages damage'], ['Falls', 'kdbck ckdbck'], ['Gets up', 'gustandb cgustandb'], ['Dies', 'kdbckdie ckdbckdie die'], ['Is dead', 'dead deadbck cdead'],
  ['Opens', 'close2open opening1'], ['Is open', 'open opened1'], ['Closes', 'open2close closing1'], ['Is closed', 'close closed'], ['Goes on', 'off2on'], ['Is on', 'on'], ['Goes off', 'on2off'], ['Is off', 'off'], ['Is used', 'use'],
  ['Opens inwards', 'opening2'], ['Appears', 'cappear appear'], ['Vanishes', 'cdisappear disappear'],
];
const ARMS = [['Is ready', 'readyr'], ['Strikes left', 'slashl'], ['Strikes right', 'slashr'], ['Thrusts', 'stab'], ['Strikes high', 'closeh'], ['Parries', 'parryl']];

const words = new Map();
for (const [word, names] of EACH) for (const name of names.split(' ')) words.set(name, word);
for (const kind of ['nw', '1h', '2h', '2w', 'pl']) for (const [word, name] of ARMS) words.set(kind + name, word);
const order = [...words.keys()];

export const called = (name) => words.get(name) ?? name;
/** The names of a model's movements: first those with a word of their own */
export const sorted = (names) => {
  const known = names.filter((name) => words.has(name)).sort((a, b) => order.indexOf(a) - order.indexOf(b));
  return { known, others: names.filter((name) => !words.has(name)).sort() };
};
