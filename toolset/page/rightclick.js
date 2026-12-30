// The right mouse button on a thing, in the picture or at the left: it is chosen, and all that one can do with it stands at the mouse. What belongs to its kind is read off its settings (their names are those of
// fieldbook.py), and the rest off the buttons below the picture and at the right. So a new button is in here from its first day, as with Ctrl+K (commands.js)
import { $, element, still, tilesIn, tilesOf } from './small.js';
import { scaled } from './size.js';

const BAG = { creature: 'What they carry', placeable: 'What lies in it', merchant: 'What is for sale' };
const STANDS = { Open: 'Open', Opened: 'Open', Closed: 'Closed', 'Open the other way': 'Other way', Destroyed: 'Broken', Activated: 'On', Deactivated: 'Off', Default: 'As usual' };
const TICKS = { Locked: ['Lock it', 'Unlock it'], Active: ['Switch it on', 'Switch it off'] };

export class RightClick {
  /** middle, hands, fields: the picture, what is in the hand, the settings. choose(key): only this one. chosen(): the keys that are chosen by now. has(key): whether that is in the module.
      talk(): a new conversation for who is chosen. wrong(err) */
  constructor(its) {
    Object.assign(this, its);
    this.box = element('div', undefined, { id: 'can', hidden: true, tabIndex: -1 });
    this.box.setAttribute('role', 'menu');
    document.body.append(this.box);
    let down = null;
    $('stage').addEventListener('pointerdown', (event) => { down = event.button === 2 && !this.hands.held ? [event.clientX, event.clientY] : null; }, true);
    $('stage').addEventListener('contextmenu', (event) => {
      if (!event.target.closest('#view, #signs')) return;
      event.preventDefault();
      const keys = event.button !== 2; // the key for it, or Shift+F10
      if (keys ? this.hands.held : !down || !still(event, down)) return; // it was the camera that they moved with it, or what was in the hand is put away
      const sign = this.middle.signs.find(({ button }) => button.contains(event.target)), thing = !keys && !sign && event.target === $('view') && this.middle.thingAt(event);
      const { left, top, width, height } = $('view').getBoundingClientRect();
      if (keys && this.hands.aim?.works) { const { clientX, clientY } = this.hands.aim.event(); this.at(this.hands.aim.near()?.key, [clientX, clientY]); return; } // it stands where the cross is
      this.at(keys ? this.chosen()[0] : (sign || thing)?.key, keys ? [left + width / 2, top + height / 2] : [event.clientX, event.clientY]);
    });
    $('tree').addEventListener('contextmenu', (event) => {
      event.preventDefault();
      const row = event.target.closest('.row') ?? (event.button !== 2 && $('tree').querySelector('.at, [aria-selected=true]'));
      if (!/^(thing|area|blueprint|talk|script|quest):/.test(row?.dataset?.key ?? '')) return;
      const { left, bottom } = row.getBoundingClientRect();
      this.at(row.dataset.key, event.button === 2 ? [event.clientX, event.clientY] : [left + 40, bottom]);
    });
    addEventListener('pointerdown', (event) => { if (!event.target.closest('#can')) this.shut(); }, true);
    addEventListener('blur', () => this.shut());
    addEventListener('resize', () => this.shut());
    this.box.addEventListener('keydown', (event) => this.typed(event));
  }

  shut() { this.box.hidden = true; }

  /** key: what lies there. None: the bare ground */
  async at(key, spot) {
    this.shut();
    const turn = this.turn = {};
    try {
      if (key && !this.chosen().includes(key)) await this.choose(key);
      for (const end = Date.now() + 5000; key && this.fields.place.dataset.of !== this.fields.key && Date.now() < end;) await new Promise(requestAnimationFrame); // its settings are on their way
    } catch (err) { this.wrong(err); return; }
    if (turn === this.turn) this.open(key ? this.rows(key) : this.bare(spot), spot);
  }

  /** spot: where the mouse is. Of the ground below it one sees the tile */
  bare([clientX, clientY]) {
    const { kept } = this.hands, { area } = this.middle, tile = area && this.hands.tile({ clientX, clientY }), from = area && tilesIn(this.chosen()[0] ?? '', area);
    const all = tile && from && [0, 1].map((n) => [Math.min(from[0][n], tile[n]), Math.max(from[1][n], tile[n])]), ends = all && [0, 1].map((side) => all.map((one) => one[side]));
    const tiles = tile ? [['Light and movement of this tile', tile.join(', '), () => this.choose(tilesOf(area, tile), true)], ...(ends && String(ends) !== String(from) ? [['The same for all from the chosen one to here', '', () => this.choose(tilesOf(area, ...ends), true)]] : [])] : [];
    return [...(kept ? [[`Paste ${kept.title ?? kept.name ?? 'it'}`, 'Ctrl+V', () => this.hands.copy(kept)]] : []), ...(area ? [['The settings of this area', '', () => this.choose(`area:${area}`)]] : []), ...tiles, ...this.pressed($('tools'), '#home, #roomy, #layered')];
  }

  /** [[words, its key, what it does]], or [title, null, [[words, whether it is so now, what it does]]] for a choice */
  rows(key) {
    const { fields } = this, about = fields.about ?? { tabs: [] }, find = (label) => { for (const tab of about.tabs) for (const field of tab.fields) if (field.label === label) return [field, tab.name]; return []; };
    const set = (field, value) => fields.change(about, field, { [field.label]: value }), out = [], later = [];
    if (this.chosen().length < 2 && key.startsWith('thing:')) {
      const [talk] = find('Conversation'), [bag, tab] = find('Add Items'), holds = find('Has Inventory')[0], fixed = find('Static')[0]?.now; // that is only a picture for the game
      if (talk?.now && this.has(`talk:${talk.now}.dlg`)) out.push(['Its conversation', talk.now, () => this.choose(`talk:${talk.now}.dlg`, true)]);
      else if (talk && !talk.now && about.kind === 'creature') out.push(['Write a conversation', '', () => this.talk()]);
      const [words, there] = find('Popup Text');
      if (words && (words.now || !talk?.now)) out.push(['Words over it', words.now ? `“${words.now.length > 24 ? `${words.now.slice(0, 22)}…` : words.now}”` : '', () => { fields.turn(there); fields.place.querySelector('[data-label="Popup Text"]')?.focus(); }]);
      if (bag && holds?.now !== false) out.push([BAG[about.kind] ?? 'What is in it', '', () => { fields.turn(tab); fields.place.querySelector('[data-label="Add Items"]')?.lastElementChild.focus(); }]);
      for (const [label, [yes, no]] of Object.entries(TICKS)) { const [field] = find(label); if (field && !(label === 'Locked' && (holds?.now === false || fixed))) out.push([field.now ? no : yes, '', () => set(field, !field.now)]); }
      const [stays] = find('Fixed in Place');
      if (stays) (stays.now ? out : later).push([stays.now ? 'Let it be moved' : 'Fix it in place', '', () => set(stays, !stays.now)]);
      const [state] = find('Initial State');
      if (state && !fixed) out.push(['It stands there', null, state.rows.map(([value, words]) => [STANDS[words] ?? words, value === state.now, () => set(state, words)])]);
    }
    return [...out, ...this.pressed($('does'), 'button'), ...later, ...this.pressed(fields.place, 'header .acts button, .arrange button')];
  }

  /** Those of the page that can be pressed right now */
  pressed(place, those) {
    return [...place.querySelectorAll(those)].filter((one) => !one.disabled && one.checkVisibility()).map((one) => {
      const words = one.innerText.trim(), title = one.title.replace(`${words} (`, '(').replace(/^\((.+)\)$/, '$1');
      return [words, title.length < 14 && title !== words ? title : '', () => one.click()];
    });
  }

  open(rows, [x, y]) {
    if (!rows.length) return;
    const made = (words, run, role = 'menuitem') => {
      const one = element('button', words, { type: 'button', tabIndex: -1 });
      one.setAttribute('role', role);
      one.addEventListener('click', () => { this.shut(); if (this.back?.isConnected) this.back.focus(); Promise.resolve(run()).catch(this.wrong); });
      return one;
    };
    this.back = document.activeElement;
    this.box.replaceChildren(...rows.map(([words, key, run]) => {
      if (Array.isArray(run)) {
        const row = element('div');
        row.setAttribute('role', 'group');
        row.setAttribute('aria-label', words);
        row.append(...run.map(([one, now, does]) => { const button = made(one, does, 'menuitemradio'); button.setAttribute('aria-checked', now); return button; }));
        return row;
      }
      const one = made(words, run);
      if (key) one.append(element('kbd', key));
      return one;
    }));
    this.box.hidden = false;
    const { offsetWidth: wide, offsetHeight: high } = this.box;
    const to = (at, all, own) => `${Math.max(6, Math.min(scaled(at), scaled(all) - own - 6))}px`;
    Object.assign(this.box.style, { left: to(x, innerWidth, wide), top: to(y, innerHeight, high) });
    this.box.focus();
  }

  typed(event) {
    const all = [...this.box.querySelectorAll('button')], n = all.indexOf(document.activeElement);
    const to = { ArrowDown: n + 1, ArrowUp: n < 0 ? all.length - 1 : n - 1, ArrowRight: n + 1, ArrowLeft: n - 1, Home: 0, End: all.length - 1 }[event.key];
    if (to !== undefined) all[(to + all.length) % all.length].focus();
    else if (event.key === 'Escape' || event.key === 'Tab') { this.shut(); this.back?.focus(); } else if (!['Enter', ' '].includes(event.key)) return;
    else { event.stopPropagation(); return; } // the button does it
    event.preventDefault();
    event.stopPropagation();
  }
}
