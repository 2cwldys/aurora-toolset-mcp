// "Try it here": an example from a page of the wiki is done in the module that is open. Its person sets the names of their own things first. See wikipage.js in the previewer's page, and tried() in desk.js
import { element } from './small.js';
import { field, filled } from './newarea.js';

const LIKE = 'Village'; // the examples tell of one village, see aurora_mcp/examples.txt
const PLACES = new Set(['area', 'to_area']);

/** The same with the name of an area of this module instead of the one that the example tells of */
export function here(value, name) {
  if (typeof value === 'string') return value.replace(new RegExp(`\\b${LIKE}\\b`, 'g'), () => name);
  if (Array.isArray(value)) return value.map((one) => here(one, name));
  return value && typeof value === 'object' ? Object.fromEntries(Object.entries(value).map(([key, one]) => [key, here(one, name)])) : value;
}

const words = (name) => name.replaceAll('_', ' ').replace(/^./, (first) => first.toUpperCase());

/** areas: [{title, code}] of the module, now: the name of the one that is shown -> what the tool is given, or null if they don't want to */
export async function trying(tool, given, areas, now) {
  const its = areas.some(({ title }) => title === LIKE) ? given : here(given, now || areas[0]?.title || LIKE);
  const parts = Object.entries(its).map(([name, value]) => {
    if (PLACES.has(name) && areas.length && areas.some(({ title, code }) => [title, code].includes(value))) {
      const list = field(words(name), name, {}, 'select');
      list.querySelector('select').append(...areas.map(({ title, code }) => element('option', title, { value: title, selected: [title, code].includes(value) })));
      return list;
    }
    if (typeof value === 'boolean') {
      const tick = element('label', undefined, { className: 'tick' });
      tick.append(element('input', undefined, { type: 'checkbox', name, checked: value }), element('span', words(name)));
      return tick;
    }
    if (typeof value === 'number') return field(words(name), name, { type: 'number', step: 'any', value, defaultValue: value });
    if (typeof value === 'string' && !value.includes('\n')) return field(words(name), name, { value, defaultValue: value, maxLength: 2000 });
    const text = typeof value === 'string' ? value : JSON.stringify(value, null, 1);
    return field(words(name), name, { value: text, defaultValue: text, rows: Math.min(12, text.split('\n').length + 1), spellcheck: false, className: 'code' }, 'textarea');
  });
  const about = element('p', `Set the names of your own things. What is new is shown first and made after your yes. What only changes something is done at once, and Undo takes it back.`);
  const said = await filled(`Try ${tool}`, 'Try it', about, ...parts);
  if (!said) return null;
  const out = {};
  for (const [name, value] of Object.entries(its)) {
    if (!Object.hasOwn(said, name)) { if (typeof value === 'boolean') out[name] = false; continue; } // emptied: the tool goes by its own rule
    if (typeof value === 'number') out[name] = Number(said[name]);
    else if (typeof value === 'object') {
      try { out[name] = JSON.parse(said[name]); } catch (err) { throw new Error(`"${words(name)}" can't be read: ${err.message}`); }
    } else out[name] = said[name];
  }
  return out;
}
