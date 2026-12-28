// Small pictures in the lists that one chooses from, see aurora_mcp/rowlooks.py: portraits and loading screens as they are, and creatures, placeables and doors as they stand there. And one beside the setting itself
import { Pictures } from './pictures.js';
import { $, element, lookOf, thingsOf } from './small.js';

const DOTS = 256; // each way: a portrait is seen in a large tile, and on screens that show two dots where others show one
const MOST = 240; // so many are remembered
const GROUND = 'put:ground/'; // so begins the key of what is laid of tiles, see Pictures.take
const SHAPES = { portraits: 'tall', loadscreens: 'wide' }; // these are tiles side by side, the others rows with a picture before the name
const SIGNS = { portraits: 'creature', appearance: 'creature', loadscreens: 'area', placeables: 'placeable', bodybag: 'placeable', waypoint: 'waypoint' };

let pictures; // it draws with the graphics card, and there can be only a few of these in a page
const all = () => {
  pictures ??= new Pictures(null, (key) => (key.startsWith(GROUND) ? lookOf('ground', key.slice(GROUND.length)) : thingsOf(key)), () => $('work').classList.contains('busy'), DOTS);
  if (pictures.known.size > MOST) pictures.forget([...pictures.known.keys()].slice(0, pictures.known.size - MOST));
  return pictures;
};
const keyOf = (table, value) => (table === 'ground' ? `${GROUND}${value}` : `row:${table}/${value}`); // a piece of a tileset is laid as in the palette of the ground

export const signOf = (table) => SIGNS[table] ?? 'door';
export const shapeOf = (table) => SHAPES[table] ?? 'solid';

/** Each of these gets its picture as soon as it is on the screen. rows: [[the element, its value]] */
export const shown = (table, rows) => all().over(new Map(rows.map(([row, value]) => [row, keyOf(table, value)])));

/** What a tileset looks like has changed: its pieces are drawn anew */
export const forget = (code) => all().forget([...all().known.keys()].filter((key) => key.startsWith(`${GROUND}${code}/`)));

/** The picture of what is set now, before(place). Nothing comes if there is none */
export async function face(table, value, place) {
  const key = keyOf(table, value), its = all();
  if (!its.known.has(key)) its.known.set(key, await its.take(key).catch(() => null));
  const seen = its.known.get(key);
  if (!seen || !place.isConnected) return;
  const made = element('canvas', undefined, { width: DOTS, height: DOTS, className: 'face' }); // one of its own, for the other goes into the list
  made.dataset.shape = shapeOf(table);
  made.getContext('2d').drawImage(seen, 0, 0);
  place.prepend(made);
}
