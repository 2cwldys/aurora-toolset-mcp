// What lies in a chest by chance, or what somebody leaves behind who dies: each thing with how often it comes beside the others, and below how many are drawn, how surely, how much gold and when a chest is
// filled again. All of it goes out as one sentence, the same that an agent writes. aurora_mcp/bychance.py takes it apart
import { element } from './small.js';

const NUMBERS = [['many', 'How many at once', 1], ['in', 'Each is there in % of cases', 1], ['gold', 'Gold besides, at most', 0], ['again', 'Filled again after minutes', 0]];

function sentence({ items, many, in: sure, gold, again }) {
  const things = items.map(([code, , often]) => `${code}${often > 1 ? ` x${often}` : ''}`).join(', ');
  return [things && `${many} of: ${things}`, things && sure < 100 && `in ${sure} %`, gold && `up to ${gold} gold`, again && `again after ${again} minutes`].filter(Boolean).join('; ') || 'none';
}

/** Somebody with the Tab key is quicker than a change is written: each one goes on from what was said last, and not from what was there when this was drawn.
 * pick(chosen): the window with all items. write(sentence). away(words, gone), more(words, does): the buttons of fields.js */
export function chances(field, { pick, write, away, more }) {
  const now = { ...(field.now ?? { items: [], many: 1, in: 100, gold: 0, again: 0 }) }, box = element('div', undefined, { className: 'rows chances' });
  const goes = (other) => write(sentence(Object.assign(now, other))), all = now.items.reduce((sum, [, , often]) => sum + often, 0);
  const number = (words, value, low, high, does) => {
    const input = element('input', undefined, { type: 'number', value, min: low, max: high, step: 1 });
    input.setAttribute('aria-label', words);
    input.addEventListener('change', () => { const said = Math.min(high, Math.max(low, Math.round(Number(input.value) || low))); input.value = said; if (said !== value) { value = said; does(said); } });
    return input;
  };
  for (const one of now.items) {
    const [code, name, often] = one, line = element('div', undefined, { className: 'row' });
    line.append(element('span', name, { title: code }), element('i', `${Math.round((often / all) * 100)} %`, { title: 'So often it is the one that is drawn' }),
      number(`How often ${name}`, often, 1, field.most.often, (said) => goes({ items: now.items.map((other) => (other[0] === code ? [code, name, said] : other)) })),
      away(name, () => goes({ items: now.items.filter(([its]) => its !== code) })));
    box.append(line);
  }
  box.append(more('Add', () => pick((code) => goes({ items: now.items.some(([its]) => its === code) ? now.items.map((one) => (one[0] === code ? [code, one[1], Math.min(field.most.often, one[2] + 1)] : one)) : [...now.items, [code, code, 1]] }))));
  const those = NUMBERS.filter(([name]) => (name === 'again' ? field.fills && field.now : name === 'gold' || now.items.length));
  for (const [name, words, low] of those) {
    const line = element('label', words, { className: 'row' });
    line.append(number(words, now[name], low, field.most[name], (said) => goes({ [name]: said })));
    box.append(line);
  }
  return box;
}
