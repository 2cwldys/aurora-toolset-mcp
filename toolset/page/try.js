// What a script does, at once and without the game: line by line, with the seconds after which it happens. What only the game or a person can know stands beside it as a question, answered with what is usual. Another
// answer plays it again. It is played by the engine (libraries/gamescripts/enacting.py), which tells an agent the same
import { element, read } from './small.js';

const MOST = 1500; // characters of all answers in an address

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
    const list = element('ol');
    if (says !== null) list.append(this.line('', says ? 'It answers TRUE: a line with this condition is shown' : 'It answers FALSE: a line with this condition is left out', says ? 'good' : 'off'));
    for (const [at, words, kind] of lines) list.append(this.line(at ? `${at} s` : '', words, kind));
    if (wrong) list.append(this.line('', wrong, 'wrong'));
    if (!list.childNodes.length) list.append(this.line('', 'Nothing happens.', 'note'));
    const parts = [head, list];
    if (asked.length) {
      const box = element('div', undefined, { className: 'asks' });
      box.append(element('b', 'What if?'), ...asked.map((one) => this.question(one)));
      parts.push(box);
    }
    this.place.replaceChildren(...parts);
    this.place.hidden = false;
    if (inside) this.place.querySelector(`[data-key="${inside}"]`)?.focus();
  }

  line(at, words, kind) {
    const row = element('li', undefined, { className: kind });
    row.append(element('i', at), element('span', words));
    return row;
  }

  question({ key, words, kind, now }) {
    const row = element('label');
    const box = kind === 'yes' ? element('input', undefined, { type: 'checkbox', checked: Boolean(now) })
      : element('input', undefined, { type: kind === 'text' ? 'text' : 'number', value: now, ...(kind === 'part' ? { step: 'any' } : {}), maxLength: 200 });
    box.dataset.key = key;
    box.addEventListener('change', () => { this.answers[key] = kind === 'yes' ? Number(box.checked) : box.value; this.show(this.file); });
    row.append(...(kind === 'yes' ? [box, element('span', words)] : [element('span', words), box]));
    return row;
  }
}
