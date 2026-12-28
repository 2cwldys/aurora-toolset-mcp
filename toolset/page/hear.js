// What one can listen to before taking it: a small button that plays how somebody, a thing, a piece of music or a sound is heard. One at a time, and a second click ends it
import { element, notice, read } from './small.js';

const KEYS = /^(?:blueprint:\w+\.(?:uts|utc|utp)|thing:\w+\/(?:sound|creature|placeable)\/\d+)$/;
const TABLES = new Set(['soundset', 'ambientmusic', 'ambientsound']);
let player = null;
let at = null; // the button whose sound is played
let round = 0;

export const sounds = (key) => KEYS.test(key);
export const heardIn = (table) => TABLES.has(table);

export function quiet() {
  round += 1;
  player?.pause();
  player = null;
  at?.setAttribute('aria-pressed', 'false');
  at?.classList.remove('waits');
  at = null;
}

addEventListener('hearsall', quiet);

/** Plays these files one after the other */
function play(files, button, its) {
  const [file, ...more] = files;
  const mine = new Audio(file);
  player = mine;
  const next = () => { if (its !== round) return; if (more.length) play(more, button, its); else quiet(); };
  mine.addEventListener('ended', next);
  mine.addEventListener('error', next);
  mine.play().catch((err) => { if (its === round && err.name !== 'AbortError') { quiet(); notice('This computer plays no sound here.', { bad: true }); } });
}

/** files: () -> a promise of what is to be played, in this order */
function button(words, title, files) {
  const one = element('button', words, { type: 'button', title, className: 'hear' });
  one.setAttribute('aria-pressed', 'false');
  if (!words) one.setAttribute('aria-label', title);
  one.addEventListener('click', async (event) => {
    event.stopPropagation();
    if (at === one) { quiet(); return; }
    quiet();
    dispatchEvent(new Event('hearsone')); // all of the area is quiet then, see view/earshot.js
    const its = round;
    at = one;
    one.setAttribute('aria-pressed', 'true');
    one.classList.add('waits');
    try {
      const those = await files();
      if (its !== round) return;
      one.classList.remove('waits');
      if (those.length) play(those, one, its);
      else { quiet(); notice('There is nothing to hear.'); }
    } catch (err) { if (its === round) { quiet(); notice(err.message, { bad: true }); } }
  });
  return one;
}

const asked = (key) => read('heard', key).then(({ sounds: all }) => all);

const FIRST = ['Hello', 'Selected', 'Battle cry', 'Hurt']; // so one knows a voice best
const place = ([what]) => (FIRST.includes(what) ? FIRST.indexOf(what) : FIRST.length);

/** For a row of a list: the first of each kind, three at most */
export const hearing = (key, name) => button('', `Hear ${name}`, async () => (await asked(key)).sort((one, other) => place(one) - place(other)).slice(0, 3).map(([, files]) => files[0]));

/** For what is chosen: all kinds of sounds that it has, each with a button of its own. An empty box if it has none */
export function voices(key) {
  const box = element('div', undefined, { className: 'voices', hidden: true });
  asked(key).then((all) => {
    if (!all.length) return;
    box.append(element('span', 'Hear it'), ...all.map(([what, files]) => { let n = -1; return button(what, `${what}${files.length > 1 ? `: ${files.length} sounds, another one with each click` : ''}`, async () => { n = (n + 1) % files.length; return [files[n]]; }); }));
    box.hidden = false;
  }).catch(() => {});
  return box;
}
