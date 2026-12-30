// The line below the picture in which one says something to one's agent: always there, also while one plays or while the agent is at work. It says who is there, whom of them one speaks to, and when they have heard it.
// Written or spoken: the microphone stands beside it (speaking.js). What is made from words without any agent stands at the left, in the palette
import { $, element, notice, send } from './small.js';
import { show } from './handover.js';

const STAYS = 9000; // milliseconds that "has heard" stays before it says again who is there
const short = (words, most = 46) => { const line = words.replace(/\s+/g, ' '); return line.length > most ? `${line.slice(0, most - 3).trimEnd()}...` : line; };
const inRow = (names) => (names.length < 2 ? names.join('') : `${names.slice(0, -1).join(', ')} and ${names.at(-1)}`);

/** Of several, the one who leads: agents.mjs, leader */
const leader = (those) => (those.some(({ wakes }) => wakes) ? those.find(({ wakes, busy }) => !wakes && busy) ?? null : null);
const mixed = (those) => those.some(({ wakes }) => wakes) && those.some(({ wakes }) => !wakes);

/** When an agent hears it: a local one listens all the time, and another one only while it works */
export const hears = ({ wakes, busy, does }) => (does ? 'with its next step' : wakes ? 'at once' : busy ? 'with its next step' : 'as soon as you write to it in its own window');

export class AgentBar {
  /** about(): what is open and chosen, see agents.mjs. rest(): whoever is done typing goes on where they were */
  constructor({ about, rest }) {
    Object.assign(this, { about, rest, there: [], said: [], card: null, who: '', starts: false, heard: new Map(), seen: new Set(), form: $('tells'), box: $('tell') });
    this.form.addEventListener('submit', (event) => { event.preventDefault(); this.sends(); });
    this.box.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) { event.preventDefault(); this.sends(); }
      if (event.key === 'Escape' && !event.defaultPrevented) { event.preventDefault(); this.box.blur(); this.rest(); }
    });
    this.draw();
  }

  /** What the server has seen: {there, said, card, starts} */
  at({ there, said, card = null, starts = this.starts }) {
    Object.assign(this, { there, said, card, starts });
    for (const one of said) for (const { id, heard } of one.to) if (heard && !this.seen.has(`${one.number}/${id}`)) {
      this.seen.add(`${one.number}/${id}`);
      this.heard.set(one.number, Date.now());
      setTimeout(() => this.draw(), STAYS + 50);
    }
    if (this.who !== 'all' && !there.some(({ id }) => id === this.who)) this.who = '';
    this.draw();
  }

  /** Whom one speaks to now. Nobody has chosen: whoever has this module open, or whoever did something last */
  get to() {
    if (this.who === 'all' && this.there.length > 1) return this.there;
    const one = this.there.find(({ id }) => id === this.who) ?? this.there[0];
    return one ? [one] : [];
  }

  async sends() {
    const text = this.box.value.trim();
    if (!text) { this.box.focus(); return; }
    this.box.value = '';
    try {
      await send('agents', { text, to: this.to.map(({ id }) => id), about: this.about() });
    } catch (err) {
      if (!this.box.value) this.box.value = text; // nobody has to write it twice
      notice(err.message, { bad: true, long: 9000 });
    }
  }

  async back(number) {
    const words = this.said.find((one) => one.number === number)?.text ?? ''; // afterwards it is gone from there
    const { back } = await send('agents', { back: number });
    if (back && !this.box.value) this.box.value = words;
    if (back) this.box.focus();
    if (!back) notice('It was heard just now. Say what shall be different.', { long: 6000 });
  }

  /** What is true of the last words, or of those who are there -> [words, its number if it can be taken back, way to look, all of it if it was shortened] */
  line() {
    const waits = this.said.filter(({ to }) => to.some(({ heard, old }) => !heard && !old)), last = waits.at(-1), more = waits.length > 1 ? ` ${waits.length - 1} more ${waits.length > 2 ? 'wait' : 'waits'}, too.` : '';
    if (last) {
      const open = last.to.filter(({ heard, old }) => !heard && !old), [one] = open, agent = this.there.find(({ id }) => id === one.id);
      if (!one.id) return [`"${short(last.text)}": ${one.gone ? `${one.gone} ended before it heard this. ` : ''}Whoever of your agents comes first hears it, within an hour.${more}`, last.number, 'waits'];
      if (last.to.length > open.length) return [`"${short(last.text)}": ${last.first || inRow(last.to.filter(({ heard }) => heard).map(({ name }) => name))} does it, and ${inRow(open.map(({ name }) => name))} will hear of it.${more}`, 0, 'heard'];
      if (open.length > 1) return [`"${short(last.text)}": ${inRow(open.map(({ name }) => name))} hear it. Whoever is first does it.${more}`, last.number, 'waits'];
      if (last.lead) return [`"${short(last.text)}": ${one.name} hears it ${agent ? hears(agent) : 'with its next step'}, and leads.${more}`, last.number, 'waits'];
      return [`"${short(last.text)}": ${one.name} hears it ${agent ? hears(agent) : 'with its next step'}.${more}`, last.number, 'waits'];
    }
    const now = [...this.said].reverse().find(({ number }) => Date.now() - (this.heard.get(number) ?? 0) < STAYS);
    if (now) return [`${now.first || inRow(now.to.filter(({ heard }) => heard).map(({ name }) => name || 'Your agent'))} has heard it${now.lead ? ' and leads' : ''}: "${short(now.text)}"`, 0, 'heard'];
    if (this.card) return [this.onCard(40), 0, 'works', this.onCard(160)];
    return this.rests();
  }

  /** The painter and the voices need the graphics card, and so does a local model: whether that waits meanwhile. most: letters for what they do, for the line has to have room for the rest, too */
  onCard(most) {
    const { name, does, beside } = this.card, [one] = this.to, mine = one?.wakes, [words] = this.rests(), begins = `${name}: ${short(does, most).replace(/([^.])[.:,\s]$/, '$1')}`;
    const model = !this.there.some(({ wakes }) => wakes) ? '' : beside ? `The local agent goes on beside it${mine && !one.does ? ' and hears you at once' : ''}.` : `The local agent waits for the card${mine ? ' and hears you then' : ''}.`;
    return [begins.endsWith('.') ? begins : `${begins}.`, model, one && !(mine && model.includes('hears')) ? words : ''].filter(Boolean).join(' ');
  }

  /** Whoever is there, when nothing was said */
  rests() {
    const { to } = this, [one] = to;
    if (!one) return ['No agent is here yet. What you say waits an hour for whoever comes first.', 0, 'none'];
    const lead = to.length > 1 ? leader(to) : null, rest = to.length > 1 && !lead && mixed(to) ? to.find(({ wakes }) => !wakes) : null;
    if (lead) return [`${lead.name} leads, and gives parts of it to the local agent.`, 0, ''];
    if (rest) return [`${rest.name} rests, so the local agent does it alone. Write to ${rest.name} in its own window, and it leads.`, 0, ''];
    if (to.length > 1) return ['All of them hear it, and whoever is first does it. So nothing is made twice.', 0, ''];
    const elsewhere = one.here ? '' : one.module ? `, in ${one.module}` : '';
    if (one.does) return [`${one.name} is at work${elsewhere}: ${one.does}`, 0, 'works'];
    return [one.wakes ? `${one.name} waits for you and hears you at once.` : one.busy ? `${one.name} is at work${elsewhere}. It hears you with its next step.` : `${one.name} rests${elsewhere}. It hears you as soon as you write to it in its own window.`, 0, one.busy || one.wakes ? 'works' : ''];
  }

  draw() {
    const { to } = this, chips = $('towhom'), names = this.there.map(({ id, name, does, busy, wakes, module, model }) => ({ id, name, on: Boolean(does) || busy || wakes, title: [model, module && `has ${module} open`, does].filter(Boolean).join(', ') }));
    const all = names.length > 1 ? [...names, { id: 'all', name: names.length === 2 ? 'Both' : 'All', on: true, title: mixed(this.there) ? `${this.there.find(({ wakes }) => !wakes).name} leads, and gives parts of it to the local agent` : 'All of them hear it, and whoever is first does it' }] : names;
    const now = JSON.stringify([all, to.map(({ id }) => id), this.starts]);
    if (now !== this.drawn) {
      this.drawn = now;
      const chosen = to.length > 1 ? 'all' : to[0]?.id;
      if (all.length > 4) { // more than there is room for
        const list = element('select', undefined, { ariaLabel: 'Whom you speak to' });
        for (const { id, name } of all) list.append(element('option', name, { value: id, selected: id === chosen }));
        list.addEventListener('change', () => { this.who = list.value; this.draw(); });
        chips.replaceChildren(list);
      } else chips.replaceChildren(...all.map(({ id, name, on, title }) => {
        const chip = element('button', name, { type: 'button', title, className: on ? 'on' : '' });
        chip.setAttribute('aria-pressed', id === chosen);
        chip.addEventListener('click', () => { this.who = id; this.draw(); this.box.focus(); });
        return chip;
      }), ...(all.length ? [] : [this.begins()]));
      this.box.placeholder = 'What would you like changed? (T)';
    }
    const [words, number, look, whole = words] = this.line(), line = $('toldso');
    if (line.dataset.now === `${words}/${number}`) return;
    line.dataset.now = `${words}/${number}`;
    line.className = look;
    line.replaceChildren(element('span', words, { title: whole }));
    if (number) {
      const back = element('button', 'Take it back', { type: 'button' });
      back.addEventListener('click', () => this.back(number).catch((err) => notice(err.message, { bad: true })));
      line.append(back);
    }
  }

  /** Nobody is here: how one gets somebody */
  begins() {
    const button = element('button', 'Who can hear me?', { type: 'button', title: 'How an agent comes here' });
    button.addEventListener('click', () => show('Who can hear you here', [
      element('p', 'An agent that uses this toolset is seen here by itself, as soon as it has done its first step. You speak to it in the line below the picture, and what it makes appears in your module.'),
      element('p', 'Claude: open it as you always do, and tell it which module you work on. It hears this line while it works.'),
      element('p', `The local agent runs on this computer, and it listens all the time.${this.starts ? '' : ' Start it with local_agent/agent.sh in a terminal, or with local_agent\\agent.cmd.'}`),
      element('p', 'Without any agent you still have the box at the left, in the palette: "Not there? Say what you want".', { className: 'word' }),
    ], [...(this.starts ? [['Open the local agent', () => this.opens()]] : []), ['Good', null, true]]));
    return button;
  }

  async opens() {
    const { started } = await send('agents', { start: true });
    notice(started ? 'The local agent opens in a window of its own. As soon as it is ready it stands below the picture.' : 'It could not be opened. Start it with local_agent\\agent.cmd.', { bad: !started, long: 9000 });
  }

  focus() { this.box.focus(); }
}
