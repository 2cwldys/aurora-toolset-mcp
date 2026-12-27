// What is wrong with the module: a drawer below the picture, which stays open while one goes from fault to fault. This toolset looks for itself, and then Moonglow, a toolset of other people, if it is here
import { $, element, read, sign } from './small.js';

const READERS = ['own', 'moonglow'];
const kindOf = (key) => (key.startsWith('thing:') ? key.split('/')[1] : key.startsWith('blueprint:') ? 'palette' : key.split(':')[0]);
const number = (many, one, more) => `${many} ${many === 1 ? one : more}`;

export class Check {
  /** go(key): a line was clicked. way(key): the names on the way to it, [] if it isn't there any more */
  constructor(go, way) {
    Object.assign(this, { go, way, asked: 0 });
    $('again').addEventListener('click', () => this.look());
    $('shut').addEventListener('click', () => this.shut());
  }

  get open() { return !$('found').hidden; }

  shut() {
    this.asked += 1;
    $('found').hidden = true;
    $('check').focus();
  }

  async look() {
    this.asked += 1;
    const mine = this.asked; // whoever asks again, or shuts it, doesn't want to hear of this one any more
    $('found').hidden = false;
    $('stale').textContent = '';
    const parts = READERS.map((who) => ({ who, part: element('section') }));
    $('faults').replaceChildren(...parts.map(({ part }) => part));
    for (const { who, part } of parts) {
      part.replaceChildren(this.head(who === 'own' ? 'This toolset' : 'Moonglow', 'looks at it', 'busy'));
      const said = await read('check', who).catch((err) => ({ title: who === 'own' ? 'This toolset' : 'Moonglow', trouble: err.message }));
      if (this.asked !== mine) return;
      part.replaceChildren(...this.lines(said));
    }
    document.documentElement.dataset.checked = mine;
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
    const bad = said.found.filter((one) => !one.hint).length;
    const hints = said.found.length - bad;
    const words = `${bad ? `finds ${number(bad, 'fault', 'faults')}` : 'finds nothing wrong'}.${hints ? ` ${number(hints, 'thing', 'things')} to look at, ${hints === 1 ? 'it' : 'they'} may be on purpose:` : ''}`;
    const more = said.many - said.found.length;
    return [this.head(said.title, words, bad ? 'bad' : 'good'), ...said.found.map((one) => this.line(one)), ...(more > 0 ? [element('p', `And ${more} more. They are shown once these are mended.`)] : [])];
  }

  line({ words, key, hint }) {
    const way = key ? this.way(key) : [];
    const row = element(way.length ? 'button' : 'p', undefined, { className: hint ? 'hint' : 'fault' });
    if (way.length) {
      row.type = 'button';
      row.addEventListener('click', () => {
        for (const one of $('faults').querySelectorAll('[aria-current]')) one.removeAttribute('aria-current');
        row.setAttribute('aria-current', 'true');
        this.go(key);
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
