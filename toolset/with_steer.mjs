// The camera with keys alone: where the signs in the picture go while a key is held. Then only the picture, and all of it again. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, begin } = atHand({ call, run }, 'with_steer');
  const out = {};
  await begin(process.argv[5]);
  await until("document.querySelectorAll('#signs > *').length > 2 && !document.documentElement.hasAttribute('data-flies')");
  /** Where they are once the picture is still, for it comes to rest softly. null for one that is out of the picture: it is hidden, and would count as one in the corner at 0, 0 */
  const signs = async () => {
    const seen = () => run("return [...document.querySelectorAll('#signs > *')].map((one) => { const { left, top } = one.getBoundingClientRect(); return one.checkVisibility() ? [left, top] : null; })");
    for (let before = await seen(), n = 0; ; n += 1) {
      const many = await run("return $('view').pictures");
      await until(`$('view').pictures > ${many + 1}`); // a slow picture lets the page rest for as long, and the same place twice within that time means nothing
      const now = await seen();
      if (JSON.stringify(now) === JSON.stringify(before) || n > 80) return now;
      before = now;
    }
  };
  const key = (type, code, letter, more = {}) => call('Input.dispatchKeyEvent', { type, code, key: letter, ...more });
  const middle = (all) => [0, 1].map((n) => all.reduce((sum, one) => sum + one[n], 0) / all.length);
  const tall = (all) => Math.max(...all.map(([, y]) => y)) - Math.min(...all.map(([, y]) => y));
  const wide = (all) => Math.max(...all.map(([x]) => x)) - Math.min(...all.map(([x]) => x));
  const held = async (code, letter, more) => {
    const before = await signs();
    // the page itself lets go of it after so many pictures: on a busy computer the word to let go came seconds later, and the camera was far behind all that is measured here
    await run("addEventListener('keydown', ({ code }) => { const began = performance.now(), had = $('view').pictures; window.held = true; const next = () => { if ($('view').pictures < had + 3 || performance.now() - began < 350) requestAnimationFrame(next); else { dispatchEvent(new KeyboardEvent('keyup', { code })); window.held = false; } }; requestAnimationFrame(next); }, { once: true, capture: true })");
    await key('keyDown', code, letter, more);
    await until("!document.documentElement.hasAttribute('data-flies')");
    await until('!window.held');
    await key('keyUp', code, letter);
    const after = await signs();
    const both = before.flatMap((one, n) => (one && after[n] ? [[one, after[n]]] : [])), [was, is] = [0, 1].map((n) => both.map((pair) => pair[n]));
    if (!both.length) (out.lost ??= []).push([letter, before, after, await run("const { clientWidth, clientHeight, pictures } = $('view'); return [clientWidth, clientHeight, pictures, $('read').hidden, $('signs').innerHTML.slice(0, 600), { ...document.documentElement.dataset }]")]);
    const [from, to] = [middle(was), middle(is)];
    return [Math.round(to[0] - from[0]), Math.round(to[1] - from[1]), Number((wide(is) / wide(was)).toFixed(2)), Number((tall(is) / tall(was)).toFixed(2))];
  };
  await run("$('view').focus()");
  for (const [code, letter] of [['KeyW', 'w'], ['KeyS', 's'], ['KeyD', 'd'], ['KeyA', 'a'], ['ArrowRight', 'ArrowRight'], ['ArrowLeft', 'ArrowLeft'], ['Slash', '-'], ['BracketRight', '+'], ['PageUp', 'PageUp'], ['PageDown', 'PageDown'], ['KeyE', 'e'], ['KeyQ', 'q']]) out[letter] = await held(code, letter);
  out.ctrl = await held('KeyS', 's', { modifiers: 2 });
  await run("$('search').focus()");
  out.typed = await held('KeyW', 'w');

  const looks = () => run("return ['kit', 'left', 'right', 'wide-left', 'wide-right'].map((one) => $(one).checkVisibility()).concat(Math.round($('view').getBoundingClientRect().width), document.activeElement.id)");
  out.all = await looks();
  await run("$('roomy').click()");
  out.roomy = await looks();
  await shot('with_steer_roomy');
  await key('keyDown', 'KeyH', 'h');
  await key('keyUp', 'KeyH', 'h');
  out.back = await looks();
  return out;
});
