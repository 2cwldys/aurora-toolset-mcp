// A short line of text as the square picture that the camera of a phone reads (ISO/IEC 18004, "QR code"): bytes, the middle strength M, sizes 1 to 6. That is room for 106 letters, and the address of this
// toolset has about fifty. Nothing is fetched for it, and nobody else learns the address
const SIZES = [[10, 1, 16], [16, 1, 28], [26, 1, 44], [18, 2, 32], [24, 2, 43], [16, 4, 27]]; // for each size: spare bytes of a block, blocks, bytes of a block
const POWERS = [], LOGS = [];
for (let n = 0, one = 1; n < 255; n += 1) { POWERS[n] = one; LOGS[one] = n; one = one << 1 ^ (one & 128 ? 0x11d : 0); }
const times = (a, b) => (a && b ? POWERS[(LOGS[a] + LOGS[b]) % 255] : 0);

/** The bytes from which a reader mends what it couldn't see */
function spare(bytes, many) {
  let by = [1];
  for (let n = 0; n < many; n += 1) by = [...by, 0].map((one, at) => one ^ times(by[at - 1] ?? 0, POWERS[n])); // (x + 1)(x + 2)(x + 4)...
  const rest = [...bytes, ...Array(many).fill(0)];
  for (let at = 0; at < bytes.length; at += 1) { const first = rest[at]; if (first) by.forEach((one, n) => { rest[at + n] ^= times(one, first); }); }
  return rest.slice(bytes.length);
}

function packed(text) {
  const bytes = [...new TextEncoder().encode(text)], size = SIZES.findIndex(([, blocks, each]) => bytes.length + 2 <= blocks * each);
  if (size < 0) throw new Error('That is too long for a picture to scan.');
  const [more, blocks, each] = SIZES[size], bits = [0, 1, 0, 0, ...bitsOf(bytes.length, 8), ...bytes.flatMap((one) => bitsOf(one, 8)), 0, 0, 0, 0], all = [];
  for (let n = 0; n < bits.length; n += 8) all.push(bits.slice(n, n + 8).reduce((sum, bit) => sum * 2 + bit, 0));
  for (let n = 0; all.length < blocks * each; n += 1) all.push(n % 2 ? 0x11 : 0xec);
  const parts = Array.from({ length: blocks }, (_, n) => all.slice(n * each, (n + 1) * each)), extra = parts.map((part) => spare(part, more));
  const mixed = [parts, extra].flatMap((some) => some[0].flatMap((_, at) => some.map((part) => part[at])));
  return [size + 1, mixed.flatMap((one) => bitsOf(one, 8))];
}
const bitsOf = (number, many) => Array.from({ length: many }, (_, n) => number >> many - 1 - n & 1);

export const MASKS = [(x, y) => (x + y) % 2, (x, y) => y % 2, (x) => x % 3, (x, y) => (x + y) % 3, (x, y) => (Math.floor(y / 2) + Math.floor(x / 3)) % 2, (x, y) => x * y % 2 + x * y % 3, (x, y) => (x * y % 2 + x * y % 3) % 2, (x, y) => ((x + y) % 2 + x * y % 3) % 2];

/** The strength and the mask, so that a reader knows them before it reads anything else */
function about(mask) {
  let rest = mask << 10; // strength M is 00
  for (let bit = 14; bit >= 10; bit -= 1) if (rest >> bit & 1) rest ^= 0x537 << bit - 10;
  return bitsOf((mask << 10 | rest) ^ 0x5412, 15);
}

/** How badly a camera would read it: long lines, blocks, what looks like a corner, and too much of one color */
function hard(rows) {
  const wide = rows.length;
  let sum = 0;
  for (const lines of [rows, rows.map((_, x) => rows.map((row) => row[x]))]) for (const line of lines) {
    const text = line.map(Number).join('');
    for (const [run] of text.matchAll(/0{5,}|1{5,}/g)) sum += run.length - 2;
    for (let at = 0; at + 11 <= wide; at += 1) if (['10111010000', '00001011101'].includes(text.slice(at, at + 11))) sum += 40;
  }
  for (let y = 1; y < wide; y += 1) for (let x = 1; x < wide; x += 1) if (rows[y][x] === rows[y][x - 1] && rows[y][x] === rows[y - 1][x] && rows[y][x] === rows[y - 1][x - 1]) sum += 3;
  return sum + 10 * Math.floor(Math.abs(rows.flat().filter(Boolean).length * 20 - wide * wide * 10) / (wide * wide));
}

/** Rows of squares, true for a dark one. mask: one of eight patterns that lie over it, else the one that reads best */
export function squares(text, mask = null) {
  if (mask === null) return MASKS.map((_, n) => squares(text, n)).map((rows) => [hard(rows), rows]).sort(([one], [other]) => one - other)[0][1];
  const [size, bits] = packed(text), wide = 17 + 4 * size, rows = Array.from({ length: wide }, () => Array(wide).fill(null));
  const ring = (cx, cy, far, dark) => { for (let y = -far; y <= far; y += 1) for (let x = -far; x <= far; x += 1) if (rows[cy + y]?.[cx + x] !== undefined) rows[cy + y][cx + x] = dark(Math.max(Math.abs(x), Math.abs(y))); };
  for (const [x, y] of [[3, 3], [wide - 4, 3], [3, wide - 4]]) ring(x, y, 4, (far) => far !== 2 && far !== 4);
  if (size > 1) ring(wide - 7, wide - 7, 2, (far) => far !== 1);
  for (let n = 8; n < wide - 8; n += 1) rows[6][n] = rows[n][6] = n % 2 === 0;
  about(mask).forEach((bit, n) => {
    rows[n < 6 ? n : n < 8 ? n + 1 : wide - 15 + n][8] = Boolean(about(mask)[14 - n]);
    rows[8][n < 8 ? wide - 1 - n : n < 9 ? 7 : 14 - n] = Boolean(about(mask)[14 - n]);
  });
  rows[wide - 8][8] = true;
  let at = 0;
  for (let right = wide - 1, up = true; right > 0; right -= 2, up = !up) {
    if (right === 6) right -= 1;
    for (let n = 0; n < wide; n += 1) for (const x of [right, right - 1]) {
      const y = up ? wide - 1 - n : n;
      if (rows[y][x] === null) { rows[y][x] = Boolean((bits[at] ?? 0) ^ (MASKS[mask](x, y) === 0 ? 1 : 0)); at += 1; }
    }
  }
  return rows;
}

/** The same as a picture for a page, always dark on white and with the edge that a camera needs */
export function scancode(text, title) {
  const NS = 'http://www.w3.org/2000/svg', rows = squares(text), wide = rows.length + 8, picture = document.createElementNS(NS, 'svg'), path = document.createElementNS(NS, 'path'), back = document.createElementNS(NS, 'rect');
  picture.setAttribute('viewBox', `0 0 ${wide} ${wide}`);
  picture.setAttribute('role', 'img');
  picture.setAttribute('aria-label', title);
  picture.setAttribute('shape-rendering', 'crispEdges');
  for (const [name, value] of [['width', wide], ['height', wide], ['fill', '#fff']]) back.setAttribute(name, value);
  path.setAttribute('fill', '#000');
  path.setAttribute('d', rows.flatMap((row, y) => row.flatMap((dark, x) => (dark ? [`M${x + 4} ${y + 4}h1v1h-1z`] : []))).join(''));
  picture.append(back, path);
  return picture;
}
