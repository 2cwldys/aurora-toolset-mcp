// What is wrong with the module: a drawer below the picture, which stays open while one goes from fault to fault. This toolset looks for itself, and then Moonglow, a toolset of other people, if it is here
import { $, element, read, sign } from './small.js';

const READERS = ['own', 'spelling', 'moonglow'];
const kindOf = (key) => (key.startsWith('thing:') ? key.split('/')[1] : key.startsWith('blueprint:') ? 'palette' : key.split(':')[0]);
const number = (many, one, more) => `${many} ${many === 1 ? one : more}`;

export class Check {
  /** go(key, tiles): a line was clicked. tiles: where it is, if it is no thing. way(key): the names on the way to it, [] if it isn't there any more. mend(which, words, loses): mends the faults with these numbers. loses: what one has to agree to first.
      here(): the area that is shown */
  constructor(go, way, mend) {
    Object.assign(this, { go, way, mend, asked: 0, area: '', here: () => '' });
    $('again').addEventListener('click', () => this.look());
    $('closer').addEventListener('click', () => this.look(this.area ? '' : this.here()));
    $('shut').addEventListener('click', () => this.shut());
    $('only').addEventListener('input', () => this.sift());
    $('written').addEventListener('click', () => {
      const name = $('module').querySelector('b')?.textContent.replace(/[^\w -]+/g, '').trim() || 'module';
      element('a', undefined, { href: `data:text/plain;charset=utf-8,${encodeURIComponent(this.text(name))}`, download: `${name}, check.txt` }).click();
    });
  }

  get open() { return !$('found').hidden; }

  shut() {
    this.asked += 1;
    $('found').hidden = true;
    $('check').focus();
  }

  /** area: only what is in this one, and a close look at it. None: the whole module */
  async look(area = this.area) {
    this.area = area;
    $('closer').setAttribute('aria-pressed', Boolean(area));
    this.asked += 1;
    const mine = this.asked; // whoever asks again, or shuts it, doesn't want to hear of this one any more
    $('found').hidden = false;
    $('stale').textContent = '';
    const parts = (area ? [`area ${area}`, 'own'] : READERS).map((who) => ({ who, part: element('section') }));
    $('faults').replaceChildren(...parts.map(({ part }) => part));
    for (const { who, part } of parts) {
      const title = { own: 'This toolset', spelling: 'Spelling', moonglow: 'Moonglow' }[who] ?? 'A close look';
      part.replaceChildren(this.head(title, 'looks at it', 'busy'));
      const said = await read('check', who).catch((err) => ({ title, trouble: err.message }));
      if (area && said.found && who === 'own') this.within(said, area);
      if (this.asked !== mine) return;
      part.replaceChildren(...this.lines(said));
      this.sift();
    }
    document.documentElement.dataset.checked = mine;
  }

  /** Of what holds for the whole module only what is in this area. The numbers stay, for with them it is mended */
  within(said, area) {
    said.found = said.found.filter(({ key }) => key === `area:${area}` || key.startsWith(`thing:${area}/`));
    Object.assign(said, { many: said.found.length, all: 0 });
  }

  /** Only what has these words in it. What mends a line, and the heading above it, go with it */
  sift() {
    const parts = $('only').value.toLowerCase().split(/\s+/).filter(Boolean);
    for (const section of $('faults').children) {
      let [head, on] = [null, true];
      for (const row of section.children) {
        if (row.matches('h3')) continue;
        if (row.matches('h4')) { head = row; row.hidden = parts.length > 0; continue; }
        if (row.matches('.fault, .hint')) { const words = row.textContent.toLowerCase(); on = parts.every((part) => words.includes(part)); }
        row.hidden = !on;
        if (on && head) head.hidden = false;
      }
    }
  }

  /** What is shown now, as a text to keep or to send to somebody */
  text(name) {
    const out = [`${name}, ${new Date().toLocaleString()}`];
    for (const section of $('faults').children) for (const row of section.children) {
      if (row.hidden) continue;
      const words = [...row.childNodes].filter((one) => !one.matches?.('button, svg')).map((one) => one.textContent.trim()).filter(Boolean);
      if (row.matches('h3')) out.push('', words.join(' ')); else if (row.matches('h4')) out.push('', `${words.join(' ')}:`); else if (row.matches('.mend')) out.push(`    ${words.join(' ')}`); else out.push(`- ${words[0]}${words[1] ? ` (${words[1]})` : ''}`);
    }
    return `${out.join('\r\n')}\r\n`;
  }

  /** The module was changed: what stands here may be mended */
  changed() {
    if (this.open) $('stale').textContent = 'Changed since then.';
  }

  head(title, words, look = '') {
    const head = element('h3', title);
    head.append(' ', element('span', words, { className: look }));
    return head;
  }

  lines(said) {
    if (said.trouble) return [this.head(said.title, `couldn't look at it: ${said.trouble}`, 'bad')];
    if (!said.there) return [this.head(said.title, `isn't here. It is another toolset for the same modules, and would look at this one, too. ${said.costs ? `tools/install_moonglow fetches it: ${said.costs}.` : ''}`)];
    if (said.who === 'spelling') return this.words(said);
    const bad = said.found.filter((one) => !one.hint).length;
    const hints = said.found.length - bad;
    if (said.found.some((one) => one.head)) return this.groups(said, bad);
    const words = `${bad ? `finds ${number(bad, 'fault', 'faults')}` : 'finds nothing wrong'}.${hints ? ` ${number(hints, 'thing', 'things')} to look at, ${hints === 1 ? 'it' : 'they'} may be on purpose:` : ''}`;
    const more = said.many - said.found.length;
    return [this.head(said.title, words, bad ? 'bad' : 'good'), ...(said.numbers ?? []).map((one) => element('p', one, { className: 'numbered' })), ...said.found.map((one) => this.line(one)), ...(more > 0 ? [element('p', `And ${more} more. They are shown once these are mended.`)] : [])];
  }

  /** What our own look at it found, the worst first, and what mends it: the words that an agent reads, too (triage.py). What holds for several stands below the last of them */
  groups(said, bad) {
    const head = this.head(said.title, bad ? `finds ${number(said.many, 'thing', 'things')}.` : 'finds nothing that breaks it.', bad ? 'bad' : 'good');
    if (said.all > 1) head.append(this.mends(`Mend all ${said.all} that lose nothing`, 'all', `Mend ${said.all} faults`));
    const out = [head];
    let last = '';
    for (const [n, one] of said.found.entries()) {
      if (one.head !== last) out.push(element('h4', one.head));
      last = one.head;
      out.push(this.line(one));
      if (one.mend) {
        const row = element('p', `Mend: ${one.mend}.`.replace(/\.\.$/, '.'), { className: 'mend' });
        row.append(this.mends('Mend it', one.n, `Mend: ${one.words}`, one.safe ? '' : `${one.words}. ${one.mend[0].toUpperCase()}${one.mend.slice(1)}.`));
        out.push(row);
      } else if (one.tip && one.tip !== said.found[n + 1]?.tip) out.push(element('p', one.tip[0].toUpperCase() + one.tip.slice(1), { className: 'mend' }));
    }
    const more = said.many - said.found.length;
    return more > 0 ? [...out, element('p', `And ${more} more. They are shown once these are mended.`)] : out;
  }

  /** Words that look misspelled. respell(values, words): puts one right wherever players read it, or keeps it as it is from now on */
  words(said) {
    const out = [this.head(said.title, said.many ? `doubts ${number(said.many, 'word', 'words')}. Names are made up, so look first:` : 'doubts no word that players read.', 'good'), ...said.said.map((one) => element('p', `${one}.`))];
    for (const one of said.found) {
      const row = element('p', `Meant: ${one.right}?`, { className: 'mend' });
      for (const [words, now, hand] of [['Put it right', one.right, `${one.wrong} is ${one.right}`], ['It is right', true, `${one.wrong} is right`]]) {
        const button = element('button', words, { type: 'button', className: 'mends' });
        button.addEventListener('click', () => this.respell({ [one.wrong]: now }, hand));
        row.append(button);
      }
      out.push(this.line({ ...one, hint: true }), row);
    }
    return out;
  }

  mends(words, which, hand, loses = '') {
    const button = element('button', words, { type: 'button', className: 'mends' });
    button.addEventListener('click', () => this.mend(String(which), hand, loses));
    return button;
  }

  line({ words, key, hint, tiles = [] }) {
    const way = key ? this.way(key) : [];
    const row = element(way.length ? 'button' : 'p', undefined, { className: hint ? 'hint' : 'fault' });
    if (way.length) {
      row.type = 'button';
      row.addEventListener('click', () => {
        for (const one of $('faults').querySelectorAll('[aria-current]')) one.removeAttribute('aria-current');
        row.setAttribute('aria-current', 'true');
        this.go(key, tiles);
      });
      row.append(sign(kindOf(key)));
    }
    row.append(element('span', words));
    const last = way.at(-1);
    const named = last && words.toLowerCase().startsWith(last.title.toLowerCase()); // then the tag tells it from others of that name
    if (last) row.append(element('i', [named ? last.tag : last.title, last.where].filter(Boolean).join(' \u00b7 ')));
    return row;
  }
}
