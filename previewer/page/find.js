// The search bar that answers while one types: in the preview page, in our own toolset and on the search page of the project. No library. It reads one file, find/find.json (aurora_mcp/findindex.py), so it
// works without the net; only the pages that it links to are on the net. It forgives slips and knows other words for the same. Buttons with data-find open it, an element with data-find-here holds it.

const letters = (text) => (text.toLowerCase().match(/[a-z0-9]+/g) ?? []);
const stem = (word) => word.length < 4 ? word : word.replace(/ies$/, 'y').replace(/(ing|ed)$/, '').replace(/(ss)es$/, '$1').replace(/([^s])s$/, '$1');

// Whether b is a with at most `most` slips: a letter too many, too few, another one, or two that changed places
export function near(a, b, most) {
  if (Math.abs(a.length - b.length) > most) return false;
  let before = [], last = Array.from({ length: b.length + 1 }, (_, n) => n);
  for (let i = 1; i <= a.length; i++) {
    const row = [i];
    for (let j = 1; j <= b.length; j++) {
      let cost = Math.min(last[j] + 1, row[j - 1] + 1, last[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) cost = Math.min(cost, before[j - 2] + 1);
      row.push(cost);
    }
    if (Math.min(...row) > most) return false;
    [before, last] = [last, row];
  }
  return last[b.length] <= most;
}

const ready = new WeakMap();
function prepare(index) {
  if (ready.has(index)) return ready.get(index);
  const rows = index.pages.map(([title, address, line, more, led]) => {
    const words = new Map(); // word -> how much it counts where it stands
    for (const [text, weight] of [[led, 1], [line, 2], [more, 2.5], [title, 3]]) for (const word of letters(text)) words.set(stem(word), weight);
    return { title, address, line, words, long: 1 + 0.15 * Math.log(Math.max(1, words.size / 40)) }; // a page with many words meets more by chance
  });
  const many = new Map();
  for (const row of rows) for (const word of row.words.keys()) many.set(word, (many.get(word) ?? 0) + 1);
  const same = new Map();
  for (const [said, meant] of index.same) for (const one of said) if (!one.includes(' ')) same.set(stem(one), meant.flatMap(letters).map(stem));
  const made = { rows, many, same, stop: new Set(index.stop) };
  ready.set(index, made);
  return made;
}

// -> [{title, address, line}], the best first, each page once
export function find(index, question, most = 8) {
  const { rows, many, same, stop } = prepare(index);
  const asked = letters(question);
  const typing = !/\s$/.test(question) && asked.length ? stem(asked[asked.length - 1]) : ''; // the word that is being typed may be half
  const words = [...new Set(asked.filter((word) => !stop.has(word)).map(stem))];
  if (!words.length) return [];
  const known = [...many.keys()];
  const terms = words.map((word) => {
    const fits = new Map([[word, 1]]);
    for (const other of same.get(word) ?? []) fits.set(other, 0.7);
    for (const other of known) {
      if (other === word) continue;
      if ((word === typing && word.length > 2 || word.length > 4) && other.startsWith(word)) fits.set(other, 0.7);
      else if (!many.has(word) && word.length > 3 && near(word, other, word.length > 7 ? 2 : 1)) fits.set(other, Math.max(fits.get(other) ?? 0, 0.6));
    }
    const found = Math.max(1, ...[...fits.keys()].map((one) => many.get(one) ?? 0));
    return { fits, rare: Math.log(1 + rows.length / found) };
  });
  const whole = terms.reduce((sum, term) => sum + term.rare, 0);
  const scored = [];
  for (const row of rows) {
    let score = 0, met = 0;
    for (const term of terms) {
      let best = 0, how = 0;
      for (const [word, fit] of term.fits) {
        const weight = row.words.get(word);
        if (weight && fit * weight > best) [best, how] = [fit * weight, fit];
      }
      score += best * term.rare;
      met += how * term.rare;
    }
    if (met >= whole * 0.25) scored.push([score * (met / whole) ** 2 * (row.address.includes('#') ? 0.8 : 1) * (row.address.startsWith('Guide-') ? 0.8 : 1) / row.long, row, met >= whole * 0.45]); // a guide is short and for agents: the long page comes first
  }
  if (scored.some(([, , enough]) => enough)) scored.splice(0, scored.length, ...scored.filter(([, , enough]) => enough)); // else the nearest there is
  const out = [], seen = new Set();
  for (const [, row] of scored.sort((a, b) => b[0] - a[0])) {
    const page = row.address.split('#')[0];
    if (seen.has(page) || seen.has(row.title)) continue; // a guide and its long page may share a name: the first one counts
    seen.add(page).add(row.title);
    out.push({ title: row.title, address: row.address, line: row.line });
    if (out.length === most) break;
  }
  return out;
}

// ---- in a page ----------------------------------------------------------------------------------------------------
let index = null;
const read = () => (index ??= fetch('find/find.json').then((res) => res.ok ? res.json() : Promise.reject(new Error(res.status))).catch((err) => { index = null; throw err; }));

export function bar(holder) {
  holder.classList.add('finder');
  const input = Object.assign(document.createElement('input'), { type: 'search', maxLength: 120, autocomplete: 'off', placeholder: 'What are you looking for? ships, shops, a door that stays shut ...' });
  input.setAttribute('aria-label', 'Search everything that is known here');
  const list = document.createElement('ul');
  const said = Object.assign(document.createElement('p'), { role: 'status' });
  holder.replaceChildren(input, said, list);
  const look = async (tries = 0) => {
    let data;
    const asked = input.value;
    try { data = await read(); } catch { // it is made when a page starts, and a slow computer may still be at it
      if (input.value !== asked) return;
      said.textContent = tries < 60 ? 'Reading the list of pages ...' : 'The list of pages is not here. Close this page and open it again.';
      if (tries < 60) setTimeout(() => { if (input.value === asked) look(tries + 1); }, 500);
      return;
    }
    const found = find(data, input.value);
    said.textContent = !input.value.trim() || found.length ? '' : 'Nothing fits. Try another word, or ask your agent.';
    list.replaceChildren(...found.map(({ title, address, line }) => {
      const link = Object.assign(document.createElement('a'), { href: data.wiki + address, target: '_blank', rel: 'noopener noreferrer', textContent: title });
      const item = document.createElement('li');
      item.append(link, Object.assign(document.createElement('span'), { textContent: line }));
      return item;
    }));
  };
  input.addEventListener('input', () => look());
  input.addEventListener('keydown', (event) => { if (event.key === 'Enter') list.querySelector('a')?.click(); });
  return input;
}

let book = null; // the pages themselves, where they lie here, too: in a window of ours, and not on the search page of the project
const pages = () => (book ??= Promise.all([fetch('find/pages.json').then((res) => res.ok ? res.json() : Promise.reject(new Error(res.status))), read(), import('./wikipage.js')])
  .then(([own, { wiki }, { Reader }]) => ({ own, wiki, Reader })).catch(() => { book = null; return null; }));

if (typeof document !== 'undefined') {
  const here = document.querySelector('[data-find-here]');
  if (here) bar(here).focus();
  let window_ = null, reader = null, there = null; // there: what pages() has read
  const search = () => { window_.classList.remove('reads'); window_.querySelector('input').select(); };
  const opens = () => {
    if (!window_) {
      window_ = document.createElement('dialog');
      const inside = document.createElement('div'), leaf = Object.assign(document.createElement('div'), { className: 'book' });
      const close = Object.assign(document.createElement('button'), { type: 'button', className: 'shut', textContent: 'Close' });
      close.addEventListener('click', () => window_.close());
      window_.className = 'findbox';
      window_.append(inside, leaf, close);
      window_.addEventListener('keydown', (event) => { if (event.altKey && event.key === 'ArrowLeft' && window_.classList.contains('reads')) { event.preventDefault(); reader.back(); } });
      document.body.append(window_);
      bar(inside);
    }
    if (!window_.open) window_.showModal();
  };
  /** Opens a page of the wiki here -> whether it can be read here */
  const shows = (address) => {
    if (!there || !Object.hasOwn(there.own, address.split('#')[0])) return false;
    opens();
    reader ??= new there.Reader(window_.querySelector('.book'), { pages: there.own, wiki: there.wiki, leave: search });
    window_.classList.add('reads');
    Object.assign(reader, { at: '', been: [] }); // from here the way back leads to the search, not to what was read before
    reader.go(address);
    return true;
  };
  const ask = async () => { there = await pages(); };
  for (const button of document.querySelectorAll('[data-find]')) button.addEventListener('click', () => { opens(); search(); ask(); });
  if (document.querySelector('[data-find]')) document.addEventListener('click', async (event) => { // each link to the wiki, also one in an answer or beside a mistake in a script
    const link = event.target.closest?.('a[href*="/wiki/"]');
    if (!link || link.closest('.way') || event.ctrlKey || event.metaKey || event.shiftKey) return;
    if (!there) {
      event.preventDefault();
      await ask();
    }
    const address = there && link.href.startsWith(there.wiki) ? link.href.slice(there.wiki.length) : '';
    if (address && shows(address)) event.preventDefault();
    else if (event.defaultPrevented) window.open(link.href, '_blank', 'noopener,noreferrer');
  });
}
