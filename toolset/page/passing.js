// Time that goes by while somebody plays, see play.js. A voyage takes minutes, so what scripts have put off for long comes by itself when it is due, whether somebody does anything or not. And a script can make
// the screen dark and bright again
const PATIENT = 600; // seconds. Where nobody has done anything for so long nothing more is asked for: they have gone to have tea
const DARK = 30; // seconds. In the game it stays dark for good if no script makes it bright again

export class Passing {
  constructor(play, box) {
    Object.assign(this, { play, idle: 0, due: null, veil: document.createElement('div') });
    this.veil.className = 'veil';
    box.before(this.veil);
  }

  /** What was asked for once its time had come happens at once in the picture, not after the same time once more */
  static since(said, [deed, ...more]) {
    if (more.length || deed?.[0] !== 'waits') return said;
    const less = (seconds) => Math.max(0, Math.round((seconds - deed[1]) * 100) / 100), those = (rows = []) => rows.map(([seconds, ...rest]) => [less(seconds), ...rest]);
    return { ...said, lines: those(said.lines), changes: those(said.changes), sounds: those(said.sounds), veils: those(said.veils), lasted: less(said.lasted ?? 0),
      went: said.went === null || said.went === undefined ? said.went : less(said.went), came: said.came?.map((one) => ({ ...one, since: less(one.since) })) };
  }

  /** They have done something themselves */
  does() { this.idle = 0; }

  /** more: in so many seconds the next thing comes, or undefined. lasted: how long it takes to show what there is now */
  goesOn({ more, lasted = 0 }) {
    if (this.due) { clearTimeout(this.due.timer); this.play.wait.delete(this.due); this.due = null; }
    if (more === undefined || this.idle > PATIENT) return;
    const long = Math.max(0.2, lasted + more);
    this.due = this.play.later(long, () => { this.due = null; this.idle += long; this.play.deed('waits', Math.max(0.1, more)); });
  }

  /** rows: [[in how many seconds, whether it gets dark, how long that takes]] */
  shows(rows = []) {
    for (const [seconds, dark, long] of rows) this.play.later(seconds, () => this.turns(dark, long));
  }

  turns(dark, long = 0) {
    if (this.dark) { clearTimeout(this.dark.timer); this.play.wait.delete(this.dark); this.dark = null; }
    this.light = !dark && this.play.travels ? long : null; // where they are going isn't there yet: a slow computer still draws it, and they would see for a moment where they come from
    if (this.light !== null) return;
    this.veil.style.transitionDuration = `${long}s`;
    this.veil.classList.toggle('on', dark);
    if (dark) this.dark = this.play.later(DARK, () => { this.dark = null; this.turns(false, 1); this.play.says('In the game the screen stays dark here, for no script makes it bright again', 'wrong'); });
  }

  /** The area to which they went stands around them */
  arrived() { if (typeof this.light === 'number') this.turns(false, this.light); }

  over() { this.veil.remove(); }
}
