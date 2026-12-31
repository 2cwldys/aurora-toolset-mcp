// The page around the stage: it hears from Python which scene to show, and tells it what the user says.
import * as THREE from 'three';
import { Album } from './album.js';
import { ticks } from './asked.js';
import { hearsIt } from './earshot.js';
import { Flags } from './flags.js';
import { Messages } from './messages.js';
import { called, sorted } from './names.js';
import { News } from './news.js';
import { oncemore } from './oncemore.js';
import { Plan } from './plan.js';
import { read as leaf } from './reading.js';
import { Reel } from './reel.js';
import { color as shade } from './routes.js';
import { buttons, cover, list, play, stop } from './sounds.js';
import * as speak from './speak.js';
import { Switcher } from './switcher.js';
import { ways } from './wikipage.js';
import { World, onceItDraws } from './world.js';
import { bare, put } from './colored.js';

const $ = (id) => document.getElementById(id);
try { sessionStorage.removeItem('tries'); } catch { /* see index.html */ }
const world = await onceItDraws(() => new World($('view')), (words) => { $('notice').textContent = words; $('notice').classList.toggle('on', Boolean(words)); });
const ears = hearsIt($('hears'), world, async () => scene?.earshot, (words) => notice(words));
$('said').after(ears.line);
const earlier = [];
let scene = null;
let last = null; // the newest one asked for: a slow scene must not replace a later one
let sliding = false;

let loading = false; // pictures of flames and mirrors come after the models that need them
THREE.DefaultLoadingManager.onStart = () => { loading = true; };
THREE.DefaultLoadingManager.onLoad = () => { loading = false; };
async function settled() {
  const pause = (ms) => new Promise((done) => { setTimeout(done, ms); });
  await pause(40);
  for (let n = 0; n < 180 && loading; n += 1) await pause(50);
}
const waiting = []; // what the user says and clicks goes out one after the other: two at once came in the wrong order on a busy computer
async function say() {
  document.documentElement.dataset.saying = 'yes';
  for (; waiting.length; waiting.shift()) await deliver(...waiting[0]);
  delete document.documentElement.dataset.saying;
}
addEventListener('pagehide', () => { for (const [place, what, id] of waiting.slice(1)) navigator.sendBeacon(`${place}/${id}`, what); }); // they click and close the page: that counts, too
function send(place, what, id = scene?.id ?? '') {
  if (place !== 'said') deliver(place, what, id);
  else if (waiting.push([place, what, id]) === 1) say();
}
const deliver = (place, what, id) => fetch(`${place}/${id}`, { method: 'POST', body: what }).catch(() => notice('Your agent is not there any more. What you see stays.', 6000));

let quiet;
/** act: [the words of a button, what it does] */
/** In the window of our own toolset somebody can make things without any agent. Then nothing is told of one */
const alone = new URLSearchParams(location.search).has('alone');
const unseen = new URLSearchParams(location.search).has('unseen'); // it only draws what the agent sees, one picture after the other, each as on a page that was just opened, and nothing in between
if (unseen) world.renderer.setAnimationLoop(null);
const spoken = (words) => (alone ? words.replace(/\s*(?:Your agent|If (?:your agent|it) has stopped)[^.]*\./g, '').trim() || 'It goes on.' : words);
if (alone) $('words').placeholder = spoken($('words').placeholder);
function notice(words, long = 3200, act = null) {
  put($('notice'), spoken(words));
  if (act) {
    const button = element('button', act[0], { type: 'button' });
    button.addEventListener('click', () => { $('notice').classList.remove('on'); act[1](); });
    $('notice').append(button);
  }
  $('notice').classList.add('on');
  clearTimeout(quiet);
  quiet = setTimeout(() => $('notice').classList.remove('on'), long);
}

const keep = (name, value) => { try { sessionStorage.setItem(name, value); } catch { /* then a reload begins with the newest */ } };
let before = '';
try { before = sessionStorage.getItem('seen') ?? ''; } catch { /* the same */ }

function element(kind, text, more = {}) {
  const made = Object.assign(document.createElement(kind), more);
  if (text !== undefined) put(made, text);
  return made;
}

let newest = ''; // the last one the agent showed, for the user may look at an earlier one
/** Who looks at something else stays there, and hears in a line what was built */
async function later(id) {
  const built = await oncemore(() => fetch(`scenes/${id}.json`, { cache: 'no-store' })).then((got) => got.json(), () => null);
  const words = built?.news?.words ?? '';
  const told = !built?.area ? 'Your agent goes on building.' : words === 'A new area' ? `New area: ${built.title}` : words.startsWith('New: ') ? `New in ${built.title}: ${words.slice(5)}` : words ? `${built.title}: ${words}` : `${built.title} was changed.`;
  notice(told, 12000, ['Show it', () => show(id).catch(trouble)]);
}

/** What an agent shows. The network may change while a part of it is on its way: then it is asked for once more, for nobody asks for it again */
async function surely(id, live) {
  for (let tries = 1; ; tries += 1) {
    try { return await show(id, false, live); } catch (err) {
      if (tries > 7 || last !== id || !/failed to fetch|network ?error|load failed/i.test(err?.message)) throw err; // as the browsers say it. Any other fault is told at once
      await new Promise((done) => { setTimeout(done, tries * 700); });
      if (last !== id) return undefined; // another one came meanwhile
    }
  }
}

/** again: the user took it from the earlier ones, or from the list, where key is its row. live: what was just built, which must not take away what the user is busy with */
async function show(id, again = false, live = false, key = '') {
  if (live && (scene && scene.id !== newest || !$('note').hidden)) return later(id);
  last = id;
  const read = await oncemore(() => fetch(`scenes/${id}.json`, { cache: 'no-store' }));
  if (!read.ok) throw new Error(`The scene ${id} is missing`);
  const wanted = await read.json();
  if (last !== id) return;
  const same = scene && scene.name === wanted.name && !again && !unseen;
  const inside = Boolean(scene?.eye);
  reel.stop();
  await world.show(wanted);
  if (last !== id) return;
  if (scene?.id !== wanted.id) {
    flags.show(same ? flags.carried(wanted.flags, scene, wanted) : wanted.flags);
    if (JSON.stringify(flags.rows) !== JSON.stringify(wanted.flags ?? [])) send('flags', JSON.stringify(flags.rows), id);
  }
  scene = wanted;
  if (!again) newest = id;
  hand?.shows(key || (scene.area && scene.state !== 'preview' ? `area:${scene.area}` : `scene:${id}`));
  keep('seen', again ? JSON.stringify([id, key]) : '');
  plan.show(scene, key);
  about();
  world.aside = wanted.round && !$('facts').hidden && $('facts').offsetWidth < innerWidth / 2 ? $('facts').offsetWidth + 20 : 0;
  world.fit();
  if (!same || inside || wanted.eye) world.view(); // from within one sees it from another place than from outside
  await world.scale($('person').getAttribute('aria-pressed') === 'true');
  if (unseen) world.frame(0); // some pictures are only asked for once somebody draws
  await settled();
  if (last !== id) return;
  if (scene.magic) world.begin(); // a spell may be over before all of its pictures are here
  world.frame(0);
  messages.show(scene.shows);
  await reel.show(scene.reels);
  const page = scene.sounds ? cover(scene.sounds) : world.picture();
  if (!again || (key && !scene.read)) page.toBlob((blob) => send('picture', blob, id), 'image/jpeg', 0.86);
  if (!again && !unseen) {
    remember(page.toDataURL('image/jpeg', 0.7));
    told(scene.news);
    if (scene.shows?.length && scene.state === 'preview') messages.play(scene.shows.at(-1)); // the one that was just asked for
  }
  document.documentElement.dataset.ready = id;
}

/** What is new stands in a light, and the camera goes there as long as the user lets it */
function told(what) {
  news.show(what ?? {});
  if (!what?.words) return;
  const going = $('follow').getAttribute('aria-pressed') === 'true' && !news.seen;
  if (going) news.go();
  notice(what.words, 8000, going || news.seen ? null : ['Show me', () => { news.show(what); news.go(); }]);
}

/** What is read or heard begins below the words at the top, however many lines they take */
function under() {
  const { right, bottom } = document.querySelector('header').getBoundingClientRect();
  for (const list of [$('read'), $('sounds')]) {
    list.style.top = '';
    const { left, top, width } = list.getBoundingClientRect();
    if (width && right > left && bottom + 12 > top) list.style.top = `${Math.ceil(bottom + 12)}px`;
  }
}
addEventListener('resize', under);

function about() {
  document.title = `${bare(scene.title)} · Aurora preview`;
  put($('title'), scene.title);
  put($('said'), scene.said);
  const listen = Boolean(scene.sounds);
  document.body.classList.toggle('listening', listen || Boolean(scene.read));
  $('read').hidden = !scene.read;
  $('read').classList.toggle('choose', Boolean(scene.choose));
  $('read').classList.remove('painting');
  asksfor('');
  $('read').style.setProperty('--many', Math.max(1, (scene.read ?? []).filter(({ picture }) => picture).length));
  leaf($('read'), scene.read ?? [], (key) => hand?.has(key), (key) => hand.choose(key), false, play, scene.choose ? taken : null);
  $('sounds').hidden = !listen;
  list($('sounds'), scene.sounds ?? [], (take, name, voice) => {
    send('said', JSON.stringify({ words: `Take this ${voice ? 'voice' : 'sound'}: ${take} (${name})` }));
    notice('Taken. Your agent uses it with its next step. If it has stopped, tell it in the chat.', 5200);
  });
  $('texts').hidden = !scene.shows?.length;
  $('texts').querySelector('.list').replaceChildren(...(scene.shows ?? []).map((row) => {
    const button = element('button', undefined, { type: 'button', title: 'See it as a player does' });
    button.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4.5v15l12-7.5z"/></svg>';
    const words = element('span');
    words.append(element('b', row.text.replaceAll('\n', ' / ')), element('small', row.when));
    button.append(words);
    button.addEventListener('click', () => (messages.now?.row === row ? messages.stop() : messages.play(row)));
    return button;
  }));
  $('reels').hidden = !scene.reels?.length;
  $('reels').querySelector('.list').replaceChildren(...(scene.reels ?? []).map((row) => {
    const button = element('button', undefined, { type: 'button', title: 'See it as players do. Esc ends it' });
    button.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4.5v15l12-7.5z"/></svg>';
    const words = element('span');
    words.append(element('b', row.name), element('small', `${Math.round(row.lasts)} seconds, ${row.when}`));
    button.append(words);
    button.addEventListener('click', () => { const on = reel.now === row; messages.stop(); reel.stop(); if (!on) reel.play(row); });
    return button;
  }));
  $('heard').hidden = !scene.heard?.length;
  buttons($('heard').querySelector('.list'), scene.heard ?? []);
  $('state').hidden = !scene.state;
  $('state').textContent = { preview: `${scene.number ? `Preview ${scene.number}` : 'Only a preview'}: nothing is made yet`, made: scene.where ? `Made in ${scene.where}` : 'It is made', game: 'From the game', sounds: 'Listen, and take the one you like', choose: 'Look, and take the one you like',
    saved: `As it was last saved${scene.where ? ` in ${scene.where}` : ''}`, live: `Live from ${scene.where}` }[scene.state] ?? '';
  for (const state of ['made', 'live']) $('state').classList.toggle(state, scene.state === state);
  $('follow').hidden = !scene.tiles;
  $('hears').hidden = !scene.earshot;
  if (ears.area === scene.area) ears.again(); else ears.off();
  ears.area = scene.area;
  $('yes').hidden = scene.state !== 'preview';
  const facts = [...(scene.lines ?? []).map(({ who, said }, n) => [who, said, shade(n)]), ...(scene.facts ?? [])];
  $('facts').querySelector('dl').replaceChildren(...facts.flatMap(([name, value, color, picture, form]) => {
    const told = element('dd');
    if (color) told.append(Object.assign(element('i'), { style: `background:${color}` }));
    told.append(value);
    if (form === 'wide') return wide(name, picture);
    if (picture) told.append(Object.assign(element('img'), { src: picture, alt: name ? `Portrait of ${name}` : 'Portrait', className: name ? 'small portrait' : 'portrait' }));
    return name ? [element('dt', name), told] : [told];
  }));
  $('facts').hidden = !facts.length;
  asks();
  $('notes').hidden = !scene.notes?.length;
  $('notes').querySelector('ul').replaceChildren(...(scene.notes ?? []).map((note) => element('li', note)));
  $('before').hidden = !scene.before;
  for (const name of ['day', 'dusk', 'night']) document.querySelector(`[data-light=${name}]`).hidden = Boolean(scene.fixed) && name !== 'day';
  document.querySelector('[data-light=day] span').textContent = scene.fixed ? 'As set' : 'Day';
  if (scene.magic && world.light === 'day') light('night'); // light is seen in the dark
  if (scene.begin && !scene.fixed) light(scene.begin); // and so are northern lights
  if (scene.fixed && ['dusk', 'night'].includes(world.light)) light('day');
  $('person').hidden = !scene.person;
  $('tags').replaceChildren(...(scene.tags ?? []).map(([, , , name]) => element('span', name)));
  moves();
  tagged();
  under();
}

/** One of several pictures. The others can still be looked at, and the agent hears only of the last one. change: they don't take it, they want it otherwise. What they have written goes along,
 *  whether they wrote it before or after they pressed the button */
let askedAbout = ''; // the picture that the line at the bottom is about
function taken(which, button, change = false) {
  const more = which === 'more';
  const words = change || (more && scene.read.some((part) => part.change)) ? $('words').value.trim() : '';
  for (const other of $('read').querySelectorAll('.take')) other.setAttribute('aria-pressed', String(other === button));
  if (change && !words) {
    askedAbout = which;
    asksfor(which);
    $('words').focus();
    return;
  }
  send('said', JSON.stringify({ ask: scene.choose, answer: which, words }));
  if (words) $('words').value = '';
  asksfor('');
  if (change || more) $('read').classList.add('painting');
  notice(change ? `Picture ${which} is changed: ${words}. That takes up to a minute.` : more ? `Others are painted${words ? `: ${words}` : ''}. That takes up to a minute.` : `You took number ${which}. If your agent has stopped, tell it in the chat.`, change || more ? 20000 : 5200);
}
/** The line at the bottom says which picture it is about */
function asksfor(which) {
  askedAbout = which;
  $('words').placeholder = which ? `What shall be different on picture ${which}? Such as: a bigger head, the runes in red` : scene?.read?.some((part) => part.change) ? 'What shall be different? Write it here, and press "Change this one" below a picture.' : hint;
}
/** They wrote first and pressed Enter: with one picture it is that one, with several they say which */
function changed(words) {
  const buttons = [...$('read').querySelectorAll('[data-change]')];
  const one = askedAbout ? buttons.find((button) => button.dataset.change === askedAbout) : buttons.length === 1 ? buttons[0] : null;
  if (one) taken(one.dataset.change, one, true);
  else notice(`Which one? Press "Change this one" below it${scene.read.some(({ take }) => take?.[0] === 'more') ? ', or the button at the bottom for new ones like that' : ''}. Your words stay here: ${words}`, 8000);
}
$('read').addEventListener('click', (event) => {
  if (!scene?.choose || !event.target.matches('img')) return;
  Object.assign($('large').querySelector('img'), { src: event.target.src, alt: event.target.alt });
  $('large').showModal();
});

/** What the user can turn on, such as pictures before a model: a switch for each, always in sight, also after they said no to it once */
function switches(rows) {
  $('switches').hidden = !rows.length;
  $('switches').replaceChildren(...rows.map(({ name, title, on, about: does }) => {
    const button = element('button', undefined, { type: 'button', title: `${does} A click turns it ${on ? 'off' : 'on'}.` });
    button.setAttribute('role', 'switch');
    button.setAttribute('aria-checked', String(on));
    button.append(element('i'), element('span', title), element('b', on ? 'on' : 'off'));
    button.addEventListener('click', () => {
      send('said', JSON.stringify({ ask: `offer ${name}`, answer: on ? 'off' : 'on' }));
      if ($('ask').dataset.id === `offer ${name}`) ask(null);
      switches(rows.map((row) => (row.name === name ? { ...row, on: !on } : row)));
      notice(`${title} is ${on ? 'off' : 'on'} now.`, 4000);
    });
    return button;
  }));
  belowSwitches();
}

/** What is known about the thing begins below the switches if there isn't room beside them, as in the window of our own toolset */
function belowSwitches() {
  $('about').style.removeProperty('--down');
  const row = $('switches').getBoundingClientRect();
  if (innerWidth > 760 && row.width && row.right > innerWidth - 338) $('about').style.setProperty('--down', '46px');
}
addEventListener('resize', belowSwitches);

/** A fact that is a wide picture: a click shows it as large as the window */
function wide(name, picture) {
  const told = element('dd', undefined, { className: 'wide' });
  const button = element('button', undefined, { type: 'button', title: 'Show it large' });
  button.append(element('img', undefined, { src: picture, alt: name }), element('span', name));
  button.addEventListener('click', () => {
    Object.assign($('large').querySelector('img'), { src: picture, alt: name });
    $('large').showModal();
  });
  told.append(button);
  return [told];
}
$('large').addEventListener('click', () => $('large').close());

/** What the user asked for. It is counted after the picture, so it may come later than the scene */
const counts = new Map(); // scene -> the newest list
function asks() {
  const [{ id, state }, rows] = [scene, counts.get(scene.id) ?? scene.asked];
  ticks($('asks'), rows, (words, now) => (state !== 'preview' || now === 'crossed out' ? null : ['Leave out', () => {
    send('said', JSON.stringify({ words: `Leave out: "${words}"` }), id);
    counts.set(id, rows.map((row) => (row.words === words ? { ...row, state: 'crossed out', why: '' } : row)));
    asks();
    notice('Left out. Your agent hears it with its next step.', 5200);
  }]));
  $('about').hidden = [...$('about').children].every((part) => part.hidden || part.id === 'fold');
}

/** The list of the user's tags */
function tagged() {
  $('tagged').hidden = !flags.all.length;
  $('tagged').querySelector('div').replaceChildren(...flags.all.map((flag) => {
    const row = element('button', undefined, { type: 'button' });
    const what = element('span', flags.called(flag));
    if (flag.words) what.append(element('i', flag.words));
    row.append(element('b', flag.n), what);
    row.addEventListener('click', () => flags.look(flag));
    return row;
  }));
  if (flags.all.length) $('words').placeholder = spoken(`Such as: make tag ${flags.all.at(-1).n} darker. Your agent hears it with its next step.`);
  else asksfor(askedAbout);
  $('about').hidden = [...$('about').children].every((part) => part.hidden || part.id === 'fold');
}

/** Python keeps them, and gets a picture of each new one from where the user stood */
let untold = false; // since the last words to the agent
/** What nothing lies over: beside the list of facts, and above the line for words */
function open() {
  const [side, line] = [$('about'), $('say')].map((one) => one.getBoundingClientRect());
  const wide = side.width && side.width < innerWidth * 0.5 ? side.left : innerWidth;
  return [0, 0, wide, line.height ? line.top : innerHeight];
}
const messages = new Messages(world, $('onscreen'), open);
messages.turned = (row) => {
  document.body.classList.toggle('reading', Boolean(row));
  [...$('texts').querySelectorAll('button')].forEach((button, n) => button.setAttribute('aria-pressed', String(scene?.shows?.[n] === row)));
};
const reel = new Reel(world, messages, $('onscreen'));
reel.turned = (row) => {
  const back = document.activeElement === $('endfilm') || document.activeElement === document.body;
  document.body.classList.toggle('filming', Boolean(row));
  $('endfilm').hidden = !row;
  if (row) $('endfilm').focus({ preventScroll: true });
  [...$('reels').querySelectorAll('button')].forEach((button, n) => button.setAttribute('aria-pressed', String(scene?.reels?.[n] === row)));
  if (!row && back) $('reels').querySelector('button')?.focus({ preventScroll: true });
};
$('endfilm').addEventListener('click', () => reel.stop());
addEventListener('keydown', (event) => { if (event.key === 'Escape' && reel.now) { event.stopPropagation(); reel.stop(); } }, true);
const flags = new Flags(world, $('flags'), $('note'), (what, flag) => {
  untold = flags.all.length > 0;
  tagged();
  if (what === 'new') {
    world.frame(0);
    flag.seen = flags.seen(1, 1).filter(([, , , there]) => there).map(([{ n }]) => n);
    flag.shot = `${scene.id}-tag${flag.n}`;
    world.picture(undefined, true).toBlob((blob) => send('picture', blob, flag.shot), 'image/jpeg', 0.86);
    if (flags.all.length === 1) notice('Tag 1 is set. Write what you want there, or say it in the chat: "make tag 1 darker".', 6000);
  }
  send('flags', JSON.stringify(flags.rows));
}, () => {
  const about = $('about').getBoundingClientRect();
  return [about.width && !$('about').classList.contains('folded') && about.left > innerWidth / 2 ? about.left - 10 : innerWidth - 8, $('tools').getBoundingClientRect().top];
});
const hint = $('words').placeholder;
const news = new News(world);

const hand = new URLSearchParams(location.search).has('camera') ? null : new Switcher($('hand'), $('all'), (what) => fetch('wants', { method: 'POST', body: JSON.stringify(what) }).catch(() => {}),
  (id, key) => show(id, true, false, key).then(marked, trouble));

const plan = new Plan($('plan'), $('around'), (key) => hand?.look(key), (id, key) => show(id, true, false, key).then(marked, trouble));

const mover = () => (scene?.tiles ? null : world.acting ? { moves: [], now: null } : world.models.find((model) => model.moves.length) ?? null); // in an area everybody just stands there

const oddIn = (name) => mover()?.moves.find((move) => move.name === name)?.userData?.odd ?? []; // [[time, what everybody would see is wrong with it]]

function moves() {
  const model = mover();
  $('moves').hidden = !model;
  if (!model) return;
  const { known, others } = sorted(model.moves.map(({ name }) => name));
  const button = (name) => {
    const made = element('button', called(name), { type: 'button', title: name });
    made.setAttribute('role', 'option');
    made.dataset.move = name;
    if (oddIn(name).length) made.classList.add('odd');
    made.addEventListener('click', () => {
      for (const one of world.models) if (one.moves.some((move) => move.name === name)) one.play(name);
      world.moving = true;
      playing();
    });
    return made;
  };
  const list = $('moves').querySelector('.list');
  list.hidden = Boolean(world.acting); // who acts knows what to do when
  const few = known.length ? known : others;
  list.replaceChildren(...few.map(button));
  if (known.length && others.length) {
    const more = element('button', `${others.length} more`, { type: 'button', className: 'more' });
    more.classList.toggle('odd', others.some((name) => oddIn(name).length));
    more.addEventListener('click', () => more.replaceWith(...others.map(button)));
    list.append(more);
  }
  playing();
}

function playing() {
  const name = mover()?.now?.clip.name;
  for (const button of $('moves').querySelectorAll('[data-move]')) button.setAttribute('aria-selected', button.dataset.move === name);
  const wrong = oddIn(name).map(([time, said]) => {
    const made = element('button', `${said}.`, { type: 'button', title: 'Show that moment' });
    made.addEventListener('click', () => {
      world.moving = false;
      for (const model of world.models) model.at(Math.max(0, time));
      playing();
    });
    return made;
  });
  $('odd').hidden = !wrong.length;
  $('odd').replaceChildren(...wrong);
  $('pause').innerHTML = world.moving ? '<svg viewBox="0 0 24 24"><path d="M8 5v14M16 5v14"/></svg>' : '<svg viewBox="0 0 24 24"><path d="M7 4.5l12 7.5-12 7.5z"/></svg>';
  $('pause').setAttribute('aria-label', world.moving ? 'Pause' : 'Go on');
}

function remember(picture) {
  const live = scene.state === 'live' && scene.name; // of what is being built only the newest picture stays
  const old = earlier.findIndex((one) => one.id === scene.id || live && one.live === live);
  if (old >= 0) earlier.splice(old, 1);
  earlier.push({ id: scene.id, title: scene.title, picture, live });
  earlier.splice(0, Math.max(0, earlier.length - 7));
  $('earlier').replaceChildren(...(earlier.length > 1 ? earlier.map((one) => {
    const row = element('li');
    const button = element('button', undefined, { type: 'button', title: bare(one.title) });
    button.append(Object.assign(new Image(), { src: one.picture, alt: '' }), element('span', one.title));
    button.setAttribute('aria-current', one.id === scene.id);
    button.addEventListener('click', () => show(one.id, true).then(marked, trouble));
    row.append(button);
    row.dataset.scene = one.id;
    return row;
  }).reverse() : []));
}

function marked() {
  for (const row of $('earlier').children) row.firstChild.setAttribute('aria-current', row.dataset.scene === scene.id);
}

function light(name) {
  world.lit(name);
  for (const button of document.querySelectorAll('[data-light]')) button.setAttribute('aria-pressed', button.dataset.light === name);
}

const pressed = (id, on = $(id).getAttribute('aria-pressed') !== 'true') => {
  $(id).setAttribute('aria-pressed', on);
  return on;
};

/** The user has taken the camera: from now on it stays where they leave it */
const mine = () => { news.flight = null; pressed('follow', false); };

const looks = ['picture', 'shape', 'lines'];
let look = 0;
const act = {
  person: () => world.scale(pressed('person')),
  spin: () => { world.controls.autoRotate = pressed('spin'); },
  plain: () => {
    look = (look + 1) % 3;
    world.plain(looks[look]);
    $('plain').setAttribute('aria-pressed', look > 0);
  },
  home: () => { mine(); world.view(); },
  follow: () => { if (pressed('follow')) news.go(); else news.flight = null; },
  pause: () => { world.moving = !world.moving; playing(); },
  slow: () => { const on = pressed('slow'); for (const model of world.models) model.speed = on ? 0.25 : 1; },
  before: () => { const back = scene.before; if (back) show(back, true).then(marked, trouble); },
  flag: () => {
    const on = pressed('flag');
    $('view').classList.toggle('flagging', on);
    if (on) notice('Click on a thing or a spot to tag it.', 4000);
    else flags.choose(null);
  },
  untag: () => flags.remove(null),
  fold: () => fold(!$('about').classList.contains('folded')),
};
for (const [id, what] of Object.entries(act)) $(id).addEventListener('click', what);
for (const button of document.querySelectorAll('[data-light]')) button.addEventListener('click', () => light(button.dataset.light));

addEventListener('keydown', (event) => {
  if (event.key === '/' && !event.target.matches('input:not([type=range])')) { event.preventDefault(); hand?.open(true); return; }
  if (event.target.matches('input, #hand *, #read, #read *, #ask *') || event.ctrlKey || event.metaKey || event.altKey) return;
  if (event.key === 'Escape' && $('view').classList.contains('flagging')) act.flag();
  const what = { p: act.person, t: act.spin, w: act.plain, r: act.home, f: act.follow, g: act.flag, s: () => $('hears').hidden || $('hears').click(), ' ': act.pause, b: act.before }[event.key.toLowerCase()];
  const lights = ['day', 'dusk', 'night', 'torch'][Number(event.key) - 1];
  if (lights) light(lights);
  const way = { arrowright: 1, arrowdown: 1, arrowleft: -1, arrowup: -1 }[event.key.toLowerCase()];
  if (way) { event.preventDefault(); hand?.step(way); }
  if (what && !(event.key === ' ' && event.target.matches('button'))) { event.preventDefault(); what(); }
});

$('time').addEventListener('input', () => {
  sliding = true;
  world.moving = false;
  if (world.acting) world.acting.at(Number($('time').value) * world.acting.round);
  else for (const model of world.models) model.at(Number($('time').value) * (model.now?.seconds ?? 1));
  playing();
});
$('time').addEventListener('change', () => { sliding = false; });
world.onframe = () => {
  const { clientWidth, clientHeight } = $('view');
  world.names(clientWidth, clientHeight).forEach(({ x, y, seen }, n) => {
    const tag = $('tags').children[n];
    if (tag) Object.assign(tag.style, { transform: `translate(${Math.round(x)}px, ${Math.round(y + 6)}px) translateX(-50%)`, visibility: seen ? '' : 'hidden' });
  });
  flags.update(clientWidth, clientHeight);
  const now = world.acting ? { action: world.acting, seconds: world.acting.round } : mover()?.now;
  if (!now) return;
  const time = now.action.time % (now.seconds || 1);
  if (!sliding) $('time').value = time / (now.seconds || 1);
  $('seconds').textContent = `${time.toFixed(1)} s`;
};

/** What a page of the wiki offers here: its words go into the box for the agent, and its person sends them. Without an agent there is no such box */
const intoBox = (words) => { document.querySelector('.findbox')?.close(); $('words').value = words; $('words').focus(); };
const ASKS = { says: { words: 'Say this', title: 'Put these words into the box for your agent', does: intoBox },
  tries: { words: 'Ask for this', title: 'Put this call into the box for your agent', does: (tool, given, code) => intoBox(`Do this for me: ${code}`) } };
for (const [way, its] of Object.entries(ASKS)) Object.defineProperty(ways, way, { get: () => ($('say').checkVisibility() ? its : undefined) });

$('say').addEventListener('submit', (event) => {
  event.preventDefault();
  flags.choose(null);
  const words = $('words').value.trim() || (untold ? 'Look at my tags.' : '');
  if (!words) return;
  untold = false;
  if (scene?.choose && $('read').querySelector('[data-change]')) { changed(words); return; }
  send('said', JSON.stringify({ words }));
  $('words').value = '';
  notice('Your agent reads this with its next step. If it has stopped, tell it in the chat.', 5200);
});
$('yes').addEventListener('click', () => {
  flags.choose(null);
  untold = false;
  send('said', JSON.stringify({ words: $('words').value.trim(), yes: true }));
  $('words').value = '';
  notice('Said yes. If your agent has stopped, tell it in the chat.', 5200);
});

/** A question that lies over the page until the user answers it: how it goes on after they stopped everything, or whether something may be done that can't be shown first.
 *  beside: only an offer, in a small card that stands in nobody's way. An answer can bring its own words for what comes of it */
const THEN = { on: 'It goes on.', back: 'The last step is taken back. That takes a moment.', other: 'Your agent hears it.', yes: 'It may.', no: 'Then it does not.' };
/** The question waits at the top, small, and all behind it can be looked at and clicked: who shall decide has to see what is there */
function lookfirst(on) {
  $('ask').classList.toggle('small', on);
  document.body.classList.toggle('looks', on);
  $('lookfirst').textContent = on ? 'Decide' : 'Look first';
  $('lookfirst').setAttribute('aria-expanded', String(!on));
}
$('lookfirst').addEventListener('click', () => lookfirst(!$('ask').classList.contains('small')));
function ask(what) {
  const [form, words] = [$('ask'), $('ask').elements.words];
  const same = !form.hidden && what && form.dataset.id === what.id;
  if (!same) lookfirst(false);
  form.hidden = !what;
  document.body.classList.toggle('asked', Boolean(what) && !what.beside);
  if (!what) { form.dataset.id = ''; return; }
  form.classList.toggle('beside', Boolean(what.beside));
  form.setAttribute('role', what.beside ? 'dialog' : 'alertdialog');
  form.dataset.id = what.id;
  put($('asktitle'), what.title);
  put($('asktext'), what.text);
  if (!same) words.value = '';
  words.hidden = !what.words;
  Object.assign(words, { placeholder: what.words });
  words.setAttribute('aria-label', what.words || 'Your words');
  form.querySelector('.answers').replaceChildren(...what.answers.map(([key, label, then]) => {
    const button = element('button', label, { type: 'button' });
    button.dataset.answer = key;
    button.addEventListener('click', () => pressed_it(key, then));
    return button;
  }));
  if (!same && what.words) words.focus();
}
function pressed_it(key, then) {
  const form = $('ask');
  const words = form.elements.words.value.trim();
  if (key === 'other' && !words) { // the next question would only be: what?
    form.elements.words.focus();
    form.elements.words.placeholder = 'What shall be different? Write it here.';
    return;
  }
  send('said', JSON.stringify({ ask: form.dataset.id, answer: key, words }));
  ask(null);
  notice(then ?? `${THEN[key] ?? 'Your agent hears it.'} If your agent has stopped, tell it in the chat.`, then ? 9000 : 6000);
}
$('ask').addEventListener('submit', (event) => { event.preventDefault(); if ($('ask').elements.words.value.trim()) pressed_it('other'); }); // Enter in the line: what stands there

// what is under the pointer, by its name
const ray = new THREE.Raycaster();
const ground = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
const spot = ({ clientX, clientY }) => {
  const box = $('view').getBoundingClientRect();
  return [(clientX - box.left) / box.width * 2 - 1, 1 - (clientY - box.top) / box.height * 2];
};
const place = () => {
  const at = scene.places && ray.ray.intersectPlane(ground, new THREE.Vector3());
  const [, , , , name, size] = (at && scene.places.find(([x1, y1, x2, y2]) => at.x >= x1 && at.x <= x2 && -at.z >= y1 && -at.z <= y2)) ?? [];
  return name && `${name}, ${size}`;
};
let asked = 0; // to look past a whole area takes a moment: once for each picture is enough
$('view').addEventListener('wheel', mine, { passive: true });
$('view').addEventListener('pointermove', (event) => {
  if (event.buttons && down && Math.hypot(event.clientX - down.clientX, event.clientY - down.clientY) > 5) mine();
  if (scene && !event.buttons && $('view').classList.contains('flagging')) {
    cancelAnimationFrame(asked);
    asked = requestAnimationFrame(() => {
      const what = flags.under(...spot(event));
      $('name').hidden = !what;
      put($('name'), what);
      Object.assign($('name').style, { left: `${event.clientX}px`, top: `${event.clientY}px` });
    });
    return;
  }
  if (event.buttons || !scene || ((scene.things?.length ?? 0) < 2 && !scene.places)) { $('name').hidden = true; return; }
  world.camera.updateMatrixWorld(); // see under() in world.js
  ray.setFromCamera(new THREE.Vector2(...spot(event)), world.camera);
  const [hit] = world.models.flatMap((model) => ray.intersectObject(model.root, true).slice(0, 1).map(({ distance }) => ({ distance, model }))).sort((a, b) => a.distance - b.distance);
  const name = hit?.model.about.name ?? place();
  $('name').hidden = !name;
  if (!name) return;
  put($('name'), name);
  Object.assign($('name').style, { left: `${event.clientX}px`, top: `${event.clientY}px` });
});

// a click without a drag sets a tag, as long as the button Tag is pressed
let down = null;
$('view').addEventListener('pointerdown', (event) => { down = event.isPrimary && !event.button ? event : null; });
$('view').addEventListener('click', (event) => { // not sooner: the click of a tap would go to the new flag, and close its note
  const far = down ? Math.hypot(event.clientX - down.clientX, event.clientY - down.clientY) : Infinity;
  if (!$('view').classList.contains('flagging') || !scene || far > (down.pointerType === 'mouse' ? 5 : 12)) return;
  $('name').hidden = true; // else it lies over the note
  if (!flags.put(...spot(event))) notice(flags.all.length > 29 ? 'These are as many tags as fit. Remove some first.' : 'There is nothing to tag.');
});

function trouble(err) {
  console.error(err);
  notice('That could not be shown. Your agent hears why.', 5000);
  send('trouble', String(err?.stack ?? err), last ?? '');
}
addEventListener('error', (event) => trouble(event.error ?? event.message));
addEventListener('unhandledrejection', (event) => trouble(event.reason));

/** In a frame there is less room, so what it is and what it can do waits behind a button */
function fold(on) {
  $('about').classList.toggle('folded', on);
  $('fold').setAttribute('aria-expanded', !on);
  $('fold').hidden = false;
}
if (document.documentElement.classList.contains('framed')) fold(true);

light('day');
const search = new URLSearchParams(location.search);
const heard = new EventSource(search.has('camera') ? 'news?camera' : search.has('unseen') ? 'news?unseen' : 'news');
if (search.has('camera')) camera(search.has('small'));
else heard.addEventListener('open', () => hand.hears());
if (hand && !unseen) {
  speak.start({ tell: (words, bad) => notice(words, bad ? 9000 : 5000), back: 'The switch Voice input at the top of this page brings it back.' });
  for (const box of [$('words'), $('note').elements.about, $('ask').elements.words]) speak.beside(box);
}
if (hand) heard.addEventListener('message', (event) => {
  const what = JSON.parse(event.data);
  hand.heard(what);
  if (what.lost && what.ask === hand.me) notice(what.lost, 6000);
  if ('ask' in what && (what.ask === null || what.ask.answers)) ask(what.ask);
  if (what.switches) { switches(what.switches); speak.fresh(); }
  if (what.show && before) { // after a reload the user is where they were
    const [id, key] = JSON.parse(before);
    before = '';
    newest = what.show;
    show(id, true, false, key).catch(() => show(what.show).catch(trouble));
  } else if (what.show && !(unseen && what.seen)) {
    if (unseen) deliver('came', '', what.show);
    surely(what.show, what.live).catch(trouble);
  }
  if (what.tags && what.tags === scene?.id) fetch(`scenes/${scene.id}.json`, { cache: 'no-store' }).then((got) => got.json()).then((now) => { flags.show(now.flags); tagged(); }).catch(() => {}); // the user set them on the phone
  if (what.asked) {
    fetch(`scenes/${what.asked}.json`, { cache: 'no-store' }).then((got) => got.json()).then((now) => { counts.set(what.asked, now.asked); if (scene?.id === what.asked) asks(); }).catch(() => {});
  }
  if (what.news) later(what.news); // a question that is not answered yet stays
  if (what.notice) notice(what.notice, 5000);
});

/** Nobody looks at this page: it only takes pictures for the phone, one order after the other, and draws nothing in between. small: only those for the list */
function camera(small) {
  world.renderer.setAnimationLoop(null);
  const post = (place, name, what) => fetch(`${place}/${scene.id}${place === 'picture' ? '-' : '/'}${name}`, { method: 'POST', body: what }).then((got) => { if (!got.ok) throw new Error(`${name} could not be kept`); });
  const album = new Album(world, flags, news, post, reel);
  const take = async (wish) => {
    let told;
    try {
      if (scene?.id !== wish.scene) await show(wish.scene, true);
      else if (!small) flags.show((await fetch(`scenes/${scene.id}.json`, { cache: 'no-store' }).then((got) => got.json())).flags); // others may have set some since then
      told = await album.take(scene, wish);
    } catch (err) {
      told = { trouble: String(err?.message ?? err).slice(0, 300) };
    }
    await fetch(`captured/${wish.scene}`, { method: 'POST', body: JSON.stringify({ ...told, id: wish.id }) }).catch(() => {});
  };
  let work = Promise.resolve();
  heard.addEventListener('message', (event) => {
    const what = JSON.parse(event.data);
    if (what.show && !what.live && !small) work = work.then(() => show(what.show)).catch(trouble);
    if (what.capture) work = work.then(() => take(what.capture));
  });
  let lost = 0; // without its server nobody needs it any more
  heard.addEventListener('open', () => { lost = 0; });
  heard.addEventListener('error', () => { lost += 1; if (lost > 3) close(); });
}
globalThis.stage = world;
