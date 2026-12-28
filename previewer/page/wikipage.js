// A page of the wiki in a window of ours: read here, without the net, from the copy that lies on this computer (find/pages.json, see aurora_mcp/findindex.py). No library.
// Beside a call that a tool understands stands a button, if the page around it has said what such a button does here: see ways.

/** What this window does with an example. tries: {words, title, does(tool, given, code)}; says: {words, title, does(words)} for a wish in quotes. What isn't given has no button, and a wish can be copied then */
export const ways = {};

const TAGS = new Set(['A', 'B', 'BLOCKQUOTE', 'BR', 'CODE', 'DIV', 'DETAILS', 'EM', 'H1', 'H2', 'H3', 'H4', 'H5', 'H6', 'HR', 'I', 'IMG', 'KBD', 'LI', 'OL', 'P', 'PICTURE', 'PRE', 'SOURCE', 'SPAN', 'STRONG', 'SUB', 'SUMMARY', 'SUP',
  'TABLE', 'TBODY', 'TD', 'TH', 'THEAD', 'TR', 'UL']);
const KEEPS = { A: ['href', 'id'], IMG: ['src', 'alt', 'width', 'height'], SOURCE: ['srcset', 'media'], DETAILS: ['open'], TD: ['align', 'width', 'colspan'], TH: ['align'], DIV: ['align'], P: ['align'], OL: ['start'], H1: ['id'], H2: ['id'], H3: ['id'], H4: ['id'], H5: ['id'], H6: ['id'] };
const PICTURE = /^images\/[\w./-]+$/;
const TAG = new RegExp(`^</?(?:${[...TAGS].join('|')})(?:\\s[^<>]*)?/?>`, 'i');

const safe = (text) => text.replace(/&(?!#?\w+;)/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

/** As GitHub names a heading, so that links to a part of a page lead there */
export const anchor = (words) => words.replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').replace(/[`]|\*\*/g, '').toLowerCase().replace(/[^\p{L}\p{N}_\-\ufe0f ]/gu, '').replaceAll(' ', '-');

/** Words with marks in them -> HTML. Code and tags are taken out first, so that no star or bar in them counts */
function inline(text) {
  const kept = [];
  const keep = (html) => `\u0001${kept.push(html) - 1}\u0002`;
  let out = '';
  for (let at = 0; at < text.length;) {
    const rest = text.slice(at);
    const code = /^(`+)(.+?)\1(?!`)/s.exec(rest), tag = rest[0] === '<' && TAG.exec(rest), link = /^<(https?:\/\/[^\s<>]+)>/.exec(rest);
    if (rest[0] === '\\' && /[!-/:-@[-`{-~]/.test(rest[1] ?? '')) { out += keep(safe(rest[1])); at += 2; } // a mark that is meant as it stands
    else if (code) { out += keep(`<code>${safe(code[2].trim())}</code>`); at += code[0].length; }
    else if (link) { out += keep(`<a href="${safe(link[1])}">${safe(link[1])}</a>`); at += link[0].length; }
    else if (tag) { out += keep(tag[0]); at += tag[0].length; }
    else { out += rest[0]; at += 1; }
  }
  out = safe(out)
    .replace(/!\[([^\]]*)\]\(([^)\s]+)[^)]*\)/g, (_, alt, src) => keep(`<img src="${src}" alt="${alt}">`))
    .replace(/\[((?:[^[\]]|\[[^\]]*\])+)\]\(([^)\s]+)[^)]*\)/g, '<a href="$2">$1</a>')
    .replace(/\*\*(?=\S)(.+?)(?<=\S)\*\*/gs, '<strong>$1</strong>')
    .replace(/(^|[^\w*])\*(?=[^\s*])(.+?)(?<=[^\s*])\*(?!\w)/gs, '$1<em>$2</em>');
  while (/\u0001\d+\u0002/.test(out)) out = out.replace(/\u0001(\d+)\u0002/g, (_, n) => kept[n]);
  return out;
}

const cells = (line) => line.trim().replace(/^\||\|$/g, '').split(/(?<!\\)\|(?=(?:[^`]*`[^`]*`)*[^`]*$)/).map((one) => one.trim().replaceAll('\\|', '|'));
const ITEM = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/;

/** Lines -> HTML */
function blocks(lines, used) {
  let out = '';
  for (let n = 0; n < lines.length;) {
    const line = lines[n], fence = /^\s*(```+|~~~+)/.exec(line), head = /^(#{1,6})\s+(.+?)\s*#*\s*$/.exec(line), item = ITEM.exec(line);
    if (!line.trim()) n += 1;
    else if (fence) {
      const end = lines.findIndex((one, m) => m > n && one.trim().startsWith(fence[1])), last = end < 0 ? lines.length : end;
      const deep = /^\s*/.exec(line)[0].length;
      out += `<pre><code>${safe(lines.slice(n + 1, last).map((one) => one.slice(Math.min(deep, /^\s*/.exec(one)[0].length))).join('\n'))}</code></pre>`;
      n = last + 1;
    } else if (head) {
      const its = anchor(head[2]), often = used.get(its) ?? 0;
      used.set(its, often + 1);
      out += `<h${head[1].length} id="${safe(often ? `${its}-${often}` : its)}">${inline(head[2])}</h${head[1].length}>`;
      n += 1;
    } else if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(line)) { out += '<hr>'; n += 1; }
    else if (line.trim().startsWith('|') && /^\s*\|?[\s:|-]+\|?\s*$/.test(lines[n + 1] ?? '') && lines[n + 1].includes('-')) {
      out += `<table><thead><tr>${cells(line).map((one) => `<th>${inline(one)}</th>`).join('')}</tr></thead><tbody>`;
      for (n += 2; lines[n]?.trim().startsWith('|'); n += 1) out += `<tr>${cells(lines[n]).map((one) => `<td>${inline(one)}</td>`).join('')}</tr>`;
      out += '</tbody></table>';
    } else if (line.startsWith('>')) {
      const said = [];
      for (; lines[n]?.startsWith('>'); n += 1) said.push(lines[n].replace(/^> ?/, ''));
      out += `<blockquote>${blocks(said, used)}</blockquote>`;
    } else if (item) {
      const deep = item[1].length, counted = /\d/.test(item[2]), kind = counted ? 'ol' : 'ul';
      out += counted && parseInt(item[2], 10) !== 1 ? `<ol start="${parseInt(item[2], 10)}">` : `<${kind}>`;
      while (n < lines.length) {
        const one = ITEM.exec(lines[n]);
        if (!one || one[1].length !== deep || /\d/.test(one[2]) !== counted) break;
        const own = [one[3]], inner = one[1].length + one[2].length + 1;
        for (n += 1; n < lines.length; n += 1) {
          const its = lines[n], in_ = /^\s*/.exec(its)[0].length;
          if (!its.trim()) { if (/^\s*/.exec(lines[n + 1] ?? '')[0].length < inner) break; own.push(''); } else if (in_ > deep) own.push(its.slice(Math.min(in_, inner)));
          else if (ITEM.test(its) || /^(#|>|\||<|```)/.test(its)) break;
          else own.push(its); // a line that only goes on
        }
        const alone = own.every((one_) => one_.trim() && !ITEM.test(one_) && !/^\s*(```|\||>)/.test(one_));
        out += `<li>${alone ? inline(own.join(' ')) : blocks(own, used).replace(/^<p>(.*?)<\/p>/s, '$1')}</li>`;
        while (n < lines.length && !lines[n].trim() && ITEM.exec(lines[n + 1] ?? '')?.[1].length === deep) n += 1; // an empty line between two of them
      }
      out += `</${kind}>`;
    } else if (/^\s*<\/?(div|details|summary|table|tr|td|th|thead|tbody|p|h\d|hr)\b|^\s*<\/?[a-z][^<>]*>\s*$/i.test(line)) { // HTML goes on to the next empty line, as on GitHub. A <sub> or <a> with words behind it is a line of words
      const some = [];
      for (; lines[n]?.trim(); n += 1) some.push(lines[n]);
      out += `${some.join('\n')}\n`;
    } else {
      const said = [];
      for (; lines[n]?.trim() && !/^\s*(```|~~~)|^(#{1,6}\s|>|\|)/.test(lines[n]) && !(said.length && ITEM.test(lines[n])); n += 1) said.push(lines[n].trim());
      out += said.length ? `<p>${inline(said.join('\n'))}</p>` : inline(lines[n++]);
    }
  }
  return out;
}

/** What may stand in a page: words, tables, links and pictures of ours, and nothing that does something by itself */
function cleaned(node) {
  for (const one of [...node.childNodes]) {
    if (one.nodeType === Node.TEXT_NODE) continue;
    if (one.nodeType !== Node.ELEMENT_NODE || ['SCRIPT', 'STYLE', 'IFRAME', 'OBJECT', 'TEMPLATE', 'SVG', 'svg'].includes(one.tagName)) { one.remove(); continue; }
    cleaned(one);
    if (!TAGS.has(one.tagName)) { one.replaceWith(...one.childNodes); continue; }
    for (const { name } of [...one.attributes]) if (!(KEEPS[one.tagName] ?? []).includes(name)) one.removeAttribute(name);
    if (one.tagName === 'IMG' && !PICTURE.test(one.getAttribute('src') ?? '')) { one.replaceWith(one.alt); continue; }
    if (one.tagName === 'SOURCE' && !PICTURE.test(one.getAttribute('srcset') ?? '')) one.remove();
  }
}

/** The text of a page -> an <article>. wiki: where the whole wiki is. has(address): whether that page can be read here, too. go(address): opens it */
export function drawn(text, { wiki, has, go }) {
  const lines = text.replace(/<!--.*?-->/gs, '').replace(/\r\n/g, '\n').split('\n');
  const read = new DOMParser().parseFromString(`<body>${blocks(lines, new Map())}</body>`, 'text/html');
  cleaned(read.body);
  const page = document.createElement('article');
  page.append(...read.body.childNodes);
  for (const one of page.querySelectorAll('[id]')) { one.dataset.part = one.id; one.removeAttribute('id'); } // the window around it has parts of its own with such names, and its styles would take them for those
  for (const link of page.querySelectorAll('a[href]')) {
    const to = link.getAttribute('href'), [address, part] = to.split('#');
    if (/^https?:\/\//.test(to) && !to.startsWith(wiki)) Object.assign(link, { target: '_blank', rel: 'noopener noreferrer' });
    else if (/^[a-z]+:/i.test(to) && !to.startsWith(wiki)) link.removeAttribute('href');
    else {
      const its = address.replace(wiki, '');
      if (its && !has(its)) Object.assign(link, { href: wiki + its + (part ? `#${part}` : ''), target: '_blank', rel: 'noopener noreferrer' });
      else {
        const at = its + (part ? `#${part}` : ''); // also from a link with the whole address
        link.href = `#${at}`;
        link.addEventListener('click', (event) => {
          event.preventDefault();
          if (its) go(at);
          else partOf(page, part)?.scrollIntoView();
        });
      }
    }
  }
  for (const picture of page.querySelectorAll('img')) { picture.loading = 'lazy'; picture.addEventListener('error', () => { picture.hidden = true; }); }
  return page;
}

const partOf = (page, part) => (part ? [...page.querySelectorAll('[data-part]')].find((one) => one.dataset.part === decodeURIComponent(part)) : null);

function button(words, title, does) {
  const made = Object.assign(document.createElement('button'), { type: 'button', className: 'does', textContent: words, title });
  made.addEventListener('click', does);
  return made;
}

/** Beside each call that can be tried stands a button, and beside each wish under "Say it like this", too. calls: {code: [tool, given]} */
export function withButtons(page, calls) {
  const { tries, says } = ways;
  if (tries) for (const code of page.querySelectorAll('code')) {
    const call = Object.hasOwn(calls, code.textContent.trim()) && calls[code.textContent.trim()];
    if (call) (code.closest('pre') ?? code).after(button(tries.words, tries.title, () => tries.does(...call, code.textContent.trim())));
  }
  const copied = { words: 'Copy', title: 'Copy these words, and say them to your agent', does: (words) => navigator.clipboard.writeText(words) };
  const way = says ?? copied;
  for (const head of page.querySelectorAll('h2')) {
    if (!/^Say it like this/.test(head.textContent)) continue;
    for (let next = head.nextElementSibling; next && next.tagName !== 'H2'; next = next.nextElementSibling) {
      for (const said of next.querySelectorAll('em')) {
        const wish = /^["“](.+)["”]$/s.exec(said.textContent.trim())?.[1];
        if (wish) said.after(button(way.words, way.title, async (event) => { const its = event.currentTarget; await way.does(wish); if (!says) { its.textContent = 'Copied'; setTimeout(() => { its.textContent = way.words; }, 1500); } }));
      }
    }
  }
}

/** Shows pages in this place, one after the other, with a way back. leave(): back to the search */
export class Reader {
  constructor(place, { pages, wiki, leave }) {
    Object.assign(this, { place, pages, wiki, leave, been: [] });
  }

  has(address) { return Object.hasOwn(this.pages, address.split('#')[0]); }

  /** The page of this address, "Shops" or "Shops#what-they-say", in front of what is there */
  go(address, before = true) {
    if (before && this.at) this.been.push([this.at, this.body.scrollTop]);
    const [name, part] = address.split('#'), { title, text, calls } = this.pages[name];
    this.at = address;
    const bar = Object.assign(document.createElement('nav'), { className: 'way' });
    const out = Object.assign(document.createElement('a'), { href: this.wiki + address, target: '_blank', rel: 'noopener noreferrer', textContent: 'On GitHub', title: 'The same page on the net' });
    bar.append(button('Back', 'Where you were before (Alt+Left)', () => this.back()), Object.assign(document.createElement('b'), { textContent: title }), out);
    this.body = Object.assign(document.createElement('div'), { className: 'leaf', tabIndex: 0 });
    const page = drawn(text, { wiki: this.wiki, has: (one) => this.has(one), go: (one) => this.go(one) });
    withButtons(page, calls);
    this.body.append(page);
    this.place.replaceChildren(bar, this.body);
    this.body.focus();
    partOf(page, part)?.scrollIntoView();
  }

  back() {
    const [last, down] = this.been.pop() ?? [];
    if (!last) { this.at = ''; this.leave(); return; }
    this.go(last, false);
    this.body.scrollTop = down;
  }
}
