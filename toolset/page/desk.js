// The page of the toolset: which module is open, what is chosen in it, and what is shown of that at the left, in the middle and at the right
import { Check } from './check.js';
import { Fields, forget } from './fields.js';
import { first } from './first.js';
import { handOver } from './handover.js';
import { Middle } from './middle.js';
import { $, call, during, element, notice, read, reply } from './small.js';
import { Tree } from './tree.js';

const LOOKS = new Set(['utc', 'uti', 'utp', 'utd']); // blueprints that one can look at
const READS = new Set(['utm', 'ute']); // and those that are a list of others
let module = null;
let chosen = '';
let middle = null;

const wrong = (err) => notice(err.message, { bad: true, long: 12000 });
const tree = new Tree($('tree'), (key) => choose(key, true).catch(wrong));
const fields = new Fields($('right'), change);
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
  const [how, what] = shownFor(chosen);
  if (how === 'look') { await middle.show(what); middle.choose(chosen); } else if (how) await middle.page(what, (one) => choose(one, true).catch(wrong));
  await fields.show(chosen, tree.way(chosen).at(-1));
}

const spoken = (value) => (value === true ? 'yes' : value === false ? 'no' : String(value).length > 60 ? `${String(value).slice(0, 57)}...` : String(value));

/** A person has set something. It is written at once, and what the engine says besides is shown */
async function change({ title, tool, given }, field, values) {
  const hand = `${title}, ${Object.entries(values).map(([name, value]) => `${field.title ?? name}: ${spoken(value)}`).join(', ')}`;
  try {
    const said = await during('Writing it into the module', call(tool, { ...given, values }, { hand }));
    const more = said.split('\n').filter((line) => line.trim() && !/^(Set and saved|Saved [\w-]+): /.test(line)).join('\n');
    if (more) notice(more, { long: Math.min(15000, 4000 + more.length * 40) });
  } catch (err) { wrong(err); }
  await renew().catch(wrong);
}

async function step(way) {
  if ($(way).disabled) return;
  $(way).disabled = true;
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

async function look() {
  if (module && !document.hidden) state(await read('now'));
}

async function enter(at = '') {
  await during('Reading the module', known());
  $('desk').hidden = $('steps').hidden = $('doors').hidden = false;
  $('first').hidden = true;
  middle ??= new Middle((key) => choose(key).catch(wrong));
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
$('check').addEventListener('click', () => check.look().catch(wrong));
$('hand').addEventListener('click', () => handOver().catch(wrong));
addEventListener('focus', () => look().catch(() => {}));
setInterval(() => look().catch(() => {}), 5000);
$('search').addEventListener('input', () => tree.search($('search').value));
$('search').addEventListener('keydown', (event) => {
  if (event.key === 'ArrowDown') { $('tree').focus(); event.preventDefault(); }
  if (event.key === 'Escape') { $('search').value = ''; tree.search(''); $('tree').focus(); }
});
addEventListener('keydown', (event) => {
  if (event.target.matches('input:not([type=checkbox]), textarea, select') || !module || $('ask').open) return;
  if (event.ctrlKey && ['z', 'y'].includes(event.key.toLowerCase())) { event.preventDefault(); step(event.key.toLowerCase() === 'y' || event.shiftKey ? 'redo' : 'undo'); return; }
  const does = { '/': () => $('search').focus(), f: () => middle.near(), Home: () => middle.home(), F9: () => check.look().catch(wrong) }[event.key];
  if (does && !event.ctrlKey) { event.preventDefault(); does(); }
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
  if (what.ask) question(what.ask);
  if (what.answered) $('ask').close();
  if (what.far && $('work').classList.contains('busy')) $('work').textContent = `${what.far.words || 'At work'}${what.far.done ? ` (${Math.round(what.far.done * 100)} %)` : ''}`;
  if (what.ended) notice(what.ended, { bad: true, long: 15000 });
});
news.addEventListener('error', () => { if (news.readyState === EventSource.CLOSED) notice('The toolset is not there any more. Close this window and start it again.', { bad: true, long: 60000 }); });

const { opened } = await read('modules').catch(() => ({}));
await (opened ? enter() : modules()).catch(wrong);
document.documentElement.dataset.ready = 'yes';
