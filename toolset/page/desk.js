// The page of the toolset: which module is open, what is chosen in it, and what is shown of that at the left, in the middle and at the right
import { Acts } from './acts.js';
import { AgentBar } from './agentbar.js';
import { Ahead } from './ahead.js';
import { Aim } from './aim.js';
import { BESIDE, Beside, between, cameOver, goesOver } from './beside.js';
import { Everywhere } from './everywhere.js';
import { RightClick } from './rightclick.js';
import { roomy, sides } from './sides.js';
import { Layers } from './layers.js';
import { BOOKS, Menus, book, rows } from './menus.js';
import { letters, sized } from './size.js';
import { Check } from './check.js';
import { Fields, forget } from './fields.js';
import { joins } from './leads.js';
import { files } from './files.js';
import { commands } from './commands.js';
import { buttons as crewButtons } from './crew.js';
import { first } from './first.js';
import { gallery } from './gallery.js';
import { handOver, show } from './handover.js';
import { haks } from './haks.js';
import { Hands } from './hands.js';
import { BUNCH, MOST, alike, asSet, flipped, toggled } from './many.js';
import { Middle } from './middle.js';
import { Narrow, small } from './narrow.js';
import { Palette, kit } from './palette.js';
import { foreign } from './foreign.js';
import { field, filled, newArea, newFaction, newScript, newTalk } from './newarea.js';
import { Play } from './play.js';
import { Preview } from './preview.js';
import { Script } from './script.js';
import { onceItDraws } from '../view/world.js';
import { $, GONE, ME, call, during, element, notice, quieten, read, reply, several } from './small.js';
import { door } from './onphone.js';
import { OwnHak } from './ownhak.js';
import { Tables } from './tables.js';
import { Steer } from './steer.js';
import { Talk } from './talk.js';
import { OwnWin, newWindow } from './ownwin.js';
import { Tree, nodes } from './tree.js';
import { quest, shortly } from './questform.js';
import './speaking.js';
import { WIZARDS, opensShop, wizard } from './wizards.js';
import { trying } from './trying.js';
import { ways } from '../view/wikipage.js';

try { sessionStorage.removeItem('tries'); } catch { /* see index.html */ }
const LOOKS = new Set(['utc', 'uti', 'utp', 'utd']); // blueprints that one can look at
const READS = new Set(['utm', 'ute']); // and those that are a list of others
let module = null;
let chosen = '';
let middle = null;
let hands = null;
let steer = null;
let play = null;
let ahead = null;

const wrong = (err) => notice(err.message, { bad: true, long: 12000 });
const has = (key) => tree.way(key.startsWith('tile:') ? rowOf(key) : key).length > 0;
const tree = new Tree($('tree'), (key, more) => { if (!key.startsWith('area:')) hands?.free(); (more ? picked(key, more) : alone(key, true)).catch(wrong); }); // into another area one takes along what hangs at the mouse
const palette = new Palette((one) => { preview.front(false); hold(one).catch(wrong); });
const acts = new Acts(does, (key) => tree.way(key).at(-1)?.many ?? 0, (who, area) => shop(who, area).catch(wrong), (who) => questing(who).catch(wrong), (key, title) => joins(key, title, (...one) => fields.pick(...one), does).catch(wrong),
  (title) => crewButtons(module?.crew, title, crewed), () => besides());
const fields = new Fields($('right'), change, (...its) => acts.of(...its));
const preview = new Preview();
const narrow = new Narrow(() => preview.front(false));
/** What an agent has to know of this window to understand "this" and "here" */
const agentBar = new AgentBar({ rest: () => $('view').focus(), about: () => {
  const area = middle?.area ?? '', of = (key) => { const { title = '' } = nodeOf(key) ?? {}; return /^thing:/.test(key) ? `${title} (${key.slice(6).replace('/', ' > ')})` : `${title || key} (${key})`; };
  return { module: module?.name ?? '', area: module?.areas.find(({ code }) => code === area)?.title ?? '', stands: play?.on ? play.at.slice(0, 2) : null, chosen: (middle?.many.length ? middle.many : bunch.length ? bunch : [chosen]).filter((key) => key && !/^(area|module)/.test(key)).map(of) };
} });
tree.added = (key) => ({ areas: another, talks: talking, scripts: scripting, quests: questing, windows: windowing, factions: siding })[key]().catch(wrong);
const talk = new Talk($('read'), { go: (key) => choose(key, true).catch(wrong), does: (...step) => does(...step), has: (key) => tree.way(key).length > 0 });
const ownWin = new OwnWin($('read'), { go: (key) => choose(key, true).catch(wrong), does: (...step) => does(...step), has: (key) => tree.way(key).length > 0 });
const itsHaks = () => during('Looking into your hak folder', haks(more, tables, boxes, reread)).catch(wrong);
const steps = { go: (key) => choose(key, true).catch(wrong), does: (...step) => more(...step), back: itsHaks };
const tables = new Tables($('read'), steps);
const boxes = new OwnHak(steps);
const script = new Script($('read'), { does: (...step) => does(...step),
  opens: (name, line) => (has(`script:${name}.nss`) ? choose(`script:${name}.nss`, true).then(() => script.go(line)) : elsewhere(name, null, false, line)),
  finds: (word) => { if (word) side('tree').then(() => { $('search').value = word; $('search').dispatchEvent(new Event('input')); }).catch(wrong); } });
Object.assign(fields, { goes: (key, line) => choose(key, true).then(() => { if (line) script.go(line); }).catch(wrong), go: (key, hang, asks) => (key.startsWith('script:') && !has(key) ? elsewhere(key.slice(7, -4), hang, asks) : choose(key, true)).catch(wrong), has, begins: async (field) => (await scripting(field.label === 'Appears When', false))?.name });

// ---- two areas beside each other, see beside.js ---------------------------------------------
document.documentElement.toggleAttribute('data-beside', Boolean(BESIDE));
if (BESIDE) document.querySelector('link[href$="narrow.css"]').disabled = true; // the frame is as narrow as a phone, and none
let other = null; // what the other page has just told, and need not hear again
const told = {
  ready: () => { tell({ kept: hands.kept && goesOver(hands.kept), hold: hands.held && goesOver(hands.held) }); if (beside.has(shownFor(chosen)[1])) tell({ choose: chosen, many: middle.many }); },
  chosen: (key, { many = [] }) => {
    const now = async () => {
      if (!has(key)) return;
      middle.many = many.length > 1 ? many : [];
      called = middle.many.map(nameOf);
      bunch = [];
      await choose(key);
    };
    (has(key) ? now() : inRow(now)).catch(wrong); // what is new there is known here only after the change
  },
  choose: (key, { many = [], go }) => { chosen = key; middle.many = many; middle.choose(key, go); if (key) showFields(key).catch(() => {}); },
  hold: (one) => { if (one) hands.take(cameOver(one)).catch(wrong); },
  kept: (one) => { hands.carried = cameOver(one); },
  free: () => { hands.empty(); if (!BESIDE) palette.free(); },
  changed: () => inRow(() => during('Showing what is new', renewed(false))).catch(wrong),
  arrange: (how) => hands.many.arrange(how).catch(wrong),
  key: (key) => document.body.dispatchEvent(new KeyboardEvent('keydown', { ...key, bubbles: true })),
};
/** One after the other, and nothing of it goes back to where it came from */
function hears(what) {
  if (!hands) return;
  for (const [name, value] of Object.entries(what)) if (name in told) { other = name; try { told[name](value, what); } finally { other = null; } }
}
const beside = BESIDE ? { area: '', has: () => false, lists: () => {}, hide: () => {}, tell: () => {} } : new Beside({ heard: hears, areas: () => module?.areas ?? [], closed: () => { if (!chosen.startsWith('thing:')) return; const [, area] = shownFor(chosen); if (middle.key !== area) choose(`area:${middle.area}`).catch(wrong); },
  swap: (code) => { const here = middle.area; beside.hide(); alone(`area:${code}`).then(() => beside.show(here)).catch(wrong); } });
let last = ''; // the area that was in the middle before this one
/** The area that one looked at before comes beside this one, or goes away again */
function besides() {
  const all = () => { if (chosen.startsWith('area:')) requestAnimationFrame(() => { middle.world.fit(); middle.home(); }); }; // the picture has another shape now
  if (beside.area) { beside.hide(); all(); return; }
  const others = module.areas.filter(({ code }) => code !== middle.area);
  if (others.length) { beside.show((others.find(({ code }) => code === last) ?? others[0]).code); all(); } else notice('There is no other area yet. "New area" in the bar makes one.');
}
small.addEventListener('change', () => { if (small.matches) beside.hide(); });
const upward = BESIDE ? between(() => window.parent, hears) : null;
const QUIET = { hold: ['hold', 'free'], free: ['free'], choose: ['choose', 'chosen'], chosen: ['choose'], changed: ['changed'], key: ['key'] }; // what comes of each by itself, and the other has it already
const tell = (what) => { if (!QUIET[other]?.some((name) => name in what)) (upward ?? beside.tell)(what); };

/** The row at the left that a key belongs to: a line has none of its own */
const rowOf = (key) => (key.split('/')[1] === 'start' ? 'module' : key.startsWith('line:') ? `talk:${key.slice(5).split('/')[0]}` : key.startsWith('part:') ? `window:${key.slice(5).split('/')[0]}` : key.startsWith('tile:') ? `area:${key.slice(5).split('/')[0]}` : key);
const nodeOf = (key) => { const node = tree.way(rowOf(key)).at(-1); return /^(line|part):/.test(key) ? { where: node?.title } : node; };
const texts = new Everywhere(tree, { go: (key, line) => choose(key, true).then(() => { if (line) script.go(line); }).catch(wrong), named: (key) => tree.way(rowOf(key)).at(-1)?.title ?? '', does: (...step) => does(...step) });
const check = new Check((key, tiles = []) => choose(key, true).then(() => { if (tiles.length) { hands.ground.shown(tiles); middle.over(tiles); } }).catch(wrong), (key) => tree.way(key), (which, hand, loses) => {
  const mend = async () => { if (await does('triage', { mend: which }, hand)) await check.look().catch(wrong); };
  if (!loses) return mend();
  return show('Shall this be mended?', [element('p', loses), element('p', 'Undo takes it back.', { className: 'word' })], [['No', null], ['Yes, mend it', mend, true]]); // something goes with it that nobody can bring back later
});

check.respell = async (values, words) => { if (await does('set_properties', { what: 'spelling', values }, words)) await check.look().catch(wrong); };

/** What the middle shows for a key: [how, of what] */
function shownFor(key) {
  const [kind, code = ''] = [key.slice(0, key.indexOf(':')), key.slice(key.indexOf(':') + 1)];
  if (['thing', 'tile'].includes(kind)) return ['look', `area:${code.split('/')[0]}`];
  if (kind === 'area') return ['look', key];
  if (kind === 'blueprint') return LOOKS.has(code.slice(-3)) ? ['look', key] : READS.has(code.slice(-3)) ? ['page', key] : [];
  if (['talk', 'line'].includes(kind)) return ['talk', rowOf(key)];
  if (['window', 'part'].includes(kind)) return ['own', rowOf(key)];
  if (kind === 'table') return ['table', key];
  return kind === 'script' ? ['script', key] : kind === 'quest' ? ['page', key] : [];
}

/** What is chosen by now, one or several */
const these = () => (middle?.many.length ? middle.many : chosen.startsWith('thing:') ? [chosen] : []);

let bunch = []; // several whole areas, or several blueprints

/** A click at the left with Ctrl ("one") or Shift ("all" up to there) */
const picked = (key, more) => (/^(area|blueprint):/.test(key) ? bundle(more === 'all' ? tree.upTo(key) : flipped(bunch.length ? bunch : [chosen], key), key) : gather(more === 'all' ? tree.upTo(key) : toggled(these(), key), true));

async function bundle(keys, key) {
  const those = alike(keys, key).filter((one) => tree.way(one).length);
  if (those.length > BUNCH) notice(`${BUNCH} at once are the most, and these are ${those.length}. So the first ${BUNCH} are chosen.`, { long: 8000 });
  bunch = those.length > 1 ? those.slice(0, BUNCH) : [];
  await choose(bunch.includes(key) ? key : those.at(-1) ?? key, true);
}

/** Only this one, also if it was one of several */
function alone(key, go = false) {
  bunch = [];
  if (middle) middle.many = [];
  return choose(key, go);
}

/** Several things of one area at once */
async function gather(keys, go = false) {
  const area = keys.at(-1)?.split('/')[0], those = keys.filter((key) => key.split('/')[0] === area && tree.way(key).length);
  if (those.length > MOST) notice(`${MOST} at once are the most, and these are ${those.length}. So the first ${MOST} are chosen.`, { long: 8000 });
  if (those.length < 2) return alone(those[0] ?? `area:${middle.area}`, go);
  middle.many = those.slice(0, MOST);
  called = middle.many.map(nameOf);
  await choose(middle.many.at(-1), go);
}
const nameOf = (key) => { const { title, tag } = tree.way(key).at(-1) ?? {}; return `${title}|${tag}`; };
let called = []; // what they were called when they were chosen: by a change of somebody else a number can be that of another one

function showFields(key) {
  if (key.startsWith('table:')) { fields.clear(); return tables.its && tables.name === key.slice(6) ? tables.tell() : Promise.resolve(); }
  if (bunch.length > 1) {
    const away = () => does('do_steps', { steps: bunch.map((one) => ({ tool: 'edit_blueprint', name: one.slice(10, -4), kind: tree.way(one).at(-1).icon, values: { Remove: true } })) }, `${bunch.length} blueprints taken away`);
    return fields.bunch(bunch.map(nodeOf), (one) => bundle(flipped(bunch, one), bunch.find((other) => other !== one)).catch(wrong), (one) => alone(one, true).catch(wrong), bunch[0].startsWith('blueprint:') ? () => away().catch(wrong) : null);
  }
  if (!(middle?.many.length > 1)) return fields.show(rowOf(key) === 'module' ? 'module' : key, nodeOf(key));
  return fields.many(middle.many.map(nodeOf), (one) => gather(toggled(middle.many, one)).catch(wrong), (one) => alone(one, true).catch(wrong), (how) => (beside.has(shownFor(chosen)[1]) ? tell({ arrange: how }) : hands.many.arrange(how).catch(wrong)), () => keepSet().catch(wrong));
}

/** On a narrow screen one is led to what was chosen. Who picks several stays where the next one is */
const leads = (key) => { if (!(several.on && /^(thing|area|blueprint):/.test(key))) narrow.to(shownFor(key).length && !key.startsWith('tile:') ? 'middle' : 'right'); }; // of a tile only its settings are of use

/** go: it was chosen somewhere else than in the picture, so the camera goes there */
async function choose(key, go = false) {
  if (BESIDE) { // here is only the picture
    const mine = shownFor(key)[1] === `area:${BESIDE}`;
    if (mine) {
      chosen = key;
      if (!middle.many.includes(key)) middle.many = [];
      showFields(key).catch(() => {}); // nobody sees them here, and the menu of the right button goes by them
      if (middle.key !== `area:${BESIDE}`) await middle.show(`area:${BESIDE}`);
      middle.choose(key, go);
    }
    if (document.documentElement.dataset.ready) tell({ chosen: key, many: mine ? middle.many : [] }); // the area with which it begins was chosen by nobody, and the settings stay with what is chosen there
    return;
  }
  if (key !== chosen) await script.leave(); // what was written there goes into the module first
  chosen = key;
  if (middle && !middle.many.includes(key)) middle.many = [];
  if (!bunch.includes(key)) bunch = [];
  tree.many = bunch.length ? bunch : middle?.many ?? [];
  preview.front(false);
  tree.choose(rowOf(key));
  showFields(key).catch((err) => { if (!err.message.includes("isn't in the module any more")) wrong(err); }); // Undo was quicker, and shows by itself what is left
  const [how, what] = shownFor(key);
  if (go) leads(key);
  if (how === 'page') await during('Reading', middle.page(what, (one) => choose(one, true).catch(wrong)));
  else if (how === 'talk') await lines(key);
  else if (how === 'own') await itsParts(key);
  else if (how === 'script') await code(key);
  else if (how === 'table') await sheet(key);
  else if (how && beside.has(what) && middle.key.startsWith('area:') && middle.key !== what) {
    middle.choose('');
    tell({ choose: key, many: middle.many, go });
  } else if (how) {
    if (beside.area) tell({ choose: '' });
    if (middle.key !== what) {
      if (hands?.held?.kind === 'ground' || hands?.corners.one) hands.free(); // another place has another ground
      if (middle.area && what !== `area:${middle.area}`) last = middle.area;
      await during('Drawing. The first time a place takes a moment', middle.show(what));
      if (!$('palette').hidden) await palette.ground(middle.area);
    }
    if (what.startsWith('area:')) ahead.want(what);
    if (chosen === key) middle.choose(key, go);
  }
}

/** The lines of a talk in the middle, with the chosen one. anew: something was changed in it -> the key of the line, or of what is still there of the way to it */
async function lines(key, anew = false) {
  const [row, way = ''] = [rowOf(key), key.startsWith('line:') ? key.split('/')[1] : ''];
  middle.sheet(row, tree.way(row).at(-1)?.title ?? row, `Conversation: ${row.slice(5, -4)}`);
  talk.owner = [tree.way(row).at(-1)?.title].find((title) => title !== row.slice(5, -4)); // the tree calls it after whoever says it, if there is somebody
  const now = await during('Reading', talk.show(row.slice(5), way, anew));
  document.documentElement.dataset.shown = now;
  return now;
}

/** A window of the module's own in the middle, with the chosen part. As lines() does it */
async function itsParts(key, anew = false) {
  const row = rowOf(key);
  middle.sheet(row, tree.way(row).at(-1)?.title ?? row, `Window in the game: ${row.slice(7, -4)}`);
  const now = await during('Reading', ownWin.show(row.slice(7), key.startsWith('part:') ? key.split('/')[1] : '', anew));
  document.documentElement.dataset.shown = now;
  return now;
}

/** A script in the middle, to be written */
async function code(key) {
  middle.sheet(key, tree.way(key).at(-1)?.title ?? key, 'Script');
  await during('Reading', script.show(key.slice(7)));
  document.documentElement.dataset.shown = key;
}

/** A table of the game in the middle. What its rows mean stands at the right */
async function sheet(key) {
  middle.sheet(key, key.slice(6), 'Table');
  await during('Reading', tables.show(key.slice(6)));
  $('title').textContent = tables.its.title ?? key.slice(6);
  $('said').textContent = tables.its.about || 'Table';
  document.documentElement.dataset.shown = key;
}

/** What can be undone, and whether somebody else has written the module */
function state({ undo, redo, elsewhere }) {
  for (const [id, words, keys] of [['undo', undo, 'Ctrl+Z'], ['redo', redo, 'Ctrl+Y']]) {
    $(id).disabled = !words;
    $(id).title = words ? `${id === 'undo' ? 'Undo' : 'Redo'}: ${words} (${keys})` : '';
  }
  $('elsewhere').hidden = !elsewhere;
}

/** Who works where is another now: the tree shows it, and the buttons of an area that is chosen */
async function crewed(crew) {
  module.crew = crew ?? (await read('now')).crew;
  tree.show(module);
  if (!crew && chosen.startsWith('area:')) await showFields(chosen);
}

async function known() {
  module = await read('module');
  document.title = `${module.title || module.name} - Toolset`;
  $('module').replaceChildren(element('b', module.title || module.name), ` ${module.file}`);
  state(module);
  middle?.start(module.start);
}

/** After a change: the tree, the picture and the settings show what is in the module now. Until all three do, it stands above that something is at work */
const renew = () => during('Showing what is new', renewed());
let misses = 0; // how often one after the other it couldn't be read
async function renewed(says = true) {
  try {
    await renewal();
    misses = 0;
  } catch (err) { // the engine has told what is new, and won't again: the next turn of comesIn tries it once more
    misses += 1;
    stale = misses < 5;
    throw err;
  }
  if (says) tell({ changed: true });
}
async function renewal() {
  stale = false;
  forget();
  check.changed();
  await known();
  beside.lists();
  if (BESIDE) {
    tree.show(module);
    if (!has(`area:${BESIDE}`)) return; // it was taken away, and this frame goes, too
    await middle.show(`area:${BESIDE}`);
    middle.choose(has(chosen) ? chosen : '');
    return;
  }
  if (middle.many.length || bunch.length) tree.fill(nodes(module)); // before their names are compared
  bunch = bunch.filter((key) => tree.way(key).length);
  if (middle.many.some((key, n) => nameOf(key) !== called[n])) middle.many = [];
  tree.many = bunch.length ? bunch : middle.many;
  tree.show(module);
  if (chosen.startsWith('table:')) return sheet(chosen);
  if (!tree.way(rowOf(chosen)).length) return choose(module.areas.length ? `area:${module.areas[0].code}` : 'module', true);
  if (tree.key !== rowOf(chosen)) tree.choose(rowOf(chosen)); // what was taken away gives way to its area
  const [how, what] = shownFor(chosen);
  if (how === 'look' && beside.has(what) && middle.area && middle.area !== beside.area) await middle.show(`area:${middle.area}`); else if (how === 'look') { await middle.show(what); middle.choose(chosen); } else if (how === 'talk') chosen = await lines(chosen, true); else if (how === 'own') chosen = await itsParts(chosen, true); else if (how === 'script') await code(chosen); else if (how) await middle.page(what, (one) => choose(one, true).catch(wrong));
  try { await showFields(chosen); } catch (err) { if (!chosen.startsWith('tile:') || !err.message.includes("isn't in the module any more")) throw err; await choose(rowOf(chosen)); } // the area is smaller now
}

const spoken = (value) => (value === true ? 'yes' : value === false ? 'no' : String(value).length > 60 ? `${String(value).slice(0, 57)}...` : String(value));

/** A person has set something. It is written at once, and what the engine says besides is shown */
function change({ title, tool, given }, field, values) {
  const hand = field.hand ?? `${title}, ${Object.entries(values).map(([name, value]) => `${field.title ?? name}: ${spoken(field.colors ? value.replace(/<\/?#?\w*>/g, '') : value)}`).join(', ')}`;
  if (given.each) return does(tool, { steps: given.each.map((one) => (one.tool ? { ...one, values } : { tool: 'set_properties', what: one, values })) }, hand); // several things, and one step
  return does(tool, field.more ? { ...given, ...field.more } : { ...given, values }, hand);
}

/** One step of a person in the module -> whether it was done. fresh: what is new by it is chosen then, or what this says of the answer; 'seen': they have seen it before, so only what was left out is told. Steps wait for each other, however quickly they come */
function does(tool, given, hand, fresh = false) {
  return inRow(() => done(tool, given, hand, fresh));
}

const SEEN = /^(?:Step \d+: )?([^:]+ \([\w-]+\)\.$|All \d+ steps done|(Set and saved|Saved [\w-]+|OK): |OK, as planned|Placed in .* nothing more to do|It is in the working copy |.+: \d+ in \S+ already, at |Made as shown: |Written into |.+ is now one of the haks of the module, |To change it: |To place: |\d+ placed cop(y|ies) of )/; // an agent has to read it, but who is here sees it

const HEAR = /not used|not understood|leads? nowhere|\b(LOOK|NOT|NO ROOM|LEFT OUT|FAILED)\b/;
const AGENTS = /\b(area_map|describe_tile\w*|where_fits|shape_terrain|verify_\w+|plan_only|find_(?:sounds|blueprints)|make_(?:person|monster|thing)|close_toolset|add_haks)\b/;
const TOOLS = /\b(new_area|link_areas|find_blueprints|set_properties|add_haks|make_[a-z]+)\b/;

/** What a person has to hear of an answer: what was left out or needs their eye, and nothing about how an agent goes on */
const heard = (said) => said.split('\n').flatMap((line) => line.split(/(?<=[^\d]\.) /).filter((one) => HEAR.test(one.replace(/^Not /, 'not ')) && !TOOLS.test(one))).join('\n');

/** What the engine wants the user to know before anything else, such as who else works in that area */
const forUser = (said) => said.split('\n').filter((line) => line.startsWith('Tell the user: ')).map((line) => line.slice(15).replace(/^./, (first) => first.toUpperCase()));

/** The same words without the sentences that tell an agent which tool comes next. A line that is nothing else stays */
const forPeople = (said) => said.replace(/^(There is no \w+ \w+ yet): write_\w+ makes it$/gm, '$1').split('\n').map((line) => line.split(/(?<=[^\d]\.) /).filter((one) => !TOOLS.test(one)).join(' ') || line).join('\n');

/** Why something wasn't done, for a person: they see which tiles are meant, and an agent's way out is none of theirs */
const plainly = (why) => why.replace(/\n+All about this tool:.*$/s, '').replace(/^Step \d+: /, '').replace(/tile \(\d+, \d+\): ([^;.]+)(?:; tile \(\d+, \d+\): \1)*/g, '$1').replace(/^Nothing was placed\. '(?:[^']+ > )?([^']+)': .*? can't stand at tile \(\d+, \d+\) with \d turns: /, "$1 can't stand there: ").replace(/ (?:Nearest places where it fits|It fits nowhere).*$/s, '')
  .split(/(?<=[.?!]) /).filter((one, n) => !n || !AGENTS.test(one)).join(' ');

async function done(tool, given, hand, fresh) {
  const had = new Set(tree.keys());
  let [theirs, worked, said] = [false, true, ''];
  quieten(); // what went wrong before is over
  try {
    said = await during('Writing it into the module', call(tool, given, hand === undefined ? { first: true } : { hand }));
    worked = !/^(STOPPED at step|Step \d+: NOT DONE|NOT PLACED|FAILED|LEFT OUT|NOTHING WAS CHANGED)/m.test(said);
    theirs = said.includes('An agent has changed this module: '); // it was quicker than our look at it
    const more = tool === 'make_hak' ? said.split('\n').filter((line) => /ready for the game/.test(line)).join('\n') : ['make_script', 'change_2da'].includes(tool) ? '' : fresh === 'seen' ? heard(said) : tool === 'make_quest' ? shortly(said) : tool === 'triage' ? said.split('\n').filter((line) => /^(NOT MENDED|NOTHING)\b/.test(line)).join('\n') : ['new_area', 'shape_terrain'].includes(tool) || /^\d+ doors? in .+ leads? nowhere/m.test(said) ? heard(said) : said.split('\n').filter((line, n, all) => line.trim() && !SEEN.test(line) && !(/^(Made|Changed) '/.test(line) && all.slice(n + 1).some((later) => /^(Made|Changed) '/.test(later)))).join('\n');
    const rest = more.split('\n').filter((line) => line && !line.startsWith('Tell the user: ')), all_ = [...forUser(said), ...rest].join('\n');
    const same = given.things?.length === 1 && said.match(/^OK: \w+ (.+) at \([^)]*\) m, which stood there already$/m)?.[1]; // all is well for an agent that calls twice. Who clicks sees nothing happen
    if (same) notice(`${same} stands there already. A little beside it there is room for one more.`);
    else if (all_) notice(forPeople(all_).replace(/ Tell the user\.$/gm, ''), { bad: !worked, long: Math.min(15000, 4000 + all_.length * 40) });
  } catch (err) {
    wrong(new Error(plainly(err.message)));
    hands.ground.refused(err.message);
    worked = false;
  }
  if (worked && typeof fresh === 'function') chosen = fresh(said) ?? chosen;
  else if (worked && (given.steps?.[0] ?? given).values?.Remove && chosen.startsWith('thing:') && (given.steps?.[0] ?? given).what?.includes(' > ') && !given.what?.startsWith('file > ')) { chosen = `area:${(given.steps?.[0] ?? given).what.split(' > ')[0]}`; middle.many = []; } // the next one has its number now
  await renew().catch(wrong);
  if (theirs) await light(had).catch(wrong);
  else if (fresh === true && worked && given.steps) await gather(tree.keys().filter((key) => !had.has(key))).catch(wrong);
  else if (fresh === true && worked) await choose(tree.keys().find((key) => !had.has(key)) ?? chosen).catch(wrong);
  if (fresh === true && worked && document.body.dataset.part === 'left') leads(chosen); // it was made from the tree, and nobody would see it there
  return worked;
}

// ---- what a person says in their own words -------------------------------------------------
const WAYS = { // the tools that an agent has for the same. again: for what is shown already and shall be different. Who or what is new is shown by itself, and comes to its place when it is made
  person: { tool: 'make_person', given: (words) => ({ who: words }), again: (words, { name }) => ({ who: words, name }) },
  thing: { tool: 'make_thing', given: (words) => ({ what: words }), again: (words, { name }) => ({ what: words, name }) },
  furniture: { tool: 'furnish', given: (words, { area, x, y }) => ({ area, what: words, where: `${x}, ${y}` }), again: (words, { given }) => ({ ...given, what: words }), there: true },
};
let wish = null; // the one that is shown now

/** It is thought out by the engine, without any agent, and shown first. "Make it" on that page makes it, and what is written there changes it. What isn't shown is made already */
async function say(way, given, spot) {
  const had = new Set(tree.keys());
  const said = await during('Thinking it out', call(way.tool, given, { first: true }));
  wish = { way, given, spot, name: said.match(/^Shown: '([^']+)'/m)?.[1] ?? wish?.name ?? '' };
  const more = heard(said.replace(/^SHOWN ONLY.*/, ''));
  if (more) notice(more, { long: 12000 });
  if (said.includes('SHOWN ONLY')) return said;
  wish = null;
  await renew();
  await light(had);
  return said;
}

/** An example of the wiki, with what its person has set in it. It goes the way of their own words, and what the tool answers is what an agent reads there */
async function tried(tool, example) {
  if (!module) return notice('Open a module first. Then this example can be tried in it.');
  const given = await trying(tool, example, module.areas, module.areas.find(({ code }) => code === middle.area)?.title);
  if (!given) return;
  const again = (words, before) => ({ ...before.given, ...(typeof before.given.who === 'string' ? { who: words } : { what: words }) });
  const answer = (title, words) => show(title, [element('p', 'An agent reads this:'), element('pre', words, { className: 'answer' })], [['Good', null, true]]);
  let said;
  try { said = await inRow(() => say({ tool, given, again, there: true }, given)); } catch (err) { return answer(`${tool} was not done`, err.message); }
  if (said.includes('SHOWN ONLY')) document.querySelector('.findbox')?.close(); // the page that shows it is in front now
  else answer(`What ${tool} says`, said);
}
ways.tries = { words: 'Try it here', title: 'Do this in your own module. You set the names first', does: (tool, given) => tried(tool, given).catch(wrong) };

/** What they answered on the page that shows it */
async function answered({ yes, number, words }) {
  if (words && wish) await say(wish.way, wish.way.again(words, wish), wish.spot);
  if (yes) await done('make_it', { number, ...(!wish || wish.way.there ? {} : wish.spot) }, undefined, true); // no hand of theirs: the engine itself knows whether the click was there
}

/** An area is in the middle, if something else was there */
async function into() {
  if (!module.areas.length) { await another(); if (!module.areas.length) throw new Error('First there has to be an area: the + beside Areas makes one.'); }
  palette.mark('');
  if (!middle.area || !middle.key.startsWith('area:')) await alone(tree.way(chosen).find(({ key }) => key.startsWith('area:'))?.key ?? `area:${module.areas.some(({ code }) => code === last) ? last : module.start?.[0] || module.areas[0].code}`, true);
}

/** The same for whoever looks into a palette or makes something for it. An area that can't be drawn, because its hak isn't here, says so and keeps nobody from that */
const nearly = () => into().catch((problem) => { if (!module.areas.length) throw problem; wrong(problem); });

/** What one could take in the palette, large and from all sides. The same button again, or whatever is taken, brings the area back */
palette.large = (key) => (async () => {
  preview.front(false);
  if (middle.key === key) { await into(); return; }
  if (middle.area) last = middle.area;
  hands?.free();
  await during('Drawing', middle.show(key));
  palette.mark(key);
})().catch(wrong);

/** What was chosen in the palette hangs at the mouse, over an area */
async function hold(one) {
  await into();
  await hands.take(one);
  if (one.kind === 'encounter' && one.code) ahead.want(`encounter:${one.code}`); // it takes a while to draw its corners
}

/** A new area, and it is shown as soon as it is there. If a door or a placeable is chosen, it can lie behind that */
async function another() {
  if ($('ask').open) return;
  const door = /^thing:[^/]+\/(door|placeable)\//.test(chosen);
  const given = await newArea(door && { what: middle.said(chosen), name: tree.way(chosen).at(-1).title });
  if (given) await does('new_area', given, `New area ${given.name}`, true);
}

/** A new conversation begins with its first line, and all else is added below that. If somebody is chosen, it is theirs */
async function talking() {
  if ($('ask').open) return;
  const one = /^thing:[^/]+\/(creature|placeable|door)\//.test(chosen) ? tree.way(chosen).at(-1) : null;
  const given = await newTalk(one && { tag: one.tag, name: one.title });
  if (given) await does('write_conversation', given, `New conversation ${given.name}`, true);
}

/** A new window of the module's own, which begins as one of several */
async function windowing() {
  if ($('ask').open) return;
  const given = await newWindow((name) => has(`window:${name}.jui`));
  if (given) await does('set_properties', { what: `window > ${given[0]}`, values: given[1] }, `New window ${given[0]}`, () => `window:${given[0]}.jui`); // not its first script, which is new as well
}

/** A script that isn't the module's own, see foreign.js. hang(name): it takes the place of the one that hangs there, and only then it is shown. asks: it answers yes or no, for a line of a talk. line: which one of it is meant */
async function elsewhere(name, hang, asks = false, line = 0) {
  if ($('ask').open) return;
  const shown = async (its) => { await hang?.(its); await choose(`script:${its}.nss`, true); };
  await foreign(name, {
    taken: (one) => has(`script:${one}.nss`),
    begin: async () => { const given = await scripting(asks, false, name); if (given) await shown(given.name); },
    copy: async (its, code) => { if (await does('make_script', { name: its, code }, `Own copy of ${name}: ${its}`)) await shown(its); },
  }, line);
}

/** go: it is shown at once. called: a name that fits -> {name, code} */
async function scripting(asks = false, go = true, called = '') {
  if ($('ask').open) return null;
  const given = await newScript(asks, called, (name) => has(`script:${name}.nss`));
  return given && await does('make_script', given, `New script ${given.name}`, go) ? given : null;
}

/** who: somebody who is chosen asks for it. With a whole quest a person, a thing or a script may be new as well, and what they look at then is the quest */
async function questing(who = '') {
  if ($('ask').open) return;
  const given = await quest(module, who);
  if (!given) return;
  if (given[0] !== 'make_quest') return void await does(...given, true);
  const had = new Set(module.quests.map(([code]) => code));
  if (!await does(...given)) return;
  const [code] = module.quests.find(([one]) => !had.has(one)) ?? [];
  if (code) await choose(`quest:${code}`);
  if (document.body.dataset.part === 'left') leads(chosen);
}

async function siding() {
  if ($('ask').open) return;
  const said = await newFaction(module.factions);
  if (said) await does('set_properties', { what: `faction > ${said[0]}`, values: { Parent: said[1] } }, `New faction ${said[0]}`, true);
}

/** Something of their own, from a few questions. It hangs at the mouse then, or is drawn if it lies on the ground. An encounter in words is there at once */
async function own(kind) {
  if ($('ask').open) return;
  await nearly();
  const said = await wizard(kind, middle.area, module, hands?.held?.kind === kind ? hands.held.code : '');
  if (!said) return;
  const { name, given } = said;
  const there = given[0] === 'make_encounter'; // in words: it is no blueprint, and lies in the area at once
  const had = new Set((module.blueprints[kind === 'merchant' ? 'store' : kind] ?? []).map(([file]) => file));
  if (!await (kind === 'sound' ? more : does)(...given, `${WIZARDS[kind].title}: ${name}`, there) || there) return; // a sound may bring a hak with it
  const [file] = (module.blueprints[kind === 'merchant' ? 'store' : kind] ?? []).find(([one]) => !had.has(one)) ?? [];
  await side('palette', kind);
  if (file && middle.area) await hold({ key: `put:${kind}/${file.replace(/\.\w+$/, '')}`, kind, code: file.replace(/\.\w+$/, ''), title: name });
}

/** Somebody who stands there sells something from now on */
async function shop(who, area) {
  if ($('ask').open) return;
  const given = await opensShop(who, area);
  if (given) await does('make_shop', given, `${who} opens a shop`);
}

/** kind: only this palette, for a button above the area was clicked */
async function side(name, kind = '') {
  palette.of(name === 'palette' ? kind : '');
  for (const button of $('sides').children) button.setAttribute('aria-selected', button.dataset.side === name);
  for (const one of ['tree', 'palette']) $(one).hidden = one !== name;
  $('say').hidden = name !== 'palette';
  $('own').hidden = name !== 'palette' || !(kind in WIZARDS);
  if (kind in WIZARDS) $('own').textContent = `${WIZARDS[kind].title} of your own`;
  $('search').value = '';
  $('search').placeholder = name === 'tree' ? 'Search in the module (/)' : kind ? `Search ${document.querySelector(`#kit [data-kit=${kind}] span`).textContent.toLowerCase()} (/)` : 'Search in the palettes (/)';
  texts.search('');
  tree.search('');
  palette.tree.search('');
  if (name === 'palette') { palette.area = middle.area || (/^area:(.*)/.exec(chosen)?.[1] ?? ''); await palette.show(module.blueprints); } else hands?.free();
}

let row = Promise.resolve();
/** Whoever presses Ctrl+Z three times quickly means three steps: each waits for the one before it */
function inRow(work) {
  const its = row.then(work);
  row = its.catch(() => {});
  return its;
}

const step = (way) => inRow(() => stepped(way));

async function stepped(way) {
  if ($(way).disabled || !module) return;
  preview.front(false);
  try {
    notice((await during(way === 'undo' ? 'Undoing it' : 'Doing it again', call('open_module', { module: module.name, back_to: way }))).split('. ')[0], { long: 4000 });
  } catch (err) { wrong(err); }
  await renew().catch(wrong);
}

/** What another program has written is taken as it is. Nothing of ours is lost, for each step was saved at once */
async function anew() {
  const { name } = module;
  const at = chosen;
  await during('Reading it anew', call('close_toolset', { keep_changes: false }));
  await call('open_module', { module: name });
  middle.clear();
  await enter(at);
}

/** All of it as it was at that moment. How it is now is kept, too */
async function back(moment) {
  const at = chosen;
  const said = await during('Going back', call('open_module', { module: module.name, back_to: moment }));
  middle.clear();
  await enter(at);
  notice(said.split('. ')[0], { long: 7000 });
}

/** Light around what an agent has made. had: what one could choose before. If the area that is shown has nothing of it, the first of it is chosen */
async function light(had, go = true) {
  const fresh = tree.keys().filter((key) => !had.has(key));
  if (middle.glow([...fresh, ...middle.fresh]) || !go || !fresh.length) return;
  await choose(fresh[0], true);
  middle.glow(fresh);
}

/** What an agent has made is there at once. words: what it was. After a yes on its page one sees it, and whoever is at something else is left there */
async function taken(words) {
  const had = new Set(tree.keys());
  const seen = preview.seen;
  await during('Reading what your agent has made', call('open_module', { module: module.name }));
  await renew().catch(() => new Promise((goes) => { setTimeout(goes, 700); }).then(renew)); // it may just be being written
  preview.front(false);
  await light(had, seen);
  notice(`Your agent: ${words.join('; ')}`, { long: 9000 });
}

let stale = false;
/** Something was done in another window of this toolset, or on the phone. It is shown here as soon as nobody is in the middle of something: whoever types or answers a question keeps what they see */
async function comesIn() {
  if (!stale || !module || document.hidden || $('ask').open || document.activeElement?.matches('#right input:not([type=checkbox]), #right textarea, #read textarea')) return;
  stale = false;
  await inRow(() => renew());
}
document.addEventListener('focusout', () => setTimeout(() => comesIn().catch(wrong)));
$('ask').addEventListener('close', () => comesIn().catch(wrong));

let looks = false;
let again = false;
/** What has happened to the module meanwhile. One look after the other */
async function look() {
  again = true;
  if (looks) return;
  looks = true;
  try {
    while (again && module && !document.hidden) {
      again = false;
      const now = await read('now');
      state(now);
      if (JSON.stringify(now.crew) !== JSON.stringify(module.crew)) await crewed(now.crew);
      if (now.others.length) await inRow(() => taken(now.others));
    }
  } finally { looks = false; }
}

/** An agent has written a module. If none is open here, it is the one that both work on from now on */
async function written(name) {
  if (module) return look();
  if (preview.seen) await open(name);
}

async function enter(at = '') {
  await during('Reading the module', known());
  $('desk').hidden = $('steps').hidden = $('menus').hidden = $('wants').hidden = $('doors').hidden = false;
  $('first').hidden = true;
  middle ??= await onceItDraws(() => new Middle((key, more) => (more ? gather(toggled(these(), key)) : alone(key)).catch(wrong)), (words) => (words ? notice(words, { long: 600000 }) : quieten()));
  ahead ??= new Ahead(middle.world, () => $('work').classList.contains('busy'));
  ahead.clear();
  if (!hands) {
    hands = new Hands(middle, does);
    new RightClick({ middle, hands, fields, choose: alone, chosen: () => (middle.many.length ? middle.many : bunch.length ? bunch : [chosen]), has, talk: talking, wrong });
    const seen = () => $('view').checkVisibility() && $('read').hidden && !$('shown').checkVisibility();
    steer = new Steer(middle, seen);
    hands.aim = new Aim(hands, seen);
    Object.assign(hands, { freed: () => { palette.free(); tell({ free: true }); }, taken: (one) => { hands.aim.takes(); const its = goesOver(one); if (its) tell({ hold: its }); }, keeps: (one) => tell({ kept: one && goesOver(one) }), gathered: (keys) => gather(keys).catch(wrong), pointed: (key) => alone(key, small.matches).catch(wrong), wished: (one, x, y) => { const spot = { area: middle.area, x, y }; return inRow(() => say(one.way, one.way.given(one.words, spot), spot)).catch(wrong); }, called: (key) => tree.way(key).at(-1), size: (area) => module.areas.find(({ code }) => code === area)?.size ?? [1, 1] });
    hands.buttons();
    narrow.holds(hands, middle, tree);
    sides();
    new Layers(middle, hands, () => { if (module.start?.[0]) alone(`thing:${module.start[0]}/start/0`, true).catch(wrong); else notice('Players begin nowhere yet. Press Start in the bar and click where.'); });
    play = new Play(middle, { go: (area) => alone(`area:${area}`), start: () => module.start, wrong });
  }
  await play.stop(false);
  middle.clear();
  middle.start(module.start);
  tree.show(module);
  const start = module.areas.find(({ code }) => code === module.start?.[0]) ?? module.areas[0];
  if (start) tree.open.add(`area:${start.code}`);
  await choose(tree.way(at).length ? at : start ? `area:${start.code}` : 'module', true);
  beside.lists();
  tell(BESIDE ? { ready: true } : { changed: true });
}

async function open(name) {
  beside.hide();
  await during(`Opening ${name}`, call('open_module', { module: name }));
  await enter();
}

async function make(name, area) {
  await during(`Making ${name}`, call('open_module', { module: name, create: true }));
  await during('Making its first place', call('new_area', { name: area.split(/[,.:]/)[0].slice(0, 60), rooms: area })).catch(wrong);
  await enter();
}

async function modules() {
  await play?.stop(false);
  $('desk').hidden = $('steps').hidden = $('menus').hidden = $('wants').hidden = $('doors').hidden = $('elsewhere').hidden = $('found').hidden = true;
  beside.hide();
  module = null;
  $('module').textContent = '';
  document.title = 'Toolset';
  $('first').hidden = false;
  await during('Looking for your modules', first((name) => open(name).catch(wrong), (name, area) => make(name, area).catch(wrong), () => gallery(null, null).catch(wrong)));
}

$('all').addEventListener('click', () => modules().catch(wrong));
const filing = () => ({ name: module.name, does: more, open, back, modules, renew, all: every, areas: () => module.areas, crewed: () => crewed().catch(wrong), go: (key) => choose(key, true).catch(wrong), wish: (words) => side('palette').then(() => { $('wish').value = words; $('wish').focus(); }).catch(wrong) });
const pressed = (key, more = {}) => () => document.body.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, ...more }));
/** The scripts, the conversations and so on in a window of their own, with a new one above, see BOOKS in menus.js */
function shelf(name) {
  if ($('ask').open) return;
  preview.front(false);
  book(tree.way(name)[0], BOOKS.find(([key]) => key === name), { go: (key) => choose(key, true).catch(wrong), added: () => tree.added(name) });
}
/** What the menus above offer, as it is at this moment */
const offered = () => rows({
  area: $('view').hidden || !$('read').hidden ? '' : middle?.area ?? '', many: module.areas.length, beside: Boolean(beside.area), chosen: Boolean(hands?.chosen()), kept: Boolean(hands?.kept), side: $('palette').hidden ? 'tree' : 'palette', letters: letters(), wizards: WIZARDS,
  file: (words) => files(filing(), words), press: (key, more) => pressed(key, more)(), go: (key) => { hands?.free(); choose(key, true).catch(wrong); }, search: () => { narrow.to('left'); $('search').focus(); }, besides: () => besides(), shows: (name) => side(name).catch(wrong),
  added: (name) => tree.added(name), own: (kind) => own(kind).catch(wrong), book: shelf, haks: () => { if (!$('ask').open) itsHaks(); }, words: () => filing().wish(''), every: () => every(), where: () => every(true),
  sized: (name) => { sized(name); call('prefer', { what: 'letters', choice: name }).catch(wrong); },
});
const menus = new Menus($('menus'), offered, () => preview.front(false));
menus.draw(['File', 'Edit', 'View', 'Make', 'Tools', 'Play', 'Help']);
let everything = []; // all that the Aurora toolset or Moonglow can do, and where it is here
/** All that one can do now, in one list. only: where all of it is, also what can't be done at this moment */
function every(only) {
  if ($('ask').open) return;
  preview.front(false);
  const can = (words, key, letter) => [words, key, pressed(letter, { ctrlKey: true })];
  commands([...(hands?.chosen() ? [can('Cut', 'Ctrl+X, and Ctrl+V puts it elsewhere', 'x'), can('Copy, to put it elsewhere', 'Ctrl+C, and Ctrl+V puts another one', 'c')] : []), ...(hands?.kept ? [can('Paste', 'Ctrl+V', 'v')] : []),
    ...Object.entries(WIZARDS).map(([kind, { title }]) => [`${title} of your own`, 'From a few questions', () => own(kind).catch(wrong)]),
    ...(middle.area && !$('view').hidden ? [can('Choose all that is in the area', 'Ctrl+A', 'a'), ['Point with the keys', 'M, and the arrows', pressed('m')]] : []), ...(script.box?.isConnected ? [['Mark this line, or take its mark away', 'Ctrl+F2 in the script', () => script.mark()], ['Go to the next marked line', 'F2 in the script', () => script.leap()], ['Print this script', 'Ctrl+P', () => print()]] : []), ...(module.areas.length > 1 && !small.matches ? [[beside.area ? 'Only one area again' : 'Another area beside this one', '', () => besides()]] : []), ['Search', '/', () => $('search').focus()]], filing(), offered(), everything, only === true);
}
$('file').addEventListener('click', () => {
  if ($('ask').open) return;
  preview.front(false);
  files(filing());
});
$('wants').addEventListener('click', () => every());
$('undo').addEventListener('click', () => step('undo'));
$('redo').addEventListener('click', () => step('redo'));
$('anew').addEventListener('click', () => anew().catch(wrong));
$('check').addEventListener('click', () => { preview.front(false); check.look('').catch(wrong); });
check.here = () => middle?.area ?? '';
$('hand').addEventListener('click', () => handOver().catch(wrong));
if (!BESIDE) { // the frame hears of it from here
  addEventListener('focus', () => look().catch(() => {}));
  setInterval(() => { look().catch(() => {}); comesIn().catch(wrong); }, 5000);
}
kit($('kit'), (kind) => {
  preview.front(false);
  hands?.free();
  if (kind === 'start') into().then(() => hands.take({ key: 'put:start', kind, title: 'Players begin', things: [] })).catch(wrong);
  else if (kind) placing(kind).catch(wrong);
}, [['area', 'New area', 'A new place in this module (Ctrl+Alt+A)', () => another().catch(wrong)],
  ...BOOKS.map(([name, kind, words, title, aurora, letter]) => [kind, words, `${title}${letter ? ` (Ctrl+Alt+${letter})` : ''}`, () => shelf(name)]),
  ['hak', 'Haks', 'Custom content: what this module uses besides the game, and in which order', () => { if (!$('ask').open) itsHaks(); }]]);
/** What is chosen is kept in the store, beside all modules, and stands in the palette from then on */
async function keepSet() {
  if ($('ask').open) return;
  const keys = [...middle.many];
  const said = await filled('Keep as a set', 'Keep it', field('Its name', 'name', { required: true, maxLength: 40, placeholder: 'A camp by the road' }));
  if (!said) return;
  const words = await during('Keeping it', call('store', { do: 'give', what: asSet(said.name, keys) }));
  await side('palette');
  const [left] = /Without \d+ doors?[^.]*/.exec(words) ?? [''];
  notice(`${said.name} is in the palette now, under Your sets.${left ? ` ${left}.` : ''}`, { long: 7000 });
}
palette.dropped = (code, title) => show(`Take the set ${title} away?`, [element('p', 'It is gone for all modules, and Undo doesn\'t bring it back. What was placed from it stays.')], [['No', null], ['Yes, take it away', async () => {
  try { await call('store', { do: 'clear', what: `set ${code}` }); hands?.free(); await palette.show(module.blueprints); } catch (err) { wrong(err); }
}, true]]);
palette.does = async (...step) => { if (await does(...step)) await palette.show(module.blueprints).catch(wrong); };
/** Somebody has put a newer hak over the old one while this window was open */
async function reread(haks) {
  if (haks) await does('set_properties', { what: 'module', values: { Haks: haks } }, 'Haks read again'); else await renew().catch(wrong);
  palette.anew();
  if (!$('palette').hidden) await palette.show(module.blueprints);
  notice('The haks are read again.', { long: 4000 });
}
/** Other haks: other palettes, other ground, other looks */
async function more(...step) {
  if (!await does(...step)) return false;
  palette.anew();
  if (!$('palette').hidden) await palette.show(module.blueprints);
  return true;
}
/** One of the buttons above the area: its palette is open at the left, and an area is there to put it into */
async function placing(kind) {
  await nearly();
  narrow.to('left');
  await side('palette', kind);
}
$('own').addEventListener('click', () => own(palette.kind).catch(wrong));
const list = () => ($('palette').hidden ? tree : palette.tree);
for (const button of $('sides').children) button.addEventListener('click', () => side(button.dataset.side).catch(wrong));
for (const button of $('say').querySelectorAll('[data-say]')) button.addEventListener('click', () => {
  const words = $('wish').value.trim();
  if (!words) { $('wish').focus(); return; }
  preview.front(false);
  hold({ key: `wish:${button.dataset.say}`, kind: 'wish', title: words.length > 34 ? `${words.slice(0, 32)}...` : words, words, way: WAYS[button.dataset.say] }).catch(wrong);
});
$('search').addEventListener('input', () => { if (list() === tree) texts.search($('search').value); list().search($('search').value); });
$('search').addEventListener('keydown', (event) => {
  if (event.key === 'ArrowDown') { list().place.focus(); event.preventDefault(); }
  if (event.key === 'Escape') { $('search').value = ''; texts.search(''); list().search(''); list().place.focus(); }
});
/** With Ctrl and Alt, as in the Aurora toolset */
const LETTERS = { KeyA: () => another().catch(wrong), KeyC: () => own('creature').catch(wrong), KeyI: () => own('item').catch(wrong), KeyP: () => tree.added('quests'), ...Object.fromEntries(BOOKS.filter(([, , , , , letter]) => letter).map(([name, , , , , letter]) => [`Key${letter}`, () => shelf(name)])) };
addEventListener('keydown', (event) => {
  if (event.target.matches('input:not([type=checkbox]), textarea, select') || !module || $('ask').open) return;
  if (BESIDE && (['/', 'p', 'F9', 'h', 't'].includes(event.key) && !event.ctrlKey || event.ctrlKey && (event.key.toLowerCase() === 'k' || event.altKey && LETTERS[event.code]))) { // these are for what is around both
    const { key, code, ctrlKey, altKey } = event;
    event.preventDefault();
    tell({ key: { key, code, ctrlKey, altKey } });
    return;
  }
  if (event.ctrlKey && event.key.toLowerCase() === 'k') { event.preventDefault(); every(); return; }
  if (event.ctrlKey && event.altKey && LETTERS[event.code]) { event.preventDefault(); LETTERS[event.code](); return; }
  if (event.ctrlKey && ['z', 'y'].includes(event.key.toLowerCase())) { event.preventDefault(); step(event.key.toLowerCase() === 'y' || event.shiftKey ? 'redo' : 'undo'); return; }
  if (!hands?.held && beside.has(shownFor(chosen)[1]) && middle.picked === '' && (event.ctrlKey ? /^[acdx]$/i : /^([,.]|Delete|Backspace|Escape)$/).test(event.key)) { // it stands in the other picture. The camera there goes by the keys that are pressed there
    const { key, code, ctrlKey, shiftKey } = event;
    event.preventDefault();
    tell({ key: { key, code, ctrlKey, shiftKey } });
    return;
  }
  if (play?.key(event)) { event.preventDefault(); return; }
  if (/^(talk|line):/.test(chosen) && talk.typed(event) || /^(window|part):/.test(chosen) && ownWin.typed(event) || hands.aim.key(event) || hands.key(event) || acts.key(event, chosen)) { event.preventDefault(); return; }
  if (steer?.key(event)) { event.preventDefault(); return; }
  const keys = { '/': () => $('search').focus(), p: () => side($('palette').hidden ? 'palette' : 'tree').catch(wrong), f: () => middle.near(), h: () => roomy(), t: () => agentBar.focus(), Home: () => middle.home(), F9: () => check.look().catch(wrong) }[event.key];
  if (keys && !event.ctrlKey) { event.preventDefault(); keys(); }
});

/** The engine asks something that only a person can say */
function question({ number, words, answers }) {
  const box = $('ask');
  const row = element('div', undefined, { className: 'answers' });
  for (const one of answers) {
    const button = element('button', one, { type: 'button', className: one === answers[0] ? 'first' : '' });
    button.addEventListener('click', () => { box.close(); reply(number, one); });
    row.append(button);
  }
  box.className = '';
  box.replaceChildren(element('p', words), row);
  box.oncancel = () => reply(number, null);
  if (!box.open) box.showModal();
}

const SILENT = 5000; // milliseconds without an answer after which the toolset counts as gone. A phone that changes its Wi-Fi is back sooner
const news = BESIDE ? new EventTarget() : new EventSource(`news?page=${ME}`); // a question is asked once
news.addEventListener('message', ({ data }) => {
  const what = JSON.parse(data);
  if (what.shown !== undefined) preview.at(what);
  if (what.said) inRow(() => answered(what.said)).catch(wrong);
  if (what.written) written(what.written).catch(wrong);
  if (what.home) door(what.home);
  if (what.renewed) { stale = true; comesIn().catch(wrong); }
  if (what.opened && what.opened !== module?.name) { $('ask').close(); beside.hide(); inRow(() => enter()).catch(wrong); }
  if (what.plays) play.goesOn(what.plays);
  if (what.letters) sized(what.letters);
  if (what.agents) agentBar.at(what.agents);
  if (what.outside?.names) script.lies(what.outside.names);
  if (what.outside?.back) inRow(async () => { await during('Showing what is new', renewed()); script.returned(what.outside.back, what.outside.said, what.outside.both); }).catch(wrong);
  if (what.ask) question(what.ask);
  if (what.answered) $('ask').close();
  if (what.far && $('work').classList.contains('busy')) $('work').textContent = `${what.far.words || 'At work'}${what.far.done ? ` (${Math.round(what.far.done * 100)} %)` : ''}`;
  if (what.ended) { notice(what.ended, { bad: true, long: 15000 }); ahead?.fell(); }
});
let silent = 0; // since when nobody answers. A browser goes on trying, and says nothing about it
const gone = () => notice(GONE, { bad: true, long: 3600000 });
news.addEventListener('error', () => {
  if (news.readyState === EventSource.CLOSED) { gone(); return; }
  silent ||= Date.now();
  setTimeout(() => { if (silent && Date.now() - silent >= SILENT) gone(); }, SILENT);
});
let listened = false;
news.addEventListener('open', () => {
  if (silent && $('notice').textContent === GONE) quieten();
  silent = 0;
  if (listened) { stale = true; comesIn().catch(wrong); } // a phone that slept: nobody told it what happened meanwhile
  listened = true;
});
document.addEventListener('visibilitychange', async () => {
  if (document.hidden) return;
  if (news.readyState === EventSource.CLOSED) { if ((await fetch('read/now').catch(() => ({}))).ok) location.reload(); return; } // it gave up while it slept, and the toolset is there
  comesIn().catch(wrong);
});

if (!BESIDE) read('where').then((all) => { everything = all; }, () => {}); // without it the list has what can be done now
if (!BESIDE) read('choices', 'options').then(({ rows: all }) => sized(all.find(({ name }) => name === 'letters')?.now), () => {}); // without an answer they are as the window allows
const { opened } = await during('Starting', read('modules')).catch(() => ({})); // an empty window without a word looks broken
await (BESIDE ? enter(`area:${BESIDE}`) : opened ? enter() : modules()).catch(wrong);
document.documentElement.dataset.ready = 'yes';
