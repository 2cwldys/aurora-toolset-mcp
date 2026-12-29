// Somebody plays the hall and fights: they attack one rat, search what is left of it and take it. Then they want to know what happens if they lose, and the other rat defeats them: they lie there, and wake up at the
// temple. When the game is over, both stand where they were put. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, begin, mouse } = atHand({ call, run, shot }, 'with_play_fights');
  const opens = (name) => run(`document.querySelector('#game [data-opens=${name}]').click()`);
  /** What the list of all around says of the rats */
  const rats = async () => { await opens('around'); const all = await run("return [...document.querySelectorAll('#game .opened button')].map((one) => one.dataset.said).filter((one) => one.includes('rat'))"); await opens('around'); return all; };
  const does = async (words) => { await opens('around'); await run(`[...document.querySelectorAll('#game .opened button')].find((one) => one.dataset.said === '${words}').click()`); };
  const told = () => run("return document.querySelector('#game .happened').innerText.split('\\n')");
  const says = (words) => until(`document.querySelector('#game .happened')?.innerText.includes('${words}')`);
  const at = () => run("return $('game').dataset.at.split(' ').map(Number)");
  const out = {};

  await begin(process.argv[5]);
  await run("$('plays').click()");
  await until("document.querySelector('#game header .gold')");
  const till = Date.now() + 60000;
  do { out.first = await rats(); } while (!out.first.every((one) => one.startsWith('Attack')) && Date.now() < till); // the engine says a moment later who is an enemy
  await does('Attack Gray rat');
  await says('You attack Gray rat');
  out.fighting = await rats();
  await says('Gray rat is dead');
  out.dead = await rats();
  await shot('with_play_fights');
  // with a click on it in the picture, for it is none of those that stood there from the beginning
  await run("import(new URL('view/world.js', document.baseURI)).then(({ World }) => { const { upward } = World.prototype; World.prototype.upward = function (...all) { window.drawnWorld = this; return upward.apply(this, all); }; })");
  await until('window.drawnWorld');
  await until("$('game').querySelector('.uses').textContent.includes('Search Gray rat')"); // they stand, and so does the picture
  const spot = await run(`
    const shown = window.drawnWorld, { width, height, x, y } = $('view').getBoundingClientRect(), near = [];
    for (const root of shown.scene.children.filter(({ position }) => Math.hypot(position.x - 25, position.z + 20) < 0.3)) {
      for (let east = -1.5; east <= 1.5; east += 0.25) for (let north = -1.5; north <= 1.5; north += 0.25) {
        const at = root.position.clone(); at.x += east; at.z += north; at.y += 0.15; at.project(shown.camera);
        if (shown.under(at.x, at.y, [root])?.other === root) near.push([x + (at.x + 1) / 2 * width, y + (1 - at.y) / 2 * height]);
      }
    }
    return near[Math.floor(near.length / 2)] ?? null;`);
  out.spot = Boolean(spot);
  for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await mouse(type, spot);
  await until("document.querySelector('#game .holds .answers button')");
  out.holds = await run("return document.querySelector('#game .holds .answers').innerText.split('\\n')");
  await run("document.querySelector('#game .holds .answers button').click()");
  await until("document.querySelector('#game [data-opens=bag]').textContent.includes('(1)')");
  await run("[...document.querySelectorAll('#game .holds button')].at(-1).click()");
  await until("!document.querySelector('#game .holds')");
  out.empty = await rats();

  await opens('behind');
  await run("const row = [...document.querySelectorAll('#game .opened label')].find((one) => one.innerText.includes('win your fights')); (row.querySelector('input') ?? row.parentElement.querySelector('input')).click()");
  await run("document.querySelector('#game .opened') && document.querySelector('#game [data-opens=behind]').click()");
  const before = await at();
  await does('Attack Old rat');
  await says('Old rat defeats you');
  out.lies = await at();
  await run("document.querySelector('#game .uses').hidden || document.querySelector('#game .uses').click()");
  await says('You are alive again');
  await until(`$('game').dataset.at !== '${out.lies.join(' ')}'`);
  Object.assign(out, { wakes: await at(), before, last: (await told()).slice(-3), again: await rats() });
  await shot('with_play_fights_lost');
  await run("$('plays').click()");
  await until("$('plays').textContent === 'Play' && $('game').hidden");
  return out;
});
