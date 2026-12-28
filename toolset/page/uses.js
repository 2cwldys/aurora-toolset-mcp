// The tab "Used" of whatever is chosen: who carries it, who says it, what leads there, which script names it. A click goes there. aurora_mcp/uses.py finds them, and tells an agent the same
import { element, read } from './small.js';

/** go(key, line): opens it, and a script at this line */
export async function uses(key, go) {
  const { rows, many } = await read('choices', `uses of ${key}`), box = element('div', undefined, { className: 'used' });
  if (!many) box.append(element('p', 'Nothing else in the module names it. A name that a script puts together, or that a hak or a server uses, isn\u2019t known here.', { className: 'note' }));
  for (const [whose, who, how, file] of rows) {
    const button = element('button', undefined, { type: 'button', title: file });
    button.append(element('b', who), element('span', how));
    button.addEventListener('click', () => go(whose, Number(/^line (\d+):/.exec(how)?.[1] ?? 0)));
    box.append(button);
  }
  if (many > rows.length) box.append(element('p', `and ${many - rows.length} more`, { className: 'note' }));
  return box;
}
