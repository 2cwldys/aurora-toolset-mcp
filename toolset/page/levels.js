// The heights of an area as numbers: one for each corner of its tiles, north at the top. What is written there becomes one step of shape_terrain, and the ground around it follows by itself
import { element, notice, read } from './small.js';
import { show } from './handover.js';

const MOST = 20; // more than any hill needs, and a number typed wrong stays harmless

/** area: its file. does(tool, given, hand): one step in the module. had: what was written before the engine refused it, {"x y": level} */
export async function levels(area, title, does, had = {}) {
  const { rows, ground, step, stands } = await read('choices', `heights of ${area}`);
  const now = (x, y) => rows[rows.length - 1 - y][x], below = new Map(stands.map(([x, y, name]) => [`${x} ${y}`, name]));
  const table = element('table'), changed = new Map(), head = element('tr');
  head.append(element('td'), ...rows[0].map((_, x) => element('th', x, { scope: 'col' })));
  table.append(head);
  /** The corners that no tile fits: what was written there differs by more than one from what was written, or can't change, beside it or across */
  const steep = () => {
    const firm = (x, y) => changed.get(`${x} ${y}`)?.[2] ?? (below.has(`${x} ${y}`) ? now(x, y) : undefined), bad = new Set();
    for (const [x, y, high] of changed.values()) for (const dx of [-1, 0, 1]) for (const dy of [-1, 0, 1]) if (Math.abs(high - (firm(x + dx, y + dy) ?? high)) > 1) bad.add(`${x} ${y}`);
    for (const box of table.querySelectorAll('input')) box.parentElement.classList.toggle('bad', bad.has(box.dataset.at));
    return bad.size;
  };
  const paint = (box) => { box.parentElement.style.setProperty('--high', Math.min(1, (Number(box.value) || 0) / 5)); };
  rows.forEach((row, n) => {
    const line = element('tr'), y = rows.length - 1 - n;
    line.append(element('th', y, { scope: 'row' }), ...row.map((high, x) => {
      const cell = element('td'), key = `${x} ${y}`, name = below.get(key);
      const box = element('input', undefined, { type: 'number', min: 0, max: MOST, step: 1, value: had[key] ?? high, disabled: Boolean(name), title: name ? `${name} stands here. Take it away first, and the ground can change` : ground[n][x] });
      box.setAttribute('aria-label', `Height at ${x} from the west and ${y} from the south`);
      const note = () => {
        const value = Number(box.value);
        if (box.value !== '' && Number.isInteger(value) && value >= 0 && value <= MOST && value !== high) changed.set(key, [x, y, value]);
        else changed.delete(key);
        cell.classList.toggle('new', changed.has(key));
        paint(box);
      };
      box.dataset.at = key;
      box.addEventListener('input', () => { note(); steep(); });
      box.addEventListener('focus', () => box.select());
      cell.append(box);
      note();
      return cell;
    }));
    table.append(line);
  });
  table.addEventListener('keydown', (event) => { // up and down make it higher and lower, as in every box with a number. With Ctrl all four go to the next corner
    const [aside, on] = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key] ?? [];
    if (aside === undefined || !event.ctrlKey && on) return;
    event.preventDefault();
    const cell = event.target.closest('td'), next = table.rows[cell.parentElement.rowIndex + on]?.cells[cell.cellIndex + aside]?.querySelector('input');
    next?.focus();
  });
  const wide = element('div', undefined, { className: 'levels' });
  wide.append(table);
  const keep = async () => {
    if (!changed.size) return notice('Nothing was changed.');
    const again = () => levels(area, title, does, Object.fromEntries([...changed].map(([key, [, , value]]) => [key, value]))); // nothing of what was written is lost
    if (steep()) { notice('No tile is as steep as that: the red corners differ by more than one from a corner beside them or across.', { bad: true, long: 12000 }); return again(); }
    if (await does('shape_terrain', { area, steps: [{ do: 'level', corners: [...changed.values()] }] }, `${title}: the height of ${changed.size === 1 ? 'one corner' : `${changed.size} corners`}`)) return undefined;
    return again(); // the reason is said below
  };
  show(`Heights of ${title}`, [element('p', `Each number is a corner of the tiles, and north is at the top. One more is ${step} m higher. Corners beside each other or across can differ by one, and the ground around follows by itself.`, { className: 'word' }), wide],
    [['Leave it', null], ['Shape it', keep, true]]);
  for (const box of table.querySelectorAll('input')) paint(box);
  steep();
}
