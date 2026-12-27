// A plan of places, each with the picture of what lies there, such as what somebody has on, laid out as in the game. Python says what lies where and what there is to tell of it (scenes.PLANS).
// In a wide window they stand around the figure with their names, else the plan is small beside it: look.css decides. A click tells it at once, and the stage shows that thing alone. The plan stays meanwhile, and leads back.
import { put } from './colored.js';

function element(kind, text, more = {}) {
  const made = Object.assign(document.createElement(kind), more);
  if (text !== undefined) put(made, text);
  return made;
}

export class Plan {
  /** place: its section of the page, around: the layer over the stage. look(key): asks for one thing alone, back(id, key): shows the whole again */
  constructor(place, around, look, back) {
    Object.assign(this, { place, around, look, back, of: null, from: '', at: -1, alone: false });
  }

  /** scene: what the page shows now, key: its row in the list. The plan stays for one thing that lies in it */
  show(scene, key) {
    const inside = this.of?.plan.places.some((one) => one.key && one.key === key);
    if (scene.plan) {
      if (scene.id !== this.of?.id) this.at = -1;
      [this.of, this.from] = [scene, key];
    } else if (!inside) this.of = null;
    this.alone = Boolean(this.of) && this.of.id !== scene.id;
    this.draw();
  }

  /** One place as a button. spot: where it lies, as styles */
  button(one, n, spot) {
    const words = `${one.name}: ${one.what ?? 'nothing'}`;
    const [button, look] = [element('button', undefined, { type: 'button', title: words, className: one.what ? '' : 'empty' }), element('span')];
    button.setAttribute('aria-label', words);
    button.setAttribute('aria-pressed', n === this.at);
    Object.entries(spot).forEach(([name, value]) => button.style.setProperty(name, value));
    if (one.picture) look.append(element('img', undefined, { src: one.picture, alt: '' }));
    button.append(look, element('small', one.what ?? one.name));
    button.addEventListener('click', () => this.choose(n));
    return button;
  }

  draw() {
    const stands = Boolean(this.of?.plan.places.every((one) => one.beside));
    [this.place.hidden, this.around.hidden] = [!this.of, !stands];
    this.place.classList.toggle('stands', stands);
    if (!this.of) return;
    const { title, wide, high, places } = this.of.plan;
    const [had, chosen] = [[this.place, this.around].find((one) => one.contains(document.activeElement)), places[this.at]];
    const grid = element('div', undefined, { className: 'grid' });
    grid.style.aspectRatio = `${wide} / ${high}`;
    grid.append(...places.map((one, n) => {
      const [x, y, w, h] = one.at;
      return this.button(one, n, { left: `${x / wide * 100}%`, top: `${y / high * 100}%`, width: `calc(${w / wide * 100}% - 2px)`, height: `calc(${h / high * 100}% - 2px)` });
    }));
    const rows = Math.max(...places.map((one) => (one.beside?.[1] ?? 0) + 1));
    this.around.style.setProperty('--rows', rows);
    this.around.replaceChildren(...stands ? places.map((one, n) => this.button(one, n, { '--side': one.beside[0], '--n': one.beside[1] })) : []);
    const told = element('div', undefined, { className: 'told' });
    told.setAttribute('aria-live', 'polite');
    if (chosen) told.append(element('strong', chosen.what ?? chosen.name), ...chosen.told.map((words) => element('p', words)));
    else told.append(element('p', 'Click on a place to see what lies there.'));
    if (this.alone) {
      const button = element('button', `Back to ${this.of.title}`, { type: 'button', className: 'whole' });
      button.addEventListener('click', () => { this.at = -1; this.back(this.of.id, this.from); });
      told.append(button);
    }
    this.place.replaceChildren(element('h2', title), grid, told);
    const all = had === this.around ? this.around : grid;
    if (had) (all.children[this.at] ?? all.firstChild)?.focus();
  }

  choose(n) {
    this.at = n;
    this.draw();
    const { key } = this.of.plan.places[n];
    if (key) this.look(key);
    else if (this.alone) this.back(this.of.id, this.from); // nothing lies there: the whole is what there is to see
  }
}
