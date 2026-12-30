// Where in the window each thing is that the Aurora toolset or Moonglow can do. It stands in docs/TOOLSET_PARITY.md, a line for each, and nowhere else: the page asks for it, see commands.js
import { readFileSync } from 'node:fs';

/** [[what, where in our window, what it is in the Aurora toolset or "", its heading], ...] of the page's text. What can't be done by hand yet isn't there */
export function whereis(text) {
  const out = [];
  let part = '';
  for (const line of text.split(/\r?\n/)) {
    if (line.startsWith('## ')) part = line.slice(3).trim();
    if (!part || !line.startsWith('|') || /^\|(?: What \||[\s|:-]+$)/.test(line)) continue;
    const [what, where, aurora, , hand] = line.trim().replace(/^\||\|$/g, '').split('|').map((cell) => cell.trim());
    if (hand === 'yes' || hand === 'partly') out.push([what, where.replace(/\*([^*]+)\*/g, '"$1"'), aurora === '-' ? '' : aurora.replace(/[*`]/g, ''), part]);
  }
  return out;
}

let kept;
export const all = () => (kept ??= whereis(readFileSync(new URL('../docs/TOOLSET_PARITY.md', import.meta.url), 'utf8')));
