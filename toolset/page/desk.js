// The page of the toolset: which module is open, what is chosen in it, and what is shown of that at the left, in the middle and at the right
import { Check } from './check.js';
import { Fields, forget } from './fields.js';
import { first } from './first.js';
import { handOver } from './handover.js';
import { Hands } from './hands.js';
import { Middle } from './middle.js';
import { Palette } from './palette.js';
import { Preview } from './preview.js';
import { $, call, during, element, notice, read, reply } from './small.js';
import { Tree } from './tree.js';

const LOOKS = new Set(['utc', 'uti', 'utp', 'utd']); // blueprints that one can look at
const READS = new Set(['utm', 'ute']); // and those that are a list of others
let module = null;
let chosen = '';
let middle = null;
let hands = null;

const wrong = (err) => notice(err.message, { bad: true, long: 12000 });
const tree = new Tree($('tree'), (key) => { if (!key.startsWith('area:')) hands?.free(); choose(key, true).catch(wrong); }); // into another area one takes along what hangs at the mouse
const palette = new Palette((one) => { preview.front(false); hold(one).catch(wrong); });
const fields = new Fields($('right'), change);
const preview = new Preview();
const check = new Check((key) => choose(key, true).catch(wrong), (key) => tree.way(key));

/** What the middle shows for a key: [how, of what] */
function shownFor(key) {
  const [kind, code = ''] = [key.slice(0, key.indexOf(':')), key.slice(key.indexOf(':') + 1)];
  if (kind === 'thing') return ['look', `area:${code.split('/')[0]}`];
  if (kind === 'area') return ['look', key];
  if (kind === 'blueprint') return LOOKS.has(code.slice(-3)) ? ['look', key] : READS.has(code.slice(-3)) ? ['page', key] : [];
  return ['talk', 'script', 'quest'].includes(kind) ? ['page', key] : [];
}

/** go: it was chosen somewhere else than in the picture, so the camera goes there */
async function choose(key, go = false) {
  chosen = key;
  preview.front(false);
  tree.choose(key);
  fields.show(key, tree.way(key).at(-1)).catch(wrong);
  const [how, what] = shownFor(key);
  if (how === 'page') await during('Reading', middle.page(what, (one) => choose(one, true).catch(wrong)));
  else if (how) {
    if (middle.key !== what) await during('Drawing. The first time a place takes a moment', middle.show(what));
    if (chosen === key) middle.choose(key, go);
  }
}

/** What can be undone, and whether somebody else has written the module */
function state({ undo, redo, elsewhere }) {
  for (const [id, words, keys] of [['undo', undo, 'Ctrl+Z'], ['redo', redo, 'Ctrl+Y']]) {
    $(id).disabled = !words;
    $(id).title = words ? `${id === 'undo' ? 'Undo' : 'Redo'}: ${words} (${keys})` : '';
  }
  $('elsewhere').hidden = !elsewhere;
}

async function known() {
  module = await read('module');
  document.title = `${module.title || module.name} - Toolset`;
  $('module').replaceChildren(element('b', module.title || module.name), ` ${module.file}`);
  state(module);
}

/** After a change: the tree, the picture and the settings show what is in the module now. Until all three do, it stands above that something is at work */
const renew = () => during('Showing what is new', renewed());
async function renewed() {
  forget();
  check.changed();
  await known();
  tree.show(module);
  if (!tree.way(chosen).length) return choose(module.areas.length ? `area:${module.areas[0].code}` : 'module', true);
  if (tree.key !== chosen) tree.choose(chosen); // what was taken away gives way to its area
  const [how, what] = shownFor(chosen);
  if (how === 'look') { await middle.show(what); middle.choose(chosen); } else if (how) await middle.page(what, (one) => choose(one, true).catch(wrong));
  await fields.show(chosen, tree.way(chosen).at(-1));
}

const spoken = (value) => (value === true ? 'yes' : value === false ? 'no' : String(value).length > 60 ? `${String(value).slice(0, 57)}...` : String(value));

/** A person has set something. It is written at once, and what the engine says besides is shown */
function change({ title, tool, given }, field, values) {
  const hand = `${title}, ${Object.entries(values).map(([name, value]) => `${field.title ?? name}: ${spoken(value)}`).join(', ')}`;
  return does(tool, { ...given, values }, hand);
}

/** One step of a person in the module -> whether it was done. fresh: what is new by it is chosen then. Steps wait for each other, however quickly they come */
function does(tool, given, hand, fresh = false) {
  return inRow(() => done(tool, given, hand, fresh));
}

async function done(tool, given, hand, fresh) {
  const had = new Set(tree.keys());
  let [theirs, worked] = [false, true];
  try {
    const said = await during('Writing it into the module', call(tool, given, { hand }));
    worked = !/^(NOT PLACED|FAILED|LEFT OUT)/m.test(said);
    theirs = said.includes('An agent has changed this module: '); // it was quicker than our look at it
    const more = said.split('\n').filter((line) => line.trim() && !/^(Set and saved|Saved [\w-]+|OK): /.test(line)).join('\n');
    if (more) notice(more, { bad: !worked, long: Math.min(15000, 4000 + more.length * 40) });
  } catch (err) { wrong(err); worked = false; }
  if (worked && given.values?.Remove) chosen = `area:${given.what.split(' > ')[0]}`; // the next one has its number now
  await renew().catch(wrong);
  if (theirs) await light(had).catch(wrong);
  else if (fresh && worked) await choose(tree.keys().find((key) => !had.has(key)) ?? chosen).catch(wrong);
  return worked;
}

/** What was chosen in the palette hangs at the mouse, over an area */
async function hold(one) {
  if (!middle.area || !middle.key.startsWith('area:')) await choose(tree.way(chosen).find(({ key }) => key.startsWith('area:'))?.key ?? `area:${module.start?.[0] || module.areas[0].code}`, true);
  await hands.take(one);
}

async function side(name) {
  for (const button of $('sides').children) button.setAttribute('aria-selected', button.dataset.side === name);
  for (const one of ['tree', 'palette']) $(one).hidden = one !== name;
  $('search').value = '';
  $('search').placeholder = name === 'tree' ? 'Search in the module (/)' : 'Search in the palettes (/)';
  tree.search('');
  palette.tree.search('');
  if (name === 'palette') await palette.show(module.blueprints); else hands?.free();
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
  await renew();
  preview.front(false);
  await light(had, seen);
  notice(`Your agent: ${words.join('; ')}`, { long: 9000 });
}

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
  $('desk').hidden = $('steps').hidden = $('doors').hidden = false;
  $('first').hidden = true;
  middle ??= new Middle((key) => choose(key).catch(wrong));
  if (!hands) {
    hands = new Hands(middle, does);
    Object.assign(hands, { freed: () => palette.free(), called: (key) => tree.way(key).at(-1) });
    hands.buttons();
  }
  middle.clear();
  tree.show(module);
  const start = module.areas.find(({ code }) => code === module.start?.[0]) ?? module.areas[0];
  if (start) tree.open.add(`area:${start.code}`);
  await choose(tree.way(at).length ? at : start ? `area:${start.code}` : 'module', true);
}

async function open(name) {
  await during(`Opening ${name}`, call('open_module', { module: name }));
  await enter();
}

async function make(name, area) {
  await during(`Making ${name}`, call('open_module', { module: name, create: true }));
  await during('Making its first place', call('new_area', { name: area.split(/[,.:]/)[0].slice(0, 60), rooms: area })).catch(wrong);
  await enter();
}

async function modules() {
  $('desk').hidden = $('steps').hidden = $('doors').hidden = $('elsewhere').hidden = $('found').hidden = true;
  module = null;
  $('module').textContent = '';
  document.title = 'Toolset';
  $('first').hidden = false;
  await during('Looking for your modules', first((name) => open(name).catch(wrong), (name, area) => make(name, area).catch(wrong)));
}

$('all').addEventListener('click', () => modules().catch(wrong));
$('undo').addEventListener('click', () => step('undo'));
$('redo').addEventListener('click', () => step('redo'));
$('anew').addEventListener('click', () => anew().catch(wrong));
$('check').addEventListener('click', () => { preview.front(false); check.look().catch(wrong); });
$('hand').addEventListener('click', () => handOver().catch(wrong));
addEventListener('focus', () => look().catch(() => {}));
setInterval(() => look().catch(() => {}), 5000);
const list = () => ($('palette').hidden ? tree : palette.tree);
for (const button of $('sides').children) button.addEventListener('click', () => side(button.dataset.side).catch(wrong));
$('search').addEventListener('input', () => list().search($('search').value));
$('search').addEventListener('keydown', (event) => {
  if (event.key === 'ArrowDown') { list().place.focus(); event.preventDefault(); }
  if (event.key === 'Escape') { $('search').value = ''; list().search(''); list().place.focus(); }
});
addEventListener('keydown', (event) => {
  if (event.target.matches('input:not([type=checkbox]), textarea, select') || !module || $('ask').open) return;
  if (event.ctrlKey && ['z', 'y'].includes(event.key.toLowerCase())) { event.preventDefault(); step(event.key.toLowerCase() === 'y' || event.shiftKey ? 'redo' : 'undo'); return; }
  if (hands.key(event)) { event.preventDefault(); return; }
  const keys = { '/': () => $('search').focus(), p: () => side($('palette').hidden ? 'palette' : 'tree').catch(wrong), f: () => middle.near(), Home: () => middle.home(), F9: () => check.look().catch(wrong) }[event.key];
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

const news = new EventSource('news');
news.addEventListener('message', ({ data }) => {
  const what = JSON.parse(data);
  if (what.shown !== undefined) preview.at(what);
  if (what.written) written(what.written).catch(wrong);
  if (what.ask) question(what.ask);
  if (what.answered) $('ask').close();
  if (what.far && $('work').classList.contains('busy')) $('work').textContent = `${what.far.words || 'At work'}${what.far.done ? ` (${Math.round(what.far.done * 100)} %)` : ''}`;
  if (what.ended) notice(what.ended, { bad: true, long: 15000 });
});
news.addEventListener('error', () => { if (news.readyState === EventSource.CLOSED) notice('The toolset is not there any more. Close this window and start it again.', { bad: true, long: 60000 }); });

const { opened } = await read('modules').catch(() => ({}));
await (opened ? enter() : modules()).catch(wrong);
document.documentElement.dataset.ready = 'yes';
