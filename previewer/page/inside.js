// From where in a room one sees best what it is about. In the numbers of the game: x to the east, y to the north, z up, meters. Whether a wall is in the way knows only world.js.
const HIGH = [1.9, 2.9]; // of the eye above the floor
const GAPS = [-3.75, -1.25, 1.25, 3.75]; // of a tile: so many places to stand on each side
const NEAR = 2.6; // closer than that a thing hides the rest
const MOST = 90;
const HEART = /throne|altar|shrine|dais|stage|(^|\W)(bar|counter|statue of)(\W|$)|portal|coffin|sarcophag/i; // what a room is about, even with nobody there. The same as in viewpoint.py
const ONE = 3; // somebody with a name of their own. Of two guards or three servants each counts half as much

/** The places of an area that one looks at from within -> [[number, what it is, its tiles]]: its rooms, or outside the spot where most people are, as if it was a room. The strip of a scene (see Album.strip)
    may name one room or a spot, and it has a place where nobody is, too: where most things are, else the middle of it all. rooms: those of the area, first the one that matters, or none */
export function places({ strip, things = [], size, tiles = [], inside, eye }, rooms) {
  const tile = ({ at }) => at.slice(0, 2).map((v) => Math.floor(v / 10));
  const own = rooms.find(([n, , some]) => (strip?.room ? n === strip.room : strip?.at && some.some((one) => String(one) === String(tile(strip)))));
  if (own) return [own];
  if (!strip?.at && (rooms.length || inside || eye)) return rooms;
  const somebody = (kind) => things.filter(({ is }) => is?.[0] === kind).map(tile);
  let some = strip?.at ? [tile(strip)] : somebody('creature');
  if (!some.length) some = somebody('coming');
  if (!some.length && strip) some = things.filter(({ is }) => is).map(tile);
  if (!some.length && strip) some = [tile({ at: [0, 1].map((k) => (size[0][k] + size[1][k]) / 2) })];
  if (!some.length) return [];
  const close = ([x, y]) => some.filter(([a, b]) => Math.hypot(a - x, b - y) < 1.5).length;
  const [x, y] = some.reduce((best, one) => (close(one) > close(best) ? one : best));
  const there = new Set(tiles.flatMap(({ spots }) => spots.map((at) => String(tile({ at })))));
  return [[0, '', [-1, 0, 1].flatMap((a) => [-1, 0, 1].map((b) => [x + a, y + b])).filter((one) => there.has(String(one)))]];
}

/** How high the ground lies in each tile, where somebody stands -> Map "east,north" -> meters. The foot of a tile isn't its ground everywhere: floor is how far above it people walk, see scenes.py: ground */
export const heights = (tiles) => new Map(tiles.flatMap(({ spots, floor = 0 }) => spots.map(([x, y, z]) => [`${Math.floor(x / 10)},${Math.floor(y / 10)}`, z + floor])));

/** The light of the strip: how bright it is at least, 0 to 255, and how white the light is that is lent to a dark one. By night it stays night. inside: candles there burn all day */
export const lit = (light, inside) => (inside || light === 'day' ? { least: 66, white: 0.55 } : light === 'dusk' ? { least: 54, white: 0.4 } : { least: 30, white: 0.15 });

/** How much all counts together that stands there. Where nothing stands, eyes() looks at the tiles: without them a wall before the eye would weigh next to nothing */
export const weight = (there, tiles) => there.reduce((sum, one) => sum + one[3], 0) || tiles.length;

/** The light from all sides of an area under the open sky, for whoever looks at it from above. Many a night has none, so nobody could read it: it gets that of a full moon, the less the more the sun gives.
    around, sun: [red, green, blue], 0 to 1 */
export function moonlit(around, sun) {
  const missing = 1 - Math.min(1, sun[0] * 0.3 + sun[1] * 0.55 + sun[2] * 0.15);
  return [0.5, 0.56, 0.76].map((least, n) => Math.max(around[n], least * missing));
}

/** What stands in a room -> [[x, y, z, how much it counts, where it looks to or null, half its width, its height]]. boxes: [half its width, its height] of each thing, tiles: [[x, y]] */
export function standing(things = [], boxes, tiles) { // a scene in which nothing stands names none
  const own = new Set(tiles.map(String));
  const many = {};
  const plain = (name = '') => name.replace(/[\d\s]+$/, '').toLowerCase();
  const somebody = (is) => ['creature', 'coming'].includes(is?.[0]);
  for (const { is, name } of things) if (somebody(is)) many[plain(name)] = (many[plain(name)] ?? 0) + 1;
  return things.flatMap(({ at, is, looks, name = '' }, n) => {
    if (!is || is[0] === 'door' || !own.has(`${Math.floor(at[0] / 10)},${Math.floor(at[1] / 10)}`)) return [];
    const [half, tall] = boxes[n] ?? [0.4, 1.8];
    const worth = somebody(is) ? ONE / (many[plain(name)] > 1 ? 2 : 1) / (is[0] === 'coming' ? 2 : 1) : HEART.test(name) ? 2 : Math.min(0.5, 0.05 + half * tall * 0.1);
    return [[at[0], at[1], at[2], worth, somebody(is) ? looks ?? null : null, half, tall]];
  });
}

/** The share of somebody that is left when something stands before them, 0 to 1. Right before their middle a thing hides half of them, somebody else more, and what stands a step aside hides less. line: see eyes */
function left([side, far], line) {
  return line.reduce((least, [other, before, , , keeps, half]) => {
    if (keeps === 1 || before > far - 0.3) return least;
    const off = Math.abs(other - side) - half / before; // from its edge, as an eye there sees it
    return Math.min(least, off < 0 ? keeps : off < 0.35 / far ? (1 + keeps) / 2 : 1);
  }, 1);
}

/** [{eye, to, rank}], the best first. there: see standing, tiles: [[x, y, z]] in tiles and meters up, wide: the width of the picture / its height, open: half of that height / distance. Somebody counts most, more from the front, and more when they are near */
export function eyes(there, tiles, wide = 1.25, open = 0.52, goal = null) {
  const middles = tiles.map(([x, y, z]) => [x * 10 + 5, y * 10 + 5, z]);
  const seen = there.length ? there : middles.map(([x, y, z]) => [x, y, z, 1, null, 1, 1]);
  const weighed = (some) => { const all = some.reduce((sum, one) => sum + one[3], 0); return [0, 1, 2].map((k) => some.reduce((sum, one) => sum + one[k] * one[3], 0) / all); };
  const close = (spot) => seen.filter((one) => Math.hypot(one[0] - spot[0], one[1] - spot[1]) < 7);
  const heart = weighed(close(seen.reduce((best, one) => { const sum = close(one).reduce((all, { 3: more }) => all + more, 0); return sum > best[1] ? [one, sum] : best; }, [seen[0], 0])[0]));
  const whole = weighed(seen);
  const goals = goal ? [goal] : [heart, whole, heart.map((v, k) => (v * 2 + whole[k]) / 3)];
  const out = [];
  for (const [mx, my, z] of middles) {
    for (const a of GAPS) {
      for (const b of GAPS) {
        const [x, y] = [mx + a, my + b];
        if (there.some(([p, q, , , , half, tall]) => tall > 1.2 && Math.hypot(p - x, q - y) < Math.max(NEAR, half + 1))) continue; // its back would fill the picture
        for (const up of HIGH) {
          for (const goal of goals) {
            const far = Math.hypot(goal[0] - x, goal[1] - y);
            if (far < 4) continue;
            const way = [(goal[0] - x) / far, (goal[1] - y) / far];
            const line = []; // who stands where: [how far aside, how far away, how much they count, whether it is somebody, what is left of whom they hide, half their width]
            for (const [p, q, , worth, looks, half, tall] of seen) {
              const [ahead, aside] = [(p - x) * way[0] + (q - y) * way[1], ((p - x) * way[1] - (q - y) * way[0])];
              const edge = Math.abs(aside) / (ahead * open * wide); // 1 at the edge of the picture
              if (ahead < 1.5 || edge > 0.88) continue;
              const turn = looks === null ? 0 : looks * Math.PI / 180; // counterclockwise from north
              const front = looks === null ? 1 : 0.3 + 0.7 * Math.max(0, (x - p) * -Math.sin(turn) + (y - q) * Math.cos(turn)) / Math.hypot(p - x, q - y); // the side of a face is half a face, a back is a back
              const low = ahead * open < up - tall * 0.5 ? 0.4 : 1; // below the picture is only its head
              line.push([aside / ahead, ahead, worth * front * Math.min(1, 9 / ahead) ** 2 * (1 - 0.6 * edge) * low, looks !== null, looks !== null ? 0.4 : tall > 1.2 && half < 1.5 ? 0.5 : 1, half]);
            }
            const rank = line.reduce((sum, one) => sum + one[2] * (one[3] ? left(one, line) : 1), 0); // nobody shall stand behind another. A candlestick there is better than a look from the side
            out.push({ eye: [x, y, z + up], to: [goal[0], goal[1], goal[2] + 1.2], rank });
          }
        }
      }
    }
  }
  return out.sort((one, other) => other.rank - one.rank).slice(0, MOST);
}
