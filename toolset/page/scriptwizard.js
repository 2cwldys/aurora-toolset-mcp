// The script wizard: when something may happen, and what happens then, chosen from a list of ready pieces instead of written. The script beside it grows with each answer, so one learns from it and can write it on.
// Which pieces there are, what they ask for and what they become says aurora_mcp/scriptwizard.py
import { $, during, element, read } from './small.js';
import { functions, painted } from './script.js';

const SOON = 160; // ms after the last letter
const LISTED = { 'item blueprints': 'item', 'creature blueprints': 'creature' }; // long ones, which are only asked for when they are needed
const KINDS = { asks: ['When may it be said?', 'The line is said only then. Choose one or more.'], does: ['What shall happen?', 'Choose what happens, and if you want, only when. It happens from top to bottom.'] };
let lists = 0;

const chooser = (words, rows, now = '') => {
  const made = element('select');
  made.setAttribute('aria-label', words);
  made.append(...rows.map(([value, title]) => element('option', title || value, { value, selected: value === String(now) })));
  return made;
};

/** name: of the script. asks: it says whether a line may be said, instead of doing something -> {name, code} or null */
export async function scriptWizard(name, asks) {
  const [its, known] = await during('Fetching what there is to choose', Promise.all([read('choices', 'wizard'), functions()]));
  const long = {}, given = { kind: asks ? 'asks' : 'does', when: 'talk', all: true, only: [], does: [], once: '' };
  const code = element('pre', undefined, { className: 'grows' }), lacks = element('p', undefined, { className: 'note', role: 'status' });
  let soon, round = 0, made = '';

  /** Writes the script anew. As long as an answer is missing, it says which */
  async function grow() {
    const mine = round += 1;
    made = '';
    const all = asks ? given.only : [...given.does, ...given.only];
    let said = '';
    if (all.length) said = await read('choices', `wizard code ${name} ${JSON.stringify(given)}`).then((got) => { made = got.code; return ''; }, (err) => err.message);
    if (mine !== round) return;
    lacks.textContent = said || (made ? '' : 'The script grows here, as you choose.');
    if (made) code.replaceChildren(...painted(made, known)); else if (!all.length) code.replaceChildren();
    code.classList.toggle('waits', !made);
    first.disabled = !made;
  }
  const changed = () => { clearTimeout(soon); soon = setTimeout(grow, SOON); };

  /** One question of a piece */
  function asked({ name: key, words, kind, rows, now, low, high }, one) {
    const label = element('label');
    let box;
    if (kind === 'one') {
      box = chooser(words, typeof rows === 'string' ? its.lists[rows] ?? [] : rows);
      one[key] = box.value;
    } else {
      box = element('input', undefined, { type: kind === 'number' ? 'number' : 'text', value: now, autocomplete: 'off', spellcheck: kind === 'text', maxLength: 400, ...(kind === 'number' && { min: low, max: high }) });
      one[key] = String(now);
      if (typeof rows === 'string') { // what is there already can be chosen, and what comes later can be typed
        const list = element('datalist', undefined, { id: `offers_${lists += 1}` });
        const offer = (those) => list.append(...those.map(([value, title]) => element('option', title, { value })));
        if (LISTED[rows]) (long[rows] ??= read('choices', LISTED[rows])).then((got) => offer(got.rows)).catch(() => {}); // then it is typed
        else offer(its.lists[rows] ?? []);
        box.setAttribute('list', list.id);
        label.append(list);
      }
    }
    box.addEventListener('input', () => { one[key] = box.value; changed(); });
    label.prepend(element('span', words), box);
    return label;
  }

  /** The pieces of a kind, with what adds another one */
  function part(kind, title, more) {
    const place = element('div', undefined, { className: 'pieces' }), rows = element('div');
    const add = chooser(more, [['', more], ...its[kind].map(([key, words]) => [key, words])]);
    const joined = kind === 'only' ? chooser('All of them, or one', [['all', 'All of these are true'], ['', 'One of these is enough']], 'all') : null;
    const look = () => { if (joined) joined.hidden = given.only.length < 2; };
    add.addEventListener('change', () => {
      const [key, words, questions] = its[kind].find(([one]) => one === add.value) ?? [];
      add.value = '';
      if (!key) return;
      const one = { is: key }, row = element('div', undefined, { className: 'one' }), gone = element('button', '\u00d7', { type: 'button', title: 'Take it out' });
      gone.setAttribute('aria-label', `Take out: ${words}`);
      given[kind].push(one);
      gone.addEventListener('click', () => { given[kind].splice(given[kind].indexOf(one), 1); row.remove(); look(); changed(); });
      const head = element('p');
      head.append(element('b', words), gone);
      row.append(head, ...questions.map((question) => asked(question, one)));
      if (kind === 'only') {
        const tick = element('label', undefined, { className: 'tick' }), box = element('input', undefined, { type: 'checkbox' });
        box.addEventListener('change', () => { one.not = box.checked; changed(); });
        tick.append(box, element('span', 'Only if this is not so'));
        row.append(tick);
      }
      rows.append(row);
      row.querySelector('input, select')?.focus();
      look();
      changed();
    });
    joined?.addEventListener('change', () => { given.all = Boolean(joined.value); changed(); });
    look();
    place.append(element('h3', title), ...(joined ? [joined] : []), rows, add);
    return place;
  }

  const [title, about] = KINDS[given.kind], box = $('ask'), left = element('div', undefined, { className: 'chosen' }), right = element('div'), both = element('div', undefined, { className: 'allfiles' });
  if (asks) left.append(part('only', 'It is said if', 'Add a condition ...'));
  else {
    const when = chooser('When it runs', its.when), once = chooser('How often', its.once), bar = element('div', undefined, { className: 'acts' });
    when.addEventListener('change', () => { given.when = when.value; changed(); });
    once.addEventListener('change', () => { given.once = once.value; changed(); });
    bar.append(when, once);
    left.append(bar, part('does', 'This happens', 'Add what happens ...'), part('only', 'But only if', 'Add a condition ...'));
  }
  right.append(code, lacks);
  both.append(left, right);
  const row = element('div', undefined, { className: 'answers' }), not = element('button', 'Not now', { type: 'button' }), first = element('button', 'Make it', { type: 'button', className: 'first' });
  row.append(not, first);
  box.className = 'hand broad';
  box.replaceChildren(element('h2', title), element('p', about, { className: 'word' }), both, row);
  box.showModal();
  grow();
  return new Promise((done) => {
    const end = (what) => { clearTimeout(soon); round += 1; box.oncancel = null; if (box.open) box.close(); done(what); };
    box.oncancel = () => end(null);
    not.addEventListener('click', () => end(null));
    first.addEventListener('click', () => end({ name, code: made }));
  });
}
