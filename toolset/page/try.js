// What a script does, at once and without the game: line by line, with the seconds after which it happens. What only the game or a person can know stands beside it as a question, answered with what is usual. Another
// answer plays it again. It is played by the engine (libraries/gamescripts/enacting.py), which tells an agent the same
import { element, read } from './small.js';

const MOST = 1500; // characters of all answers in an address

/** One question of "What if?". then(value): it was answered otherwise */
export function question({ key, words, kind, now }, then) {
  const row = element('label');
  const box = kind === 'yes' ? element('input', undefined, { type: 'checkbox', checked: Boolean(now) })
    : element('input', undefined, { type: kind === 'text' ? 'text' : 'number', value: now, ...(kind === 'part' ? { step: 'any' } : {}), maxLength: 200 });
  box.dataset.key = key;
  box.addEventListener('change', () => then(kind === 'yes' ? Number(box.checked) : box.value));
  row.append(...(kind === 'yes' ? [box, element('span', words)] : [element('span', words), box]));
  return row;
}

function line(at, words, kind) {
  const row = element('li', undefined, { className: kind });
  row.append(element('i', at), element('span', words));
  return row;
}

/** What happened, one below the other, with the seconds after which it did. wrong: why it stopped */
export function happened(lines, wrong) {
  const list = element('ol', undefined, { className: 'happened' });
  for (const [at, words, kind] of lines) list.append(line(at ? `${at} s` : '', words, kind));
  if (wrong) list.append(line('', wrong, 'wrong'));
  return list;
}

export class Trial {
  /** place: where it stands. closed(): it was closed */
  constructor(place, closed) {
    Object.assign(this, { place, closed, file: '', answers: {} });
    this.place.className = 'trial';
    this.place.hidden = true;
  }

  async show(file) {
    if (this.file !== file) this.answers = {};
    this.file = file;
    const given = JSON.stringify(this.answers);
    const done = await read('choices', `run of ${file}${given === '{}' || given.length > MOST ? '' : ` ${given}`}`);
    if (this.file === file) this.draw(done);
  }

  hide() {
    this.place.hidden = true;
    this.file = '';
    this.closed();
  }

  draw({ lines, asked, says, wrong, by }) {
    const inside = this.place.contains(document.activeElement) ? document.activeElement.dataset.key : '';
    const head = element('header');
    head.append(element('b', 'Played here'), element('span', by === 'whoever has this script' ? 'without the game. A player sets it off' : `without the game, by ${by}. A player sets it off`));
    const shut = element('button', 'Close', { type: 'button' });
    shut.addEventListener('click', () => this.hide());
    head.append(shut);
    const list = happened(lines, wrong);
    if (says !== null) list.prepend(line('', says ? 'It answers TRUE: a line with this condition is shown' : 'It answers FALSE: a line with this condition is left out', says ? 'good' : 'off'));
    if (!list.childNodes.length) list.append(line('', 'Nothing happens.', 'note'));
    const parts = [head, list];
    if (asked.length) {
      const box = element('div', undefined, { className: 'asks' });
      box.append(element('b', 'What if?'), ...asked.map((one) => question(one, (value) => { this.answers[one.key] = value; this.show(this.file); })));
      parts.push(box);
    }
    this.place.replaceChildren(...parts);
    this.place.hidden = false;
    if (inside) this.place.querySelector(`[data-key="${inside}"]`)?.focus();
  }
}
