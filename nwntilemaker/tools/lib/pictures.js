// A picture that lies side by side with itself: does it go on there, or does everybody see where it begins anew?

/** From here on somebody sees the seam, see seam(). Pictures of the game that go on have 0.4 at most. */
export const SEEN = 0.5;
/** From here on somebody sees a line between tiles that are turned, see apart(). */
export const APART = 10;

/** An uncompressed TGA with 24 or 32 bits, as the tile maker writes them. */
export function readTga(data) {
  const [width, height, bytes] = [data.readUInt16LE(12), data.readUInt16LE(14), data[16] / 8];
  if (data[2] !== 2 || bytes < 3) throw new Error("not an uncompressed TGA in color");
  const start = 18 + data[0];
  const fromTop = (data[17] & 0x20) !== 0;
  const at = (x, y) => {
    const spot = start + ((fromTop ? y : height - 1 - y) * width + x) * bytes;
    return [data[spot], data[spot + 1], data[spot + 2]];
  };
  /** How much of a dot is there: 0 is a hole, 255 all of it. */
  const there = (x, y) => (bytes === 4 ? data[start + ((fromTop ? y : height - 1 - y) * width + x) * bytes + 3] : 255);
  return { width, height, at, there, holes: bytes === 4 };
}

const differ = (p, q) => (Math.abs(p[0] - q[0]) + Math.abs(p[1] - q[1]) + Math.abs(p[2] - q[2])) / 3;

function mean(wide, high, one) {
  let sum = 0;
  for (let y = 0; y < high; y++) for (let x = 0; x < wide; x++) sum += one(x, y);
  return sum / (wide * high);
}

/**
 * How well a picture goes on beside itself: 0 as inside of it, 1 as if two strangers met there.
 * A joint between stones that lies right at the edge is no seam, so what is near the edge counts, too.
 */
export function seam({ width: w, height: h, at }) {
  const near = (mean(w - 1, h, (x, y) => differ(at(x, y), at(x + 1, y))) + mean(w, h - 1, (x, y) => differ(at(x, y), at(x, y + 1)))) / 2;
  const strangers = (dx, dy) => mean(w, h, (x, y) => differ(at(x, y), at((x + Math.floor(dx)) % w, (y + Math.floor(dy)) % h)));
  const far = (strangers((w * 3) / 7, h / 3) + strangers(w / 3, (h * 4) / 9)) / 2;
  let worst = 0;
  for (const [long, last, spot] of [[w, h - 1, (i, line) => at(i, line)], [h, w - 1, (i, line) => at(line, i)]]) {
    const step = (a, b) => mean(long, 1, (i) => differ(spot(i, a), spot(i, b)));
    worst = Math.max(worst, step(last, 0) - Math.max(near, ...[0, 1, 2, last - 3, last - 2, last - 1].map((line) => step(line, line + 1))));
  }
  return Math.max(0, worst / Math.max(far - near, far / 5, 1));
}

/** How much the four edges differ in color as a whole, in shades of 255: the ground turns with its tiles, and a dark edge beside a bright one is seen as a line. */
export function apart({ width: w, height: h, at }) {
  const deep = Math.max(1, Math.floor(Math.min(w, h) / 6));
  const shade = (wide, high, spot) => [0, 1, 2].map((band) => mean(wide, high, (x, y) => spot(x, y)[band]));
  const edges = [shade(w, deep, (x, y) => at(x, y)), shade(w, deep, (x, y) => at(x, h - 1 - y)), shade(deep, h, (x, y) => at(x, y)), shade(deep, h, (x, y) => at(w - 1 - x, y))];
  return Math.max(...edges.flatMap((a) => edges.map((b) => Math.max(...a.map((value, band) => Math.abs(value - b[band]))))));
}

/** Whether its own pattern goes on over its edges, as that of a chess board does: its squares end right there, and seam() can't tell that from a cut. */
export function woven({ width: w, height: h, at }) {
  const side = 64;
  const small = new Float64Array(side * side);
  const dots = new Uint32Array(side * side);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const spot = Math.floor((y * side) / h) * side + Math.floor((x * side) / w);
      small[spot] += at(x, y).reduce((sum, v) => sum + v, 0) / 3;
      dots[spot]++;
    }
  }
  const gray = (x, y) => small[(y % side) * side + (x % side)] / dots[(y % side) * side + (x % side)];
  const off = (dx, dy) => mean(side, side, (x, y) => Math.abs(gray(x, y) - gray(x + dx, y + dy)));
  const far = [[27, 21], [13, 38], [41, 9], [22, 50]].reduce((sum, way) => sum + off(...way), 0) / 4;
  const again = [...Array(49).keys()].map((n) => n + 8);
  return far > 1 && Math.min(...again.map((n) => off(n, 0))) < far / 5 && Math.min(...again.map((n) => off(0, n))) < far / 5;
}

/** What somebody sees of a picture that is laid out again and again, in words. ground: it turns with its tiles. */
export function faults(picture, ground) {
  const out = [];
  if (seam(picture) >= SEEN && !woven(picture)) out.push("everybody sees where it begins anew. Its left side has to go on where its right one ends, and its top where its bottom ends");
  if (ground && apart(picture) > APART) out.push("it is darker at one edge than at another, and the ground turns with its tiles, so one sees lines between them");
  return out;
}
