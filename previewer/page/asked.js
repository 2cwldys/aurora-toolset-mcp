// What the user asked for, with what of it is there. Python counts (demands.py) and says what is wrong; both pages only draw it. All words come from users and files, so they are only ever text.
const LOOKS = { there: ['\u2713', 'There'], wrong: ['!', 'Not as you said'], missing: ['\u2717', 'Missing'], open: ['?', 'Nobody can check this: look yourself'], 'crossed out': ['\u2013', 'Left out'], 'for your eyes': ['\u25cb', 'For your own eyes'] };
const MANY = 10; // rows that need no tap: of a longer list those that are there wait behind one
const APART = ['crossed out', 'for your eyes']; // they don't count

const make = (kind, text, more = {}) => Object.assign(document.createElement(kind), text === undefined ? {} : { textContent: text }, more);

/** "31 of 33, 93 %", never rounded up. What nobody can check counts as not met */
export function counted(rows) {
  const of = rows.filter(({ state }) => !APART.includes(state));
  const met = of.filter(({ state }) => state === 'there').length;
  return of.length ? `${met} of ${of.length}, ${Math.floor(met * 100 / of.length)} %` : '';
}

/** box: what holds the list, hidden if nobody knows what was asked for. out(words) -> [the words of a button, what it does], or null for none; what holds a sign that would break the message has none */
export function ticks(box, rows, out) {
  const wide = box.querySelector('details')?.open ?? false;
  box.hidden = !rows?.length;
  if (box.hidden) { box.replaceChildren(); return; }
  const line = ({ words, state, why, about }) => {
    const [sign, says] = LOOKS[state] ?? LOOKS.open;
    const [row, text] = [make('li'), make('div')];
    row.dataset.state = state;
    text.append(make('span', words), ...(about ? [make('small', ` (${about})`)] : []));
    if (state !== 'there') text.append(make('p', state === 'open' ? says : why || says));
    row.append(make('i', sign, { title: says }), text);
    row.firstChild.setAttribute('role', 'img');
    row.firstChild.setAttribute('aria-label', says);
    const act = /["{}\\]/.test(words) ? null : out(words, state);
    if (act) {
      const button = make('button', act[0], { type: 'button' });
      button.setAttribute('aria-label', `${act[0]}: ${words}`);
      button.addEventListener('click', act[1]);
      row.append(button);
    }
    return row;
  };
  const list = (some) => { const all = make('ul'); all.append(...some.map(line)); return all; };
  const head = make('h2', 'What you asked for');
  head.append(make('b', counted(rows)));
  const met = rows.length > MANY ? rows.filter(({ state }) => state === 'there') : [];
  const rest = rows.filter((row) => !met.includes(row));
  box.replaceChildren(head, ...(rest.length ? [list(rest)] : []));
  if (!met.length) return;
  const more = make('details', undefined, { open: wide });
  more.append(make('summary', `${met.length} are there`), list(met));
  box.append(more);
}
