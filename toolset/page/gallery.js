// All that can be made with this, in pictures. Each one opens what it is about and the sentences that one says for it, to be taken along for an agent, or into the box below the palette if this window can do it
// by itself. It is read out of the pages of the wiki, see aurora_mcp/gallery.py
import { $, during, element, notice, read } from './small.js';
import { show } from './handover.js';
import { copied } from '../view/copied.js';

const HERE = { people: 'Somebody', faces: 'Somebody', dressing: 'Somebody', monsters: 'Somebody', own_things: 'Something', weapons: 'Something', armor: 'Something' }; // made without any agent, with this button below the palette

/** back(): what was there before. wish(words): into the box below the palette, if an area is open. at: a page that is wanted at once */
export async function gallery(back, wish, at = '') {
  const { rows } = await during('Looking what there is', read('choices', 'gallery'));
  const cards = element('div', undefined, { className: 'gallery' }), find = element('input', undefined, { type: 'search', placeholder: 'What would you like to make?', autocomplete: 'off', spellcheck: false });
  find.setAttribute('aria-label', 'Search in all that can be made');
  const none = element('p', 'Nothing here is called so. "Help" at the top searches in all that is written.', { className: 'note', hidden: true });
  for (const [name, title, about, picture] of rows) {
    const one = element('button', undefined, { type: 'button' });
    one.dataset.page = name;
    one.append(element('img', undefined, { src: `images/${picture}`, alt: '', loading: 'lazy' }), element('b', title), element('span', about));
    one.addEventListener('click', () => about_(name).catch((err) => notice(err.message, { bad: true })));
    cards.append(one);
  }
  find.addEventListener('input', () => {
    const words = find.value.toLowerCase().split(/\s+/).filter(Boolean);
    for (const one of cards.children) one.hidden = !words.every((word) => one.textContent.toLowerCase().includes(word));
    none.hidden = [...cards.children].some((one) => !one.hidden);
  });
  const all = (top = 0) => {
    show('What you can make', [element('p', 'Choose a picture, and you read what one says for it.', { className: 'word' }), find, cards, none], [...(back ? [['Back', back]] : []), ['Close', null]]);
    $('ask').classList.add('broad');
    cards.scrollTop = top;
  };

  async function about_(name) {
    const top = cards.scrollTop, { title, about, picture, address, says } = await read('choices', `gallery ${name}`);
    const list = element('ul', undefined, { className: 'speeches' });
    for (const [words, what] of says) {
      const row = element('li'), take = (label, hint, does) => { const button = element('button', label, { type: 'button', title: hint }); button.addEventListener('click', does); return button; };
      row.append(element('q', words), ...(what ? [element('span', what)] : []), take('Copy', 'To say it to your agent', async (event) => { await copied(words); event.target.textContent = 'Copied'; }),
        ...(wish && HERE[name] ? [take('Use it here', `It comes into the box below the palette. Then press "${HERE[name]}"`, () => { $('ask').close(); wish(words); })] : []));
      list.append(row);
    }
    const more = element('a', 'Read all about it', { href: address, target: '_blank', rel: 'noopener' });
    show(title, [element('img', undefined, { src: `images/${picture}`, alt: '', className: 'shown' }), element('p', about, { className: 'word' }), list, more], [['Back', () => all(top)], ['Close', null]]);
    $('ask').classList.add('broad');
  }
  all();
  if (at) await about_(at); else find.focus();
}
