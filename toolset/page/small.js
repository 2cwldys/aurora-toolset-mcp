// What all parts of the page need
import { oncemore } from '../view/oncemore.js';

export const $ = (id) => document.getElementById(id);

export function element(kind, text, more = {}) {
  const made = Object.assign(document.createElement(kind), more);
  if (text !== undefined) made.textContent = text;
  return made;
}

/** Whether a click or a tap stayed where it began. from: [x, y]. A finger is never as still as a mouse */
/** The languages of the game's texts, and the short sign of each. aurora_mcp/tongues.py calls them so, too. WOMEN: other words for a woman who plays */
export const TONGUES = { English: 'EN', French: 'FR', German: 'DE', Italian: 'IT', Spanish: 'ES', Polish: 'PL', Korean: 'KO', 'Chinese (traditional)': 'ZH-T', 'Chinese (simplified)': 'ZH-S', Japanese: 'JA' };
export const WOMEN = ', to women';

export const still = ({ clientX, clientY, pointerType, keys, moved }, [x, y]) => (keys ? !moved : Math.hypot(clientX - x, clientY - y) < (pointerType === 'touch' ? 12 : 5));

/** Whether what is clicked comes to what is chosen already: Shift or Ctrl say so, and for a finger a button, see narrow.js */
export const several = { on: false };
export const adds = (event) => event.shiftKey || event.ctrlKey || several.on;

const PATHS = { // small signs for what there is
  module: 'M12 3l8 4.5v9L12 21l-8-4.5v-9zM12 12l8-4.5M12 12v9M12 12L4 7.5', area: 'M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2zM9 4v14M15 6v14', creature: 'M12 4a3.5 3.5 0 110 7 3.5 3.5 0 010-7zM5 20c0-4 3-6.5 7-6.5s7 2.5 7 6.5',
  placeable: 'M4 9h16v10H4zM4 9l2-4h12l2 4M10 13h4', door: 'M6 21V4h12v17M4 21h16M14.5 12.5v.5', waypoint: 'M6 21V4M6 5h11l-3 3.5 3 3.5H6', store: 'M4 9l2-5h12l2 5M5 9v11h14V9M9 20v-6h6v6', sound: 'M4 10v4h3l5 4V6l-5 4zM15.5 9a4 4 0 010 6M18 6.5a8 8 0 010 11',
  trigger: 'M5 5h14v14H5zM9 9l6 6M15 9l-6 6', encounter: 'M5 5l14 14M19 5L5 19M5 15l4 4M19 15l-4 4', item: 'M12 3l7 6-7 12L5 9zM5 9h14', talk: 'M4 5h16v11H10l-5 4v-4H4z', script: 'M9 7l-5 5 5 5M15 7l5 5-5 5', quest: 'M6 3h9l4 4v14H6zM9 11h7M9 15h7',
  faction: 'M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z', palette: 'M4 5h7v6H4zM13 5h7v6h-7zM4 13h7v6H4zM13 13h7v6h-7z', fold: 'M9 6l6 6-6 6',
  window: 'M3 5h18v14H3zM3 9h18M6 7h1M12 15.5h6', set: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM16.5 13v7M13 16.5h7',
  start: 'M7 19V4l10 4-10 4M3 19c0 3 14 3 14 0s-14-3-14 0', eye: 'M2 12c3-5 6.5-7 10-7s7 2 10 7c-3 5-6.5 7-10 7s-7-2-10-7zM12 9a3 3 0 110 6 3 3 0 010-6z', hak: 'M4 8l8-4 8 4-8 4zM4 8v8l8 4 8-4V8M12 12v8M8 6l8 4', arrow: 'M6 3l12 10-5.5.8L16 20l-2.8 1.2-3.3-6.4L6 18.5z', building: 'M3 11l9-7 9 7M5.5 9.5V20h13V9.5M10 20v-6h4v6', merchant: 'M4 9l2-5h12l2 5M5 9v11h14V9M9 20v-6h6v6',
  ground: 'M3 15l5-6 4 4 3-3 6 5v4H3zM16 5.5a1.5 1.5 0 100 .1',
};

export function sign(name, className = 'sign') {
  const made = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  made.setAttribute('viewBox', '0 0 24 24');
  made.setAttribute('aria-hidden', 'true');
  made.setAttribute('class', className);
  const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  path.setAttribute('d', PATHS[name] ?? PATHS.item);
  made.append(path);
  return made;
}

/** What people call each kind of thing: one, many */
export const KINDS = { start: ['Players begin', 'Players begin'], creature: ['Creature', 'Creatures'], placeable: ['Placeable', 'Placeables'], door: ['Door', 'Doors'], waypoint: ['Waypoint', 'Waypoints'], store: ['Merchant', 'Merchants'], merchant: ['Merchant', 'Merchants'],
  sound: ['Sound', 'Sounds'], trigger: ['Trigger', 'Triggers'], encounter: ['Encounter', 'Encounters'], item: ['Item', 'Items'], area: ['Area', 'Areas'], ground: ['Ground', 'Ground'], set: ['Your sets', 'Your sets'] };

export const sayings = []; // [when, words, whether something went wrong], the newest first, as long as the window is open
let quiet;
/** A line at the bottom for some seconds */
export function notice(words, { bad = false, long = 5000 } = {}) {
  $('notice').textContent = words;
  $('notice').classList.toggle('bad', bad);
  sayings.unshift([new Date(), words, bad]);
  sayings.splice(300);
  $('notice').classList.add('on');
  clearTimeout(quiet);
  quiet = setTimeout(quieten, long * (window.patience ?? 1)); // patience: a test on a slow computer looks later than a person
}

export const quieten = () => $('notice').classList.remove('on');

/** Whether it is on a phone, which came in through the door of home.mjs. What opens something on the computer isn't offered there */
export const FAR = globalThis.document?.documentElement?.dataset?.far === 'yes';

let busy = 0;
/** What is at work stands above as long as it takes. words: "Opening ..." */
export async function during(words, work) {
  busy += 1;
  $('work').textContent = words;
  $('work').classList.add('busy');
  try {
    return await work;
  } finally {
    busy -= 1;
    if (!busy) { $('work').textContent = ''; $('work').classList.remove('busy'); }
  }
}

export const GONE = FAR ? 'The toolset is out of reach. It was closed on your computer, or the way in for phones was shut there. Under File > On my phone it has another code.' : 'The toolset is not there any more. Close this window and start it again.';
async function got(answer) {
  if (!answer.ok) console.warn(`${answer.status} for ${answer.url.slice(0, 300)}`);
  if (!answer.ok) throw new Error(GONE);
  const what = await answer.json();
  if (what.trouble) throw new Error(what.trouble);
  return what;
}
const lost = (err) => { console.warn(`No answer: ${err}`); throw new Error(GONE); };
/** A question that changes nothing is asked again before the toolset counts as gone */
export const asks = (path, more) => oncemore(() => fetch(path, more)).catch(lost);

/** Data of the engine, see aurora_mcp/panels.py. read('look', 'area:harbor') */
export const read = async (what, key) => got(await asks(`read/${what}${key === undefined ? '' : `/${encodeURIComponent(key)}`}`));

/** Tiles of an area as something that is chosen: from the southwest one to the northeast one, "tile:hall/3,4" or "tile:hall/3,4-6,5" */
export const tilesOf = (area, from, to = from) => `tile:${area}/${from}${String(to) === String(from) ? '' : `-${to}`}`;
/** The same back again, or null if it is something else, or lies in another area */
export function tilesIn(key, area) {
  const [from, to = from] = key.startsWith(`tile:${area}/`) ? key.split('/')[1].split('-').map((one) => one.split(',').map(Number)) : [];
  return from ? [from, to] : null;
}

const ENDS = { creature: 'utc', placeable: 'utp', door: 'utd', item: 'uti' }; // the blueprints that have a look of their own
export const looks = (kind) => kind in ENDS || kind === 'ground' || kind === 'set';
/** Its name among the blueprints, or '' if nobody can see it by itself */
export const seenAs = (kind, code) => (code && ENDS[kind] ? `blueprint:${code}.${ENDS[kind]}` : '');
/** What it looks like. If something was changed right after the engine had answered, that scene is gone already: then it is asked once more */
const sceneOf = async (key, again = true) => {
  const got = await asks(`scenes/${(await read('look', key)).scene}.json`, { cache: 'no-store' });
  if (got.ok) return got.json();
  if (again) return sceneOf(key, false);
  throw new Error('What it looks like was not to be found. Try it once more.');
};
export const thingsOf = async (key) => (await sceneOf(key)).things ?? [];
/** What stands there if somebody puts it into an area, as the things of a scene */
export async function lookOf(kind, code) {
  if (!looks(kind)) return [];
  const { things = [], tiles = [] } = await sceneOf(['ground', 'set'].includes(kind) ? `${kind}:${code}` : `blueprint:${code}.${ENDS[kind]}`);
  if (kind === 'set') return things; // it stands on a tile of its own only so that it is an area
  return [...tiles.flatMap(({ model, spots }) => spots.map(([x, y, z, turns]) => ({ model, at: [x, y, z], turn: turns * 90 }))), ...things];
}

/** This page among all that show the same module: another one hears what is done here, and this one needn't. The frame beside.js has the name of the page around it */
export const ME = new URLSearchParams(globalThis.location?.search ?? '').get('page') ?? Math.random().toString(36).slice(2, 12);
/** Something is done to the module, with a tool of the engine -> what it says. It throws what went wrong */
export async function answerOf(tool, given = {}, more = {}) {
  const { text, wrong, pictures } = await got(await fetch('call', { method: 'POST', body: JSON.stringify({ tool, given, page: ME, ...more }) }).catch(lost));
  if (wrong) throw new Error(text.replace(/^Error executing tool \w+: (?:\w+Error: )?/, ''));
  return { text, pictures };
}
export const call = async (...all) => (await answerOf(...all)).text;
/** A file of this computer goes to the engine as it is, with others of the same pile -> {folder: where they lie} */
export const put = async (pile, file) => got(await fetch(`put/${pile}/${encodeURIComponent(file.name)}`, { method: 'POST', body: file }).catch(lost));
/** do: 'open' lays a script into the person's own editor, 'end' takes it back from there, see outside.mjs */
export const outside = async (what) => got(await fetch('outside', { method: 'POST', body: JSON.stringify(what) }).catch(lost));
/** Something for this window's own server, which asks no engine: agents.mjs */
export const send = async (place, what) => got(await fetch(place, { method: 'POST', body: JSON.stringify(what) }).catch(lost));
export const reply = (number, answer) => fetch('answer', { method: 'POST', body: JSON.stringify({ number, answer }) });
