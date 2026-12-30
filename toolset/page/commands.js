// All that one can do right now, in one list: somebody types a word, and Enter does it. It is read off the buttons of the page itself, so a new button is in it from its first day, and what can't be done now isn't
import { $, element, notice } from './small.js';
import { WAYS, files, listed } from './files.js';
import { show } from './handover.js';

const WHERE = { does: 'With what is chosen', right: 'With what is chosen', kit: 'Put into the area', tools: 'The picture', bar: 'Above', sides: 'At the left', say: 'Say what you want' }; // what fits the chosen thing comes first
const cased = (words) => words.trim().replace(/\s+/g, ' ');

/** What a click on one of all the things does: it goes there if a menu or a button above has it, and says the rest of the way. where: such as 'View > What the picture shows: "Fog"' */
export function leads(what, where, menus) {
  const [, menu, row] = /^([A-Z]\w+) > ([^,:]+(?:, and their order)?)/.exec(where) ?? [], [, name] = /^the button "([^"]+)" above/.exec(where) ?? [];
  const there = menu ? menus.find(([one]) => one === menu)?.[1].find(({ words, not }) => words?.toLowerCase() === row.trim().toLowerCase() && !not)?.run : name && [...$('kit').querySelectorAll('button')].find((one) => cased(one.innerText) === name && !one.disabled);
  const all = where === (menu ? `${menu} > ${row}` : `the button "${name}" above`);
  return () => {
    if (there) { if (menu) there(); else there.click(); }
    if (!there || !all) notice(`${what}: ${where}.`, { long: 12000 });
  };
}

/** keys: [[words, its key, what it does]] for what has a key and no button. file: what files() wants to know. menus: the rows of the menus, see menus.js: they also know what each is called in the Aurora toolset.
    things: all that the Aurora toolset or Moonglow can do and where it is here, see toolset/whereis.mjs. only: these alone */
export function commands(keys, file, menus, things = [], only = false) {
  const all = keys.map(([words, key, run]) => [words, key, run]);
  for (const [place, where] of Object.entries(WHERE)) for (const button of $(place).querySelectorAll(place === 'right' ? '.acts button, .arrange button' : 'button')) {
    if (button.disabled || !button.checkVisibility() || ['file', 'all', 'wants'].includes(button.id) || button.closest('#menus') || !cased(button.innerText)) continue; // what is in the menus stands here by itself
    const title = cased(button.title || ''), words = cased(button.innerText);
    all.push([words, title && title !== words ? title.replace(`${words} (`, '(').replace(/^\((.+)\)$/, '$1') : where, () => button.click()]);
  }
  for (const [words, more] of WAYS) all.push([words, `File: ${more}`, () => files(file, words)]);
  const known = new Map(all.map((one) => [one[0].toLowerCase(), one]));
  for (const [menu, those] of menus) for (const { words, key, aurora, run: does, not } of those) {
    if (!words || not) continue;
    const one = known.get(words.toLowerCase());
    if (!one) all.push([words, [`${menu}${key ? `, ${key}` : ''}`, aurora && `in Aurora: ${aurora}`].filter(Boolean).join(' · '), does]);
    else if (aurora) one[1] += ` · in Aurora: ${aurora}`;
  }
  if (only) all.length = 0;
  for (const [what, where, aurora, part] of things) if (only || !known.has(what.toLowerCase())) all.push([what, [where, aurora && `in Aurora: ${aurora}`].filter(Boolean).join(only ? '\n' : ' \u00b7 '), leads(what, where, menus), only && part]);
  const rows = all.map(([words, more, , part], n) => [n, words, more, part]);
  const run = ([n], _, drawn) => { if (!drawn) { $('ask').close(); all[n][2](); } };
  const list = listed(rows, run, 'What do you want to do?', '', only ? all.length : undefined);
  const [find, box] = list;
  box.classList.add('long');
  find.addEventListener('keydown', (event) => {
    if (event.key === 'Enter') { event.preventDefault(); box.querySelector('button')?.click(); }
    if (event.key === 'ArrowDown') { event.preventDefault(); box.querySelector('button')?.focus(); }
  });
  box.addEventListener('keydown', (event) => {
    const next = { ArrowDown: 'nextElementSibling', ArrowUp: 'previousElementSibling' }[event.key];
    if (next) { event.preventDefault(); (document.activeElement[next] ?? find).focus(); }
  });
  const says = only ? `All ${things.length} things that you can do by hand, and where each is. Type a word of it, or what it is called in the Aurora toolset. A click goes there, or says the way.` : 'Type a word of it, or what it is called in the Aurora toolset. Enter does the first one.';
  show(only ? 'Where everything is' : 'What you can do now', [element('p', says, { className: 'word' }), ...list], [['Close', null]]);
  $('ask').classList.toggle('allways', only);
  find.focus();
}
