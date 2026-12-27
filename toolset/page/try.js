// What a script does, at once and without the game: line by line, with the seconds after which it happens. What only the game or a person can know stands beside it as a question, answered with what is usual. Another
// answer plays it again. It is played by the engine (libraries/gamescripts/enacting.py), which tells an agent the same
import { element, notice, read } from './small.js';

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
  constructor(place, closed = () => {}) {
    Object.assign(this, { place, closed, file: '', by: '', answers: {} });
    this.place.className = 'trial';
    this.place.hidden = true;
  }

  /** file: a script, or the number of a spell. by: who runs it, or at whom it is cast, as the tree calls it without "thing:" */
  async show(file, by = '') {
    if (this.file !== file || this.by !== by) this.answers = {};
    Object.assign(this, { file, by });
    const spell = typeof file === 'number', all = spell ? { at: by, 'what if': this.answers } : { ...this.answers, ...(by ? { by } : {}) };
    const given = JSON.stringify(all).length > MOST ? JSON.stringify(spell ? { at: by } : by ? { by } : {}) : JSON.stringify(all);
    const done = await read('choices', spell ? `cast of ${file} ${given}` : `run of ${file}${given === '{}' ? '' : ` ${given}`}`);
    if (this.file === file && this.by === by) this.draw(done);
  }

  hide() {
    this.place.hidden = true;
    this.file = '';
    this.closed();
  }

  draw({ lines, asked, says, wrong, by, spell }) {
    const inside = this.place.contains(document.activeElement) ? document.activeElement.dataset.key : '';
    const head = element('header');
    head.append(element('b', spell || 'Played here'), element('span', spell ? 'The player casts it, without the game' : by === 'whoever has this script' ? 'without the game. A player sets it off' : `without the game, by ${by}. A player sets it off`));
    const shut = element('button', 'Close', { type: 'button' });
    shut.addEventListener('click', () => this.hide());
    head.append(shut);
    const list = happened(lines, wrong);
    if (says !== null) list.prepend(line('', says ? 'It answers TRUE: a line with this condition is shown' : 'It answers FALSE: a line with this condition is left out', says ? 'good' : 'off'));
    if (!list.childNodes.length) list.append(line('', 'Nothing happens.', 'note'));
    const parts = [head, list];
    if (asked.length) {
      const box = element('div', undefined, { className: 'asks' });
      box.append(element('b', 'What if?'), ...asked.map((one) => question(one, (value) => { this.answers[one.key] = value; this.show(this.file, this.by); })));
      parts.push(box);
    }
    this.place.replaceChildren(...parts);
    this.place.hidden = false;
    if (inside) this.place.querySelector(`[data-key="${inside}"]`)?.focus();
  }
}

/** What can be tried with something in an area: each script that hangs at it, and every spell. about: its settings, see fields.js */
export function tries(about) {
  const by = about.key.replace(/^thing:/, ''), box = element('div', undefined, { className: 'tries' });
  const trial = new Trial(element('section')), row = (words, code, run) => {
    const one = element('button', undefined, { type: 'button' });
    one.append(element('b', words), element('span', code));
    one.addEventListener('click', () => { for (const other of box.querySelectorAll('[aria-pressed]')) other.removeAttribute('aria-pressed'); one.setAttribute('aria-pressed', true); run().catch((err) => notice(err.message, { bad: true })); });
    return one;
  };
  const hung = about.tabs.flatMap(({ fields }) => fields).filter((field) => field.from === 'script' && field.now);
  if (hung.length) box.append(element('p', 'What happens at it. A player sets it off:', { className: 'note' }), ...hung.map((field) => row(field.title ?? field.label, field.now, () => trial.show(`${field.now}.nss`, by))));
  const find = element('input', undefined, { type: 'search', placeholder: 'Cast a spell at it: its name', spellcheck: false, autocomplete: 'off' }), list = element('div', undefined, { className: 'spells' });
  find.setAttribute('aria-label', 'Cast a spell at it');
  find.addEventListener('input', async () => {
    const { rows } = await (spells ??= read('choices', 'spells to cast').catch((err) => { spells = null; throw err; })), asked = find.value.trim().toLowerCase();
    if (asked !== find.value.trim().toLowerCase()) return;
    const those = asked ? rows.filter(([, name]) => name.toLowerCase().includes(asked)).sort((a, b) => b[1].toLowerCase().startsWith(asked) - a[1].toLowerCase().startsWith(asked)) : [];
    list.replaceChildren(...those.slice(0, 8).map(([number, name, more]) => row(name, more, () => trial.show(number, by))), ...(asked && !those.length ? [element('p', 'No spell is called so.', { className: 'note' })] : []));
  });
  box.append(find, list, trial.place);
  return box;
}
let spells = null; // the list is asked for once
