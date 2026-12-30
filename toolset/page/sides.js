// The lists at the left and the right are as wide as somebody wants them: a line between, to be dragged with the mouse or moved with the arrow keys. A double click makes it as it was.
// And all around the picture can go away for a while
import { $, element } from './small.js';
import { scaled } from './size.js';

const SIDES = { left: { is: 296, least: 200, most: 620, way: 1, name: 'How wide the list is' }, right: { is: 348, least: 260, most: 760, way: -1, name: 'How wide the settings are' } };

/** Only the picture, and once more all of it. What was chosen, what is open and how wide the lists are stays as it was */
export function roomy(yes = !$('desk').hasAttribute('data-roomy')) {
  $('desk').toggleAttribute('data-roomy', yes);
  $('roomy').setAttribute('aria-pressed', yes);
  if (yes && document.activeElement?.closest('#left, #right, #kit')) $('view').focus();
}

export function sides() {
  $('roomy').addEventListener('click', () => roomy());
  for (const [side, { is, least, most, way, name }] of Object.entries(SIDES)) {
    const bar = element('div', undefined, { id: `wide-${side}`, className: 'wide', tabIndex: 0, title: `${name}. Double click: as before` });
    for (const [key, value] of [['role', 'separator'], ['aria-orientation', 'vertical'], ['aria-label', name], ['aria-valuemin', least], ['aria-valuemax', most]]) bar.setAttribute(key, value);
    let now = is, wish = is, from = null;
    const set = (wide) => {
      wish = wide;
      now = Math.round(Math.max(least, Math.min(most, scaled(innerWidth) * 0.45, wide))); // the area keeps some room in any window
      document.documentElement.style.setProperty(`--${side}`, `${now}px`);
      bar.setAttribute('aria-valuenow', now);
    };
    bar.addEventListener('pointerdown', (event) => { from = [event.clientX, now]; bar.setPointerCapture(event.pointerId); });
    bar.addEventListener('pointermove', (event) => { if (from) set(from[1] + scaled(event.clientX - from[0]) * way); });
    for (const end of ['pointerup', 'pointercancel']) bar.addEventListener(end, () => { from = null; });
    bar.addEventListener('dblclick', () => set(is));
    bar.addEventListener('keydown', (event) => {
      const by = { ArrowLeft: -20, ArrowRight: 20 }[event.key];
      if (by) { set(now + by * way); event.preventDefault(); event.stopPropagation(); }
    });
    for (const event of ['resize', 'sized']) addEventListener(event, () => set(wish)); // a window that was small in between gets back what it had
    set(is);
    $('desk').append(bar);
  }
}
