// On a screen as narrow as a phone one part of the window fills it: the tree, the picture or the settings, and the bar below changes between them. How that looks is in narrow.css.
// Here is what a finger needs besides: where one goes by itself, buttons for what the keys do, and two fingers that turn the picture while one of them puts, moves or paints. A wider window has nothing of it
import { TOUCH } from 'three';
import { BESIDE } from './beside.js';
import { $, element, notice, quieten, several, still } from './small.js';

export const small = BESIDE ? { matches: false, addEventListener() {} } : matchMedia('(max-width: 760px)'); // the same number as in narrow.css. The frame of a second area is narrow, too, and no phone
const MAP = { touches: { ONE: TOUCH.PAN, TWO: TOUCH.DOLLY_ROTATE }, screenSpacePanning: false }; // one finger goes over the ground, as on any map
const THING = { touches: { ONE: TOUCH.ROTATE, TWO: TOUCH.DOLLY_PAN }, screenSpacePanning: true }; // what the camera has anyway

/** What the line at the picture says of the mouse and the keys, for somebody who has neither: the keys are buttons below it */
export const forFingers = (words) => words.split(/(?<=\.) /).filter((one) => !/\[[,.]\]|\[Backspace\]|\bEsc\b|\bShift\b/.test(one)).concat(/right button/.test(words) && !/\[,\]/.test(words) ? 'Two fingers turn the picture.' : [])
  .join(' ').replace(/\bClick\b/g, 'Tap').replace(/\bclick\b/g, 'tap').replace(/\[Enter\]/g, '"Done"');

export class Narrow {
  /** away(): what lies over the three parts goes */
  constructor(away) {
    Object.assign(this, { fingers: new Map(), many: false, spot: null, needs: {} });
    for (const button of $('parts').children) button.addEventListener('click', () => { away(); quieten(); this.to(button.dataset.part); });
    $('notice').addEventListener('click', () => { if (small.matches) quieten(); }); // here it lies over buttons, and some messages stay for a quarter of a minute
    $('check').addEventListener('click', () => this.to('middle')); // what it finds stands below the picture
    const names = () => { // :scope, for body has a data-part of its own, and all three are in it
      for (const [part, of] of [['left', '#module b'], ['middle', '#title'], ['right', '#right h2']]) $('parts').querySelector(`:scope > [data-part=${part}] i`).textContent = document.querySelector(of)?.textContent ?? '';
    };
    for (const id of ['module', 'over', 'right']) new MutationObserver(names).observe($(id), { childList: true, characterData: true, subtree: true });
    this.to('middle');
  }

  /** part: left, middle or right */
  to(part) {
    document.body.dataset.part = part;
    for (const button of $('parts').children) button.setAttribute('aria-current', button.dataset.part === part);
  }

  /** From now on there is a picture, and hands in it */
  holds(hands, middle, tree) {
    Object.assign(this, { hands, middle });
    $('tree').addEventListener('click', (event) => { // the arrow only opens, for whoever chooses an area is led to it and would have to come back for what stands in it
      const one = small.matches && event.target.closest('svg.fold') && tree.shown.find(({ key }) => key === event.target.closest('.row').dataset.key);
      if (!one || tree.words) return;
      event.stopPropagation();
      tree.fold(one, !tree.open.has(one.key));
    }, true);
    const key = (name) => () => hands.key({ key: name });
    for (const [name, words, run] of [['put', 'Put it here', () => this.put()], ['left', 'Turn left', () => this.turn(',')], ['right', 'Turn right', () => this.turn('.')], ['done', 'Done', key('Enter')],
      ['back', 'Take one back', () => { hands.key({ key: 'Backspace' }); this.measures(); }], ['whole', 'All between', () => { hands.whole = !hands.whole; this.row(); }], ['stop', 'Stop', () => hands.free()]]) {
      const button = element('button', words, { type: 'button' });
      button.dataset.does = name;
      button.addEventListener('click', run);
      $('fingers').append(button);
    }
    for (const place of ['left', 'tools']) {
      const button = element('button', 'Pick several', { type: 'button', className: 'several' });
      button.addEventListener('click', () => this.several(!several.on));
      $(place).prepend(button);
    }
    this.several(false);
    const { hints } = hands;
    let last = null;
    hands.hints = (words) => {
      if (last !== hands.held) { last = hands.held; hands.whole = false; this.forget(); } // something else waits for a tap of its own
      this.needs = { turn: words.includes('[,]'), done: words.includes('[Enter]'), whole: words.includes('Shift') }; // the buttons are those of the keys that it names
      hints.call(hands, small.matches ? forFingers(words) : words);
      this.row();
    };
    const { says } = hands;
    hands.says = (event, words) => { if (small.matches && hands.ruler.on) this.measures(); else if (small.matches && hands.scatter.on) this.says(words); else says.call(hands, event, words); }; // at the finger one couldn't read it
    const { news } = hands.ground;
    hands.ground.news = (words) => { news(words); this.says(words); };
    new MutationObserver(() => {
      if (document.documentElement.dataset.held) { this.several(false); this.to('middle'); return; } // what one has taken in the palette or copied in the settings goes into the picture
      hands.whole = false;
      this.forget();
    }).observe(document.documentElement, { attributeFilter: ['data-held'] });
    small.addEventListener('change', () => { if (!small.matches) { Object.assign(middle.world.controls, THING); this.several(false); } });
    this.touched();
  }

  /** What Ctrl is for a mouse: as long as it is on, each tap adds one thing to those that are chosen, or takes it out again */
  several(on) {
    several.on = on;
    for (const one of document.querySelectorAll('.several')) one.setAttribute('aria-pressed', on);
  }

  // ---- the buttons for what is in the hand -------------------------------------------------
  /** Whether a tap only shows it there, and "Put it here" puts it: nothing hangs at a finger beforehand, and it can be turned first. A corner, a brush and a way that is measured are done with the tap itself */
  waits() {
    const { held, corners, ruler } = this.hands;
    return Boolean(held) && !corners.one && !ruler.on && (held.kind !== 'ground' || held.do === 'building');
  }

  row() {
    const { needs, hands } = this;
    const shown = { put: this.waits(), left: needs.turn, right: needs.turn, done: needs.done, back: needs.done || hands.ruler.on, whole: needs.whole, stop: true };
    for (const button of $('fingers').querySelectorAll('button')) button.hidden = !shown[button.dataset.does];
    const [put, whole] = ['put', 'whole'].map((name) => $('fingers').querySelector(`[data-does=${name}]`));
    put.disabled = !this.spot;
    whole.setAttribute('aria-pressed', Boolean(hands.whole));
    whole.textContent = hands.held?.kind === 'ground' ? 'All between' : 'Many'; // what Shift is for a mouse: from here to there, or one beside the other along the way of the finger
  }

  says(words) {
    $('there').textContent = words;
    $('there').hidden = !words;
  }

  /** How long the way is up to the last tap. With a mouse the last piece of it goes to where the mouse is */
  measures() {
    const { ruler } = this.hands, last = ruler.points.at(-1);
    if (ruler.on) this.says(last ? ruler.words.call({ points: ruler.points.slice(0, -1) }, last) : '');
  }

  /** A tap: there it would stand */
  show({ clientX, clientY }) {
    const { hands } = this;
    const there = { clientX, clientY, buttons: 0, shiftKey: false, target: $('view'), stopPropagation() {} };
    hands.over(there);
    this.spot = hands.held.kind === 'ground' ? hands.land(there) : hands.at;
    this.says($('name').hidden ? 'There is no ground' : $('name').textContent);
    $('name').hidden = true; // it stands beside a mouse, and here the finger would lie on it
    this.row();
  }

  turn(key) {
    const { hands } = this;
    hands.key({ key });
    if (this.spot && hands.held?.kind === 'ground') this.says(hands.ground.over(this.spot)); // turned it has another middle
  }

  put() {
    const { hands, spot } = this;
    this.forget(); // the next one waits for the next tap
    if (hands.held.kind === 'ground') hands.ground.begin(spot);
    const work = hands.held.kind === 'ground' ? hands.painted() : hands.put(spot);
    hands.ground.at = null;
    work.catch((err) => notice(err.message, { bad: true }));
  }

  forget() {
    this.spot = this.hands.at = null;
    this.hands.ghost.visible = false;
    this.says('');
    this.row();
  }

  // ---- fingers -----------------------------------------------------------------------------
  /** All of it is heard before hands.js and the camera hear it. What one finger does goes on to them. As soon as there is a second one it is no longer that: both turn the picture, and nothing is put, moved or
      chosen until all are gone. The camera is told by its own functions then, for whatever goes on from here would reach the others, too */
  touched() {
    const { hands, middle, fingers } = this, { controls } = middle.world;
    const on = (type, run) => addEventListener(type, (event) => { if (small.matches && event.pointerType === 'touch') run(event); }, true);
    /** What the first finger has begun isn't done -> whether there was something */
    const undone = () => (hands.drag || hands.ground.first || hands.scatter.on) && hands.key({ key: 'Escape' });
    on('pointerdown', (event) => {
      if (!event.target.closest('#view, #signs')) return;
      const [first] = fingers.values();
      fingers.set(event.pointerId, { at: [event.clientX, event.clientY], last: event });
      if (!first) Object.assign(controls, middle.key.startsWith('area:') ? MAP : THING);
      if (first && !this.many && undone()) controls._onPointerDown(first.last); // it was no finger of the camera until now
      if (first) this.many = true;
      if (!first && !(this.waits() && hands.held.kind === 'ground')) return; // a building isn't painted: one finger goes over the ground with it
      event.stopPropagation();
      controls._onPointerDown(event);
    });
    on('pointermove', (event) => { if (fingers.has(event.pointerId)) fingers.get(event.pointerId).last = event; });
    on('pointerup', (event) => {
      const one = fingers.get(event.pointerId), { many } = this;
      if (!one) return;
      fingers.delete(event.pointerId);
      if (!fingers.size) this.many = false;
      if (!many && !this.waits()) return;
      const strewn = hands.scatter.on && !many;
      if (strewn && !still(event, one.at)) { this.forget(); return; } // many of them lie along its way by now
      event.stopPropagation();
      if (strewn) undone(); else controls._onPointerUp(event); // it was only a tap, and shows one as without the button
      if (!many && still(event, one.at)) this.show(event);
    });
    on('pointercancel', (event) => { // the phone itself has taken the finger, for a call or its own bar
      if (!fingers.delete(event.pointerId)) return;
      if (!fingers.size) this.many = false;
      undone();
    });
    on('contextmenu', (event) => { // a finger that stays: with a mouse that is the right button, and would put away what is in the hand
      if (!event.target.closest('#view, #signs')) return;
      event.preventDefault();
      event.stopPropagation();
    });
  }
}
