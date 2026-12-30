// What the program does by itself, and when it asks: the same settings that an agent keeps with prefer and that stand in settings.txt. A choice counts at once.
// Which there are says aurora_mcp/settings.py, and each library adds its own
import { $, call, during, element, notice, read } from './small.js';
import { show } from './handover.js';
import { sized } from './size.js';
import { isHere, leaving } from '../view/speak.js';

export async function options(back) {
  const { rows } = await during('Looking what you like', read('choices', 'options'));
  const list = element('div', undefined, { className: 'options' });
  for (const { name, about, now, choices, by } of rows) {
    const row = element('label'), means = element('small'), head = element('span');
    const box = choices.length ? element('select') : element('input', undefined, { type: name.endsWith('key') ? 'password' : 'text', value: now, maxLength: 300, autocomplete: 'off', spellcheck: false, placeholder: 'nothing' });
    box.name = name;
    box.disabled = Boolean(by);
    box.append(...choices.map(([value]) => element('option', value, { value, selected: value === now })));
    let was = now;
    const says = () => { means.textContent = by || (choices.find(([value]) => value === box.value)?.[1] ?? ''); };
    box.addEventListener('change', async () => {
      try {
        await during('Keeping it', call('prefer', { what: name, choice: box.value.trim() }));
        was = box.value;
        if (name === 'letters') sized(was);
        notice(`${name[0].toUpperCase()}${name.slice(1)}: ${choices.length ? was : 'kept'}`, { long: 4000 });
      } catch (err) { // what it was still counts
        box.value = was;
        notice(err.message, { bad: true, long: 12000 });
      }
      says();
    });
    says();
    head.append(element('b', `${name[0].toUpperCase()}${name.slice(1)}`), element('span', about));
    row.append(head, box, means);
    if (name === 'voice input' && isHere()) { // the setting takes only the microphones away
      const goes = element('button', 'Remove Hex', { type: 'button' });
      goes.addEventListener('click', (event) => { event.preventDefault(); leaving(goes); });
      row.append(goes);
    }
    list.append(row);
  }
  show('Options', [element('p', 'They count at once, in all your modules, for you and for your agent.', { className: 'word' }), list], [['Back', back], ['Close', null]]);
  $('ask').classList.add('broad');
  list.scrollTop = 0;
}
