// Texts that appear for a moment in the game: here they stand where a player would read them, in their color, for as long as there, and in the end they blend into their second color as in the game.
// Python says what there is, see scenes.SHOWS: { text, how, at, seconds, color, fades, chat, title, when, spot, high }. In a text over a head and in the chat each piece can have a color of its own.
import * as THREE from 'three';

const PIECE = /<#([0-9a-f]{6})>([\s\S]*?)<\/>/g;
const EDGE = 'rgb(8 9 13 / 88%)';
const BLENDS = 0.3; // the last part of its time, in which it goes over into its second color
const HEAD = 2.1; // meters over the ground
const RISES = 26; // so far a text over a head goes up in its time
const numbers = (color) => [1, 3, 5].map((n) => parseInt(color.slice(n, n + 2), 16));

/** The pieces of a text -> [[words, color]] */
export function pieces(text, color) {
  const out = [];
  let at = 0;
  for (const hit of text.matchAll(PIECE)) {
    if (hit.index > at) out.push([text.slice(at, hit.index), color]);
    out.push([hit[2], `#${hit[1]}`]);
    at = hit.index + hit[0].length;
  }
  if (at < text.length) out.push([text.slice(at), color]);
  return out;
}

/** What color a text has after this part of its time, from 0 to 1 -> [the color, how much of it is there] */
export function shade(color, fades, part) {
  const on = Math.min(1, Math.max(0, (part - (1 - BLENDS)) / BLENDS));
  const [from, to] = [numbers(color), numbers(fades || color)];
  return [`rgb(${from.map((v, n) => Math.round(v + (to[n] - v) * on)).join(' ')})`, 1 - on];
}

/** Where the lines of a text begin, in a picture of this size -> [x, y of the first line, how it is set, height of a line]. As the script counts: from the middle of the screen, or from an edge */
export function placed(at, many, wide, high) {
  const line = Math.max(15, Math.min(24, high / 34));
  const set = at.includes('left') ? 'left' : at.includes('right') ? 'right' : 'center';
  const x = { left: line, right: wide - line, center: wide / 2 }[set];
  const from = { top: 0.16 * high, middle: high / 2 - (many - 1) * line / 2, bottom: 0.84 * high - (many - 1) * line }[at.split(' ')[0]] ?? high / 2;
  const y = set === 'center' ? from : at.startsWith('top') ? 2 * line : high - (many + 1) * line;
  return [x, y, set, line];
}

export class Messages {
  /** pane: a canvas over the whole picture that no click meets, room: -> [left, top, width, height] of what nothing lies over */
  constructor(world, pane, room) {
    Object.assign(this, { world, pane, room, all: [], now: null, turned: () => {} });
    world.ondraw = (pen, wide, high) => this.draw(pen, wide, high); // before the tags of the user, which add themselves
  }

  show(rows) {
    this.stop();
    this.all = rows ?? [];
  }

  play(row) {
    this.stop();
    this.now = { row, begun: performance.now() };
    this.turned(row);
    const step = () => {
      if (this.now?.row !== row) return;
      const part = (performance.now() - this.now.begun) / 1000 / this.lasts(row);
      if (part >= 1) this.stop();
      else {
        this.fresh(row, part);
        requestAnimationFrame(step);
      }
    };
    step();
  }

  /** A window stays until it is closed, and what floats is gone after a few seconds: the game says no number for these */
  lasts(row) { return row.seconds || { window: 12, chat: 8 }[row.how] || 5; }

  stop() {
    this.now = null;
    this.pane.getContext('2d').clearRect(0, 0, this.pane.width, this.pane.height);
    this.turned(null);
  }

  fresh(row, part) {
    const { clientWidth, clientHeight } = this.pane;
    const sharp = Math.min(2, window.devicePixelRatio || 1);
    [this.pane.width, this.pane.height] = [clientWidth * sharp, clientHeight * sharp];
    const pen = this.pane.getContext('2d');
    pen.scale(sharp, sharp);
    this.one(pen, row, part, clientWidth, clientHeight, this.room());
  }

  /** The newest one, for a picture: that shows nothing in passing */
  draw(pen, wide, high) {
    const row = this.now?.row ?? this.all.at(-1);
    if (row) this.one(pen, row, 0, wide, high, [0, 0, wide, high], 0.72); // of an area in the dark one would see nothing
  }

  one(pen, row, part, wide, high, [left, top, broad, tall], dark = 1) {
    pen.save();
    Object.assign(pen, { textBaseline: 'middle', lineJoin: 'round', strokeStyle: EDGE });
    if (row.how === 'black') {
      pen.globalAlpha = part > 0.92 ? (1 - part) / 0.08 : dark; // then the screen comes back
      pen.fillStyle = '#000';
      pen.fillRect(0, 0, wide, high);
      pen.globalAlpha = 1;
    }
    pen.translate(left, top);
    if (row.how === 'window') this.window(pen, row, broad, tall);
    else if (row.how === 'above') this.above(pen, row, part, wide, high, left, top);
    else if (row.how !== 'chat') this.lines(pen, row, part, broad, tall);
    if (row.chat || row.how === 'chat') this.chat(pen, row, tall);
    pen.restore();
  }

  lines(pen, row, part, wide, high) {
    const lines = row.text.split('\n');
    const [x, y, set, line] = placed(row.at || 'middle', lines.length, wide, high);
    const [color, there] = shade(row.color, row.fades, part);
    Object.assign(pen, { font: `600 ${Math.round(line * 0.86)}px "Lucida Console", Consolas, monospace`, textAlign: set, fillStyle: color, lineWidth: line / 5, globalAlpha: there });
    lines.forEach((words, n) => {
      pen.strokeText(words, x, y + n * line);
      pen.fillText(words, x, y + n * line);
    });
  }

  /** Over the head of whoever stands there. Without a place it stands in the middle, where players see themselves */
  above(pen, row, part, wide, high, left, top) {
    let [x, y] = [wide / 2 - left, high * 0.42 - top];
    if (row.spot) {
      const at = new THREE.Vector3(row.spot[0], row.spot[2] + (row.high ?? HEAD), -row.spot[1]).project(this.world.camera);
      if (at.z < 1 && Math.abs(at.x) < 0.95 && Math.abs(at.y) < 0.95) [x, y] = [(at.x + 1) / 2 * wide - left, (1 - at.y) / 2 * high - top];
    }
    Object.assign(pen, { font: '600 17px "Segoe UI", sans-serif', textAlign: 'left', lineWidth: 4, globalAlpha: Math.min(1, (1 - part) * 3) });
    const parts = pieces(row.text, '#f3efe4');
    let from = x - parts.reduce((sum, [words]) => sum + pen.measureText(words).width, 0) / 2;
    for (const [words, color] of parts) {
      pen.fillStyle = color;
      pen.strokeText(words, from, y - part * RISES);
      pen.fillText(words, from, y - part * RISES);
      from += pen.measureText(words).width;
    }
  }

  /** The text in lines no wider than this -> [[[words, color]]] */
  static wrapped(pen, parts, wide) {
    const lines = [[]];
    let x = 0;
    for (const [text, color] of parts) {
      for (const word of text.split(/(\n|\s+)/).filter(Boolean)) {
        const size = pen.measureText(word).width;
        if (word === '\n' || (x + size > wide && x && word.trim())) {
          lines.push([]);
          x = 0;
        }
        if (word === '\n' || (!x && !word.trim())) continue;
        lines.at(-1).push([word, color]);
        x += size;
      }
    }
    return lines;
  }

  static written(pen, lines, x, y, line) {
    lines.forEach((parts, n) => {
      let from = x;
      for (const [words, color] of parts) {
        pen.fillStyle = color;
        pen.fillText(words, from, y + n * line);
        from += pen.measureText(words).width;
      }
    });
  }

  window(pen, row, wide, high) {
    const [w, h] = [Math.min(420, wide * 0.9), Math.min(240, high * 0.7)];
    const [x, y] = [(wide - w) / 2, (high - h) / 2];
    Object.assign(pen, { fillStyle: 'rgb(16 15 14 / 94%)', strokeStyle: '#8a744a', lineWidth: 2, textAlign: 'left' });
    pen.beginPath();
    pen.roundRect(x, y, w, h, 4);
    pen.fill();
    pen.stroke();
    pen.fillStyle = 'rgb(120 98 58 / 34%)';
    pen.fillRect(x + 1, y + 1, w - 2, 28);
    Object.assign(pen, { font: '600 14px "Segoe UI", sans-serif', fillStyle: '#e8d9b4' });
    pen.fillText(row.title || '', x + 12, y + 16);
    pen.fillText('✕', x + w - 24, y + 16);
    pen.font = '15px "Segoe UI", sans-serif';
    pen.beginPath();
    pen.rect(x, y + 30, w, h - 36);
    pen.clip();
    Messages.written(pen, Messages.wrapped(pen, pieces(row.text, '#ece6d8'), w - 28), x + 14, y + 50, 21);
  }

  chat(pen, row, high) {
    Object.assign(pen, { font: '14px "Segoe UI", sans-serif', textAlign: 'left' });
    const lines = Messages.wrapped(pen, pieces(row.text, '#d9c79a'), 330);
    const tall = lines.length * 19 + 14;
    pen.fillStyle = 'rgb(10 11 15 / 78%)';
    pen.beginPath();
    pen.roundRect(10, high - tall - 10, 356, tall, 6);
    pen.fill();
    Messages.written(pen, lines, 22, high - tall + 6, 19);
  }
}
