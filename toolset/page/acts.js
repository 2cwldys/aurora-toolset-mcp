// What one can do with a whole area, a blueprint, a conversation, a script or a quest: another one like it, and away with it. The buttons stand under its name, and the keys are those of a thing in an area
import { element, notice } from './small.js';
import { show } from './handover.js';
import { field, filled } from './newarea.js';
import { levels } from './levels.js';
import { slides } from './slides.js';
import { asked } from './bybutton.js';

const OWN = 5; // the factions before this number are the game's own, and stay
const KINDS = { utc: 'creature', uti: 'item', utp: 'placeable', utd: 'door', utm: 'merchant', uts: 'sound', utw: 'waypoint', utt: 'trigger', ute: 'encounter' }; // what the engine can copy and take away

export class Acts {
  /** does(tool, given, hand, fresh): one step in the module. many(key): how much is in an area. shop(who, area): somebody there opens one. asks(who): somebody there gives players a quest. leads(key, title): where a door leads. crew(title): the buttons about who works in an area */
  constructor(does, many, shop, asks, leads, crew, beside) {
    Object.assign(this, { does, many, shop, asks, leads, crew, beside, now: null });
  }

  /** The buttons for what is chosen. sliders: what a library lets people set like that, see sliding.py. hilly: its ground can be raised. questions: the buttons of libraries that ask something, see bybutton.py. An empty list: there is nothing of that kind to do */
  of(key, title, sliders = [], hilly = false, questions = []) {
    const rows = this.buttons(key, title);
    for (const { name, title: words, about } of questions) {
      const button = element('button', words, { type: 'button', title: about });
      button.addEventListener('click', () => this.question(name, key).catch((err) => notice(err.message, { bad: true, long: 12000 })));
      rows.at(-1)?.append(button);
    }
    for (const { name, title: words } of sliders) {
      const button = element('button', words, { type: 'button', title: 'With sliders, and you see it while you pull at them' });
      button.addEventListener('click', () => this.slide(name, key, title));
      rows.at(-1)?.append(button);
    }
    if (hilly) {
      const button = element('button', 'Heights', { type: 'button', title: 'The height of each corner as a number, for terraces and hills that are exactly so' });
      button.addEventListener('click', () => levels(key.slice(5), title, this.does).catch((err) => notice(err.message, { bad: true, long: 12000 })));
      rows.at(-1)?.append(button);
    }
    if (key.startsWith('area:')) {
      const button = element('button', 'Another beside it', { type: 'button', className: 'two', title: 'A second area at the right of this one, to work in both. Once more: only one again' });
      button.addEventListener('click', () => this.beside());
      rows.at(-1)?.append(button, ...this.crew(title));
    }
    return rows;
  }

  /** The sliders of a library, and what comes of them as one step */
  async slide(name, key, title) {
    const said = await slides(name, key);
    if (said) await this.does(...said, `Another ${name}: ${title}`, 'seen');
  }

  /** The questions of a library, and what comes of the answers as one step */
  async question(name, key) {
    const its = await asked(name, key);
    if (its) await this.does('do_steps', { steps: its.steps }, its.says, 'seen'); // they chose it themselves, so only what couldn't be done is told
  }

  buttons(key, title) {
    const [, code, ending] = /^blueprint:(.+)\.(\w{3})$/.exec(key) ?? [];
    const area = key.startsWith('area:') ? key.slice(5) : '';
    const [, book, name] = /^(talk|quest|script|window):(.+?)(?:\.dlg|\.nss|\.jui)?$/.exec(key) ?? [];
    const [, where, its, n] = /^thing:(.+)\/(creature|door|placeable|store|sound|waypoint|trigger|encounter)\/(\d+)$/.exec(key) ?? [];
    if (its) { // it is copied and taken away with the buttons below the picture
      this.now = null;
      const row = element('div', undefined, { className: 'acts' });
      const button = element('button', 'Into the palette', { type: 'button', title: 'Make a blueprint of it as it stands here, to place it again anywhere' });
      button.addEventListener('click', () => this.print(title, `${where} > ${its}/${n}`));
      row.append(button);
      if (its === 'creature') {
        const sells = element('button', 'Open a shop', { type: 'button', title: 'They sell something: a few questions, and the shop, its wares and their words are there' });
        sells.addEventListener('click', () => this.shop(title, where));
        const wants = element('button', 'Give a quest', { type: 'button', title: 'They ask players for something: a few questions, and the journal, what they say and what is missing are there' });
        wants.addEventListener('click', () => this.asks(title));
        row.append(sells, wants);
      }
      if (its === 'door' || its === 'trigger') {
        const way = element('button', 'Leads to', { type: 'button', title: 'Choose the door on the other side, and both lead to each other' });
        way.addEventListener('click', () => this.leads(key, title));
        row.append(way);
      }
      return [row];
    }
    if (/^faction:/.test(key)) {
      if (Number(key.slice(8)) < OWN) { this.now = null; return []; }
      this.now = { key, title, what: `faction > ${title}` };
      const row = element('div', undefined, { className: 'acts' }), button = element('button', 'Take away', { type: 'button', title: 'Delete. Who is in it belongs to the one it came from then' });
      button.addEventListener('click', () => this.away());
      row.append(button);
      return [row];
    }
    this.now = area || KINDS[ending] || book ? { key, title, area, code, kind: KINDS[ending], what: book && `${{ talk: 'conversation', quest: 'journal', script: 'script', window: 'window' }[book]} > ${name}` } : null;
    if (!this.now) return [];
    const row = element('div', undefined, { className: 'acts' });
    for (const [words, keys, run] of [['Copy', 'Ctrl+D', () => this.copy()], ['Take away', 'Delete', () => this.away()]]) {
      const button = element('button', words, { type: 'button', title: keys });
      button.addEventListener('click', run);
      row.append(button);
    }
    return [row];
  }

  /** Whether the key was for it. chosen: what is chosen by now. Its buttons may still be on their way, and then those of the one before must not count */
  key(event, chosen) {
    if (this.now?.key !== chosen) return false;
    const does = event.key === 'Delete' ? () => this.away() : event.ctrlKey && event.key.toLowerCase() === 'd' ? () => this.copy() : null;
    does?.();
    return Boolean(does);
  }

  async copy() {
    const { title, area, code, kind, what } = this.now;
    const said = await filled(`Another one like ${title}`, 'Make it', field('Its name', 'name', { required: true, maxLength: 60, value: `${title} 2` }));
    if (!said) return;
    const hand = `${title} copied, as ${said.name}`;
    if (area || what) await this.does('set_properties', { what: area || what, values: { 'Copy To': said.name } }, hand, true);
    else await this.does('edit_blueprint', { name: said.name, kind, copy_of: code }, hand, true);
  }

  /** A blueprint of what stands there, with all that was changed in it */
  async print(title, what) {
    const said = await filled(`${title}, into the palette`, 'Make it', field('Its name', 'name', { required: true, maxLength: 60, value: title }));
    if (said) await this.does('edit_blueprint', { name: said.name, copy_of: what }, `${title} into the palette, as ${said.name}`, true);
  }

  away() {
    const { key, title, area, code, kind, what } = this.now;
    if (what) return this.does('set_properties', { what, values: { Remove: true } }, `${title} taken away`);
    if (!area) return this.does('edit_blueprint', { name: code, kind, values: { Remove: true } }, `${title} taken away`); // who was made after it stays, so there is nothing to ask
    const many = this.many(key);
    return show(`Take ${title} away?`, [element('p', many ? `All that is in it goes along: ${many} ${many === 1 ? 'thing' : 'things'}.` : 'There is nothing in it.'), element('p', 'Undo brings it back.', { className: 'word' })],
      [['No', null], ['Yes, take it away', () => this.does('set_properties', { what: area, values: { Remove: true } }, `${title} taken away`), true]]);
  }
}
