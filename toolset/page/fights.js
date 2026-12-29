// A fight in the picture while somebody plays. How it ends, and what the scripts do, the engine has said already (libraries/gamescripts/fought.py): here both strike, and whoever has lost falls. What stands in an
// area has only the few movements that it needs there, so whoever is attacked gets a body with those of a fight, and that one lies there afterwards
import { Model } from '../view/model.js';
import { thingsOf } from './small.js';

const STRIKES = /^(ca1|nw|1h|2h|2w|pl)(slashl|slashr|stab)$|^(bowshot|xbowshot|throwr)$/, WAITS = /^(c|nw|1h|2h|2w|pl)readyr$|^x?bowrdy$/, HIT = /^(cdamagel|damages)$/;
const RESTS = /^c?pause1$/, FALLS = /^(c?kdbckdie|die)$/, LIES = /^(cdead|deadbck|dead)$/;
const BLOWS = [[0.05, true], [0.75, false], [1.45, true]]; // after so many seconds you strike, or they do
const LANDS = 0.35; // a blow reaches the other one so much later
const FADES = 5; // so long whoever has nothing left to take is seen lying there

const named = (model, which, n = 0) => { const all = model.moves.filter(({ name }) => which.test(name)); return all[n % all.length]?.name; };

export class Fights {
  constructor(play) {
    Object.assign(this, { play, bodies: new Map() });
  }

  /** The area is drawn anew, or it is another one. Whoever stands there by now has nothing of the bodies from before */
  anew() {
    const { came } = this.play;
    this.bodies.clear();
    if (this.goes && !this.play.down && this.goes.won !== false) this.play.rests(); // the other one lies there already
    this.goes = null;
    for (const [key, model] of came) if (model.stood) { model.gone(); came.delete(key); }
  }

  /** As soon as one comes near them, so that nobody waits for it later */
  fetches(key) {
    if (!/^\w+\/creature\/\d+$/.test(key)) return Promise.resolve(null); // a script has made them, and then they can do all of it
    if (!this.bodies.has(key)) this.bodies.set(key, thingsOf(`fights:${key}`).then(([one]) => one && Model.of(one.model)).catch(() => null)); // without it they stand there, and the fight counts all the same
    return this.bodies.get(key);
  }

  /** The one who fights in the place of whoever stood there, or who stood there if there is no such body */
  async takes(key) {
    const { play } = this, { id } = play, old = play.came.get(key) ?? play.modelOf(key);
    if (!old || old.stood || play.came.has(key)) return old;
    const body = await this.fetches(key);
    if (!play.on || play.id !== id) return null; // another game has begun meanwhile
    if (!body || play.modelOf(key) !== old || play.came.has(key)) return play.came.get(key) ?? play.modelOf(key);
    body.root.position.copy(old.root.position);
    body.root.rotation.y = old.root.rotation.y;
    Object.assign(body, { name: old.about.name, kind: 'creature', about: old.about, stood: old });
    old.root.visible = false;
    old.root.userData.gone = true;
    play.came.set(key, body);
    play.middle.world.scene.add(body.root);
    const waits = named(body, WAITS);
    if (waits) body.play(waits);
    return body;
  }

  /** They are as they were before the fight, where they are by now */
  leaves(key) {
    const { came } = this.play, body = came.get(key);
    if (!body?.stood || body.dead) return;
    body.gone();
    came.delete(key);
    this.bodies.delete(key);
    const { stood } = body, went = Math.hypot(body.root.position.x - stood.root.position.x, body.root.position.z - stood.root.position.z);
    stood.root.visible = true;
    delete stood.root.userData.gone;
    if (went > 0.3) { // whoever has run here doesn't sit in the air
      stood.root.position.copy(body.root.position);
      stood.root.rotation.set(0, body.root.rotation.y, 0);
      stood.root.updateMatrixWorld(true);
      const rests = named(stood, RESTS), walks = this.play.rounds.all.get(key.slice(key.indexOf('/') + 1));
      if (rests) stood.play(rests);
      if (walks) walks.does = '';
    }
    const what = this.play.now?.things?.[key];
    if (what) this.play.become(key, what, true); // a script has led them away, or they are gone
  }

  /** A script brings them back to life */
  rises(key) {
    const body = this.play.came.get(key);
    if (!body?.dead) return;
    Object.assign(body, { dead: false, fights: false, empty: undefined });
    body.root.visible = true;
    delete body.root.userData.gone;
    const waits = named(body, WAITS) ?? named(body, RESTS);
    if (waits) body.play(waits);
  }

  async shows({ key, won, at, over }) {
    const { play } = this, { id } = play, you = play.body, began = performance.now(), goes = { won };
    this.goes = goes;
    play.acts = true;
    const they = key ? await this.takes(key) : null;
    if (!play.on || play.id !== id) return;
    const late = (performance.now() - began) / 1000, later = (seconds, run) => play.later(Math.max(0, seconds - late), () => { if (this.goes === goes || won === false) run(); });
    if (!they) { this.ends({ won, at, over, later }); return; } // a trap, or there is no picture of them
    const turns = () => they.root.rotation.set(0, Math.atan2(play.at[1] + they.root.position.z, play.at[0] - they.root.position.x) - Math.PI / 2, 0);
    if (key.includes('/creature/') || they.kind === 'creature') turns();
    they.fights = true;
    BLOWS.forEach(([seconds, mine], n) => {
      const [who, other] = mine ? [you, they] : [they, you], blow = named(who, STRIKES, n), hurt = named(other, HIT);
      if (blow && seconds < at) later(seconds, () => who.play(blow, true));
      if (hurt && seconds + LANDS < at) later(seconds + LANDS, () => { if (other.now?.clip.name !== named(other, STRIKES, n + 1)) other.play(hurt, true); });
    });
    this.ends({ won, at, over, later });
    later(at, () => {
      they.fights = Boolean(won); // whoever is dead by now is nobody whom one talks to
      if (won === null) this.leaves(key);
      if (won === false) { const waits = named(they, WAITS); if (waits) they.play(waits); }
    });
    if (won === false) later(over, () => this.leaves(key));
  }

  /** What becomes of the player: they go on, or lie there for a while */
  ends({ won, at, over, later }) {
    const { play } = this, you = play.body;
    later(at, () => { if (won === false) { play.down = true; const falls = named(you, FALLS); if (falls) you.play(falls, true); } else play.rests(); });
    if (won === false) later(over, () => { play.down = false; play.rests(); });
  }

  /** Somebody or something is dead. still: it was before, and nobody sees it fall */
  async falls(key, still) {
    const { play } = this, { id } = play, body = await this.takes(key);
    if (!body || body.dead || !play.on || play.id !== id) return;
    if (play.now?.things?.[key]?.dead === false) return; // and was raised while it was fetched
    body.dead = true;
    const falls = named(body, FALLS), lies = named(body, LIES), seconds = body.moves.find(({ name }) => name === falls)?.duration ?? 0;
    if (still || !falls) { if (lies ?? falls) { body.play(lies ?? falls, true); body.update(60); } } else {
      body.play(falls, true);
      if (lies) play.later(seconds, () => body.play(lies, true));
    }
    if (still || !(lies ?? falls)) this.fades(key, body); else play.later(seconds + FADES, () => this.fades(key, body));
  }

  /** Whoever has something left, or whose body stays because a script says so, lies there */
  fades(key, body = this.play.came.get(key)) {
    const { now } = this.play;
    if (!body?.dead || now?.left?.includes(key) || now?.things?.[key]?.stays) return;
    body.root.visible = false;
    body.root.userData.gone = true;
  }

  /** The last thing was taken */
  looks() {
    for (const [key, body] of this.play.came) if (body.dead && body.empty === undefined && !this.play.now?.left?.includes(key)) { body.empty = true; this.play.later(FADES, () => this.fades(key, body)); }
  }
}
