// Listening: a list of sounds to choose from, or the sounds that a creature or a thing on the stage makes. Only one plays at a time.
import { PLAY } from './reading.js';
import { put } from './colored.js';

const ACROSS = 90;

let playing = null; // {audio, button, until, moved}
function stop() {
  if (!playing) return;
  playing.audio.pause();
  playing.button.setAttribute('aria-pressed', false);
  playing.moved?.(0);
  playing = null;
}

addEventListener('hearsall', stop);

/** Plays a file, or a part of it [from, to] in seconds. moved: hears how far it is, from 0 to 1 of the whole */
function play(button, file, { part, loop = false, moved } = {}) {
  const again = playing?.button === button;
  stop();
  if (again) return;
  dispatchEvent(new Event('hearsone')); // all of an area is quiet then, see earshot.js
  const audio = new Audio(file);
  audio.loop = loop && !part;
  playing = { audio, button, moved, until: part?.[1] ?? Infinity };
  button.setAttribute('aria-pressed', true);
  audio.addEventListener('ended', stop);
  audio.addEventListener('error', () => { if (playing?.audio === audio) stop(); });
  if (part) audio.currentTime = part[0];
  const mine = playing;
  const follow = () => {
    if (playing !== mine) return;
    if (audio.currentTime >= mine.until) { stop(); return; }
    moved?.(audio.currentTime / (audio.duration || 1));
    requestAnimationFrame(follow);
  };
  audio.play().then(follow, stop);
}

function element(kind, text, more = {}) {
  const made = Object.assign(document.createElement(kind), more);
  if (text !== undefined) put(made, text);
  return made;
}

/** The shape of a sound. It fills with gold as far as it was heard */
function drawn(sound) {
  const NS = 'http://www.w3.org/2000/svg';
  const picture = document.createElementNS(NS, 'svg');
  picture.setAttribute('viewBox', `0 0 ${ACROSS} 24`);
  picture.setAttribute('preserveAspectRatio', 'none');
  picture.setAttribute('class', 'wave');
  const line = sound.wave.map((high, n) => `M${n + 0.5} ${(12 - high * 11).toFixed(1)}V${(12 + high * 11 + 0.4).toFixed(1)}`).join('');
  const [all, heard] = ['all', 'heard'].map((name) => {
    const path = document.createElementNS(NS, 'path');
    path.setAttribute('class', name);
    path.setAttribute('d', line);
    picture.append(path);
    return path;
  });
  const moved = (far) => { heard.style.clipPath = `inset(0 ${100 - far * 100}% 0 0)`; };
  moved(0);
  all.setAttribute('aria-hidden', true);
  return { picture, moved };
}

/** The list. taken(name of the sound, its title, whether it is a whole voice) is called when somebody wants one */
export function list(place, sounds, taken) {
  stop();
  place.replaceChildren(...sounds.map((sound) => {
    const row = element('li');
    const { picture, moved } = drawn(sound);
    const button = element('button', undefined, { type: 'button', className: 'hear', title: 'Listen' });
    button.setAttribute('aria-label', `Listen to ${sound.name}`);
    button.innerHTML = PLAY;
    button.addEventListener('click', () => play(button, sound.file, { loop: sound.loop, moved }));
    picture.addEventListener('click', () => button.click());
    const told = element('div', undefined, { className: 'told' });
    told.append(element('strong', sound.name), element('span', [sound.from, sound.like].filter(Boolean).join(' · ')));
    const several = sound.variants ?? sound.parts ?? []; // files of their own, or parts of this one
    if (several.length > 1) {
      const parts = element('div', sound.variants ? 'Variants' : 'Parts', { className: 'parts' });
      several.forEach((piece, n) => {
        const one = element('button', String(n + 1), { type: 'button', title: 'Listen. With the button at the right you take the one you heard last' });
        one.addEventListener('click', () => {
          row.dataset.take = sound.variants ? piece[0] : `${sound.take}.${n + 1}`;
          for (const other of parts.children) other.setAttribute('aria-selected', other === one);
          take.textContent = `Take ${n + 1}`;
          play(one, sound.variants ? piece[1] : sound.file, sound.variants ? {} : { part: piece, moved });
        });
        parts.append(one);
      });
      told.append(parts);
    }
    if (sound.says?.length) { // a whole voice: what it says when it greets, fights or is hurt
      const says = element('div', 'Says', { className: 'parts says' });
      for (const [when, files] of sound.says) {
        let next = 0; // each click plays the next one of these
        const one = element('button', when, { type: 'button', title: files.length > 1 ? `Listen. Each click plays another one of ${files.length}` : 'Listen' });
        one.addEventListener('click', () => { play(one, files[next % files.length]); next += 1; });
        says.append(one);
      }
      told.append(says);
    }
    const take = element('button', 'Take it', { type: 'button', className: 'take' });
    take.addEventListener('click', () => {
      stop();
      for (const other of place.children) other.setAttribute('aria-selected', other === row);
      taken(row.dataset.take ?? sound.take, sound.name, Boolean(sound.says));
    });
    row.append(button, picture, told, take);
    return row;
  }));
}

/** A small picture of the list, for the row of what was shown */
export function cover(sounds) {
  const page = Object.assign(document.createElement('canvas'), { width: 640, height: 480 });
  const pen = page.getContext('2d');
  const back = pen.createLinearGradient(0, 0, 0, 480);
  back.addColorStop(0, '#5d6a82');
  back.addColorStop(1, '#262b38');
  pen.fillStyle = back;
  pen.fillRect(0, 0, 640, 480);
  const rows = sounds.slice(0, 3);
  rows.forEach(({ wave }, row) => {
    pen.fillStyle = row ? '#aeb6c8' : '#dcb767';
    const middle = (480 / (rows.length + 1)) * (row + 1);
    wave.forEach((high, n) => pen.fillRect(50 + n * 6, middle - high * 60, 3.6, high * 120 + 2));
  });
  return page;
}

/** Small buttons: what a creature or a thing sounds like. Each click plays the next of its sounds */
export function buttons(place, sounds) {
  stop();
  place.replaceChildren(...sounds.map(([name, files]) => {
    const button = element('button', name, { type: 'button', title: files.length > 1 ? `${files.length} sounds, one after the other` : 'Listen' });
    let next = 0;
    button.addEventListener('click', () => {
      const file = files[next % files.length];
      if (button.getAttribute('aria-pressed') !== 'true') next += 1;
      play(button, file);
    });
    return button;
  }));
}

export { play, stop };
