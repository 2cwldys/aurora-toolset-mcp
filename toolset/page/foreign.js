// A script that hangs on something without being the module's own. What the game or a hak brings is read here, and a copy of one's own can take its place. What nobody has written yet is begun
import { during, element, notice, read } from './small.js';
import { show } from './handover.js';
import { field, filled } from './newarea.js';
import { functions, painted } from './script.js';

/** A name for a copy: nw_c2_default5 -> my_c2_default5, and my_c2_default5_2 if that one is taken */
export function ownName(name, taken) {
  const own = `my_${name.replace(/^[a-z]{1,2}\d?_/, '')}`;
  for (let n = 1; ; n += 1) {
    const end = n > 1 ? `_${n}` : '';
    if (!taken(own.slice(0, 16 - end.length) + end)) return own.slice(0, 16 - end.length) + end;
  }
}

/** taken(name): whether the module has a script that is called so. begin(name): nobody has written it. copy(its new name, the code) */
export async function foreign(name, { taken, begin, copy }, line = 0) {
  const [its, known] = await during(`Reading ${name}`, Promise.all([read('choices', `code of ${name}.nss`), functions()]));
  if (!its.from) return begin(name);
  const said = (words) => element('p', words, { className: 'word' });
  if (its.code === null) return show(name, [said(`This script is from ${its.from}, and only compiled: it runs as it is, but its code isn't there.`)], [['Good', null, true]]);
  const code = element('pre');
  if (line) { // one line of it is meant
    const all = its.code.split('\n'), before = all.slice(0, line - 1).join('\n');
    code.append(...painted(before + (before && '\n'), known), element('mark', all[line - 1]), ...painted(`\n${all.slice(line).join('\n')}`, known));
  } else code.append(...painted(its.code, known));
  const own = async () => {
    const given = await filled('My own copy', 'Make it', field('Its name: up to 16 letters, digits and _', 'name', { required: true, maxLength: 16, pattern: '[A-Za-z0-9_]+', value: ownName(name, taken) }));
    if (!given) return;
    const called = given.name.toLowerCase();
    if (taken(called)) notice(`There is a script ${called} already, and it was not written over. Take another name.`, { bad: true }); else await copy(called, its.code);
  };
  show(name, [said(`From ${its.from}, where it stays as it is. To change it, make a copy of your own, which takes its place here.`), code], [['Close', null], ['Make my own copy', own, true]]);
  document.getElementById('ask').classList.add('broad', 'foreign');
  code.querySelector('mark')?.scrollIntoView({ block: 'center' });
}
