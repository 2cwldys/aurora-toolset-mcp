// Another area beside the one in the middle. It is this same page once more, in a frame and with nothing but the picture. So one puts, moves and turns things there as here, and the list at the left
// and the settings at the right are for both. The two tell each other what is chosen, what hangs at the mouse, what Ctrl+C has kept, and that something was changed
import * as THREE from 'three';
import { $, ME, element } from './small.js';

/** The file name of the area, if this page is the one in the frame */
export const BESIDE = window.parent === window ? '' : new URLSearchParams(location.search).get('beside') ?? '';
const LEAST = 200; // pixels for each of the two

/** What hangs at the mouse, as it goes into the other picture: only data, or null if it belongs to this one, such as ground of its tileset */
export function goesOver(one) {
  if (one.anew || ['ground', 'ruler', 'wish'].includes(one.kind)) return null;
  return JSON.parse(JSON.stringify(one));
}
export const cameOver = (one) => (one?.parts ? { ...one, parts: one.parts.map((part) => ({ ...part, off: new THREE.Vector3().copy(part.off) })) } : one);

/** Both sides listen: heard({ name: value }) for what the other page tells. Nobody else can: it has to be that window, and of this address */
export function between(other, heard) {
  addEventListener('message', ({ source, origin, data }) => { if (origin === location.origin && source === other() && data?.beside) heard(data.beside); });
  return (what) => other()?.postMessage({ beside: what }, location.origin);
}

export class Beside {
  /** heard: see between. areas(): [{code, title}] of the module. swap(code): the two change places. closed(): it is gone */
  constructor({ heard, areas, swap, closed }) {
    Object.assign(this, { area: '', areas, swap, closed, share: 0.5 });
    this.tell = between(() => this.frame?.contentWindow, heard);
    this.box = element('section', undefined, { id: 'beside', hidden: true });
    this.box.setAttribute('aria-label', 'Another area beside it');
    this.list = element('select', undefined, { title: 'Which area is shown here' });
    this.list.setAttribute('aria-label', 'Which area is shown here');
    this.list.addEventListener('change', () => this.show(this.list.value));
    const row = element('div', undefined, { className: 'which' });
    row.append(this.list, this.button('Swap', 'The two change places. Ground and buildings are put into the left one', () => this.swap(this.area)), this.button('Close', 'Only one area again', () => this.hide()));
    this.box.append(row, this.bar());
    $('stage').after(this.box);
  }

  button(words, title, run) {
    const made = element('button', words, { type: 'button', title });
    made.addEventListener('click', run);
    return made;
  }

  /** The line between the two, to be dragged or moved with the arrow keys */
  bar() {
    const bar = element('div', undefined, { className: 'between', tabIndex: 0, title: 'How wide each of the two is. Double click: both alike' });
    for (const [key, value] of [['role', 'separator'], ['aria-orientation', 'vertical'], ['aria-label', 'How wide each of the two is'], ['aria-valuemin', 0], ['aria-valuemax', 100]]) bar.setAttribute(key, value);
    const set = (share) => {
      const wide = $('middle').clientWidth || 1, least = Math.min(0.5, LEAST / wide);
      this.share = Math.max(least, Math.min(1 - least, share));
      $('middle').style.setProperty('--beside', `${(100 * this.share).toFixed(2)}%`);
      bar.setAttribute('aria-valuenow', Math.round(100 * this.share));
    };
    let drags = false;
    bar.addEventListener('pointerdown', (event) => { drags = true; bar.setPointerCapture(event.pointerId); this.box.classList.add('drags'); }); // else the frame would take the mouse
    bar.addEventListener('pointermove', ({ clientX }) => { const { right, width } = $('middle').getBoundingClientRect(); if (drags) set((right - clientX) / width); });
    for (const end of ['pointerup', 'pointercancel']) bar.addEventListener(end, () => { drags = false; this.box.classList.remove('drags'); });
    bar.addEventListener('dblclick', () => set(0.5));
    bar.addEventListener('keydown', (event) => {
      const by = { ArrowLeft: 0.03, ArrowRight: -0.03 }[event.key];
      if (by) { set(this.share + by); event.preventDefault(); event.stopPropagation(); }
    });
    addEventListener('resize', () => set(this.share));
    set(0.5);
    return bar;
  }

  has(key) { return Boolean(this.area) && key === `area:${this.area}`; }

  show(code) {
    if (code === this.area) return;
    this.area = code;
    this.frame?.remove();
    this.frame = element('iframe', undefined, { title: 'Another area', src: `./?page=${ME}&beside=${encodeURIComponent(code)}` });
    this.box.prepend(this.frame);
    this.box.hidden = false;
    $('middle').toggleAttribute('data-beside', true);
    this.lists();
  }

  hide() {
    if (!this.area) return;
    this.area = '';
    this.frame.remove();
    this.frame = null;
    this.box.hidden = true;
    $('middle').removeAttribute('data-beside');
    this.closed();
  }

  /** After a change: the names of the areas, and whether this one is still there */
  lists() {
    if (!this.area) return;
    const areas = this.areas();
    if (!areas.some(({ code }) => code === this.area)) { this.hide(); return; }
    this.list.replaceChildren(...areas.map(({ code, title }) => element('option', title, { value: code, selected: code === this.area })));
  }
}
