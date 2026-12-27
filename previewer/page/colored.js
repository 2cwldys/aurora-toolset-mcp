// Text in color. Python writes it for this page as <#ff8800>embers</>, whichever way the module has it, see shown() in aurora_mcp/colortext.py. All else is text and nothing but text.
const PIECE = /<#([0-9a-f]{6})>([\s\S]*?)<\/>/g;

/** Puts a text into something on the page, each piece in its color */
export function put(where, text) {
  const said = String(text ?? ''), pieces = [];
  let at = 0;
  for (const hit of said.matchAll(PIECE)) {
    pieces.push(said.slice(at, hit.index), Object.assign(document.createElement('span'), { textContent: hit[2], style: `color: #${hit[1]}`, className: 'colored' }));
    at = hit.index + hit[0].length;
  }
  if (at) where.replaceChildren(...pieces, said.slice(at));
  else where.textContent = said;
  return where;
}

/** The same without its colors, for what can show none */
export const bare = (text) => String(text ?? '').replace(PIECE, '$2');

/** The color of its first colored piece, for a name that is painted into a picture in one stroke. other: if it has none */
export const tint = (text, other) => String(text ?? '').match(/<#[0-9a-f]{6}>/)?.[0].slice(1, -1) ?? other;
