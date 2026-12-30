// How large letters, buttons and lists are drawn: by themselves as large as the window allows, and more or less if somebody wants so. The picture of the area stays out of it (#stage in look.css),
// so each click in it stays where it is, and it is as sharp as before
import { BESIDE } from './beside.js';

export const LETTERS = { 'as the window allows': 1, smaller: 0.85, larger: 1.15, 'much larger': 1.35 }; // the choices of "letters" in aurora_mcp/settings.py
const MADE_FOR = [1600, 850]; // this many pixels show all of it well
const LEAST = 1180; // so wide it stays for whoever draws it: with less the buttons above wouldn't stand in one row any more
const NARROW = 760; // as in narrow.css

/** What all of it is multiplied with in a window that is so wide and high. It grows more slowly than the window, so a large screen shows more, too */
export function fits(wide, high, by = 1) {
  if (wide <= NARROW) return 1;
  const grows = 1 + Math.max(0, Math.min(wide / MADE_FOR[0], high / MADE_FOR[1]) - 1) * 0.8;
  return Math.round(Math.max(0.8, Math.min(2.4, wide / LEAST, grows * by)) * 20) / 20;
}

let chosen = Object.keys(LETTERS)[0];
/** A length on the screen, such as where the mouse is, as the parts around the picture count it */
export const scaled = (length) => length / (document.documentElement.currentCSSZoom ?? 1);

export function draws() {
  const { style } = document.documentElement, size = BESIDE ? 1 : fits(innerWidth, innerHeight, LETTERS[chosen]); // a second area is a frame, and grows with what is around it
  document.documentElement.toggleAttribute('data-tight', innerWidth / size < 1440); // above is no room for all the words then
  if (style.getPropertyValue('--size') === String(size)) return;
  style.setProperty('--size', size);
  dispatchEvent(new Event('sized'));
}

/** letters: one of LETTERS. Anything else counts as the first of them */
export function sized(letters) {
  chosen = letters in LETTERS ? letters : Object.keys(LETTERS)[0];
  draws();
}

export const letters = () => chosen;

let told = 0;
addEventListener('resize', () => {
  draws();
  clearTimeout(told);
  if (!BESIDE && document.documentElement.dataset.far !== 'yes') told = setTimeout(() => fetch('sized', { method: 'POST', body: JSON.stringify({ wide: outerWidth, high: outerHeight, large: outerWidth >= screen.availWidth && outerHeight >= screen.availHeight }) }).catch(() => {}), 700); // the next time it opens so, see window.mjs
});
draws();
