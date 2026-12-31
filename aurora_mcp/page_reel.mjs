// A cutscene that somebody plays on the page, in a real browser: the button, what the camera sees at each moment, bars, titles and the dark, and that Esc puts everything back. See test_page.py
import { drive } from './phone_browser.mjs';

const url = process.argv[5];

drive(async ({ call, run, until, shot, go }) => {
  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });
  await go(url);
  await until("document.documentElement.dataset.ready && document.querySelector('#reels button')");
  await run('stage.renderer.setAnimationLoop(null)'); // time stands still, so that a slow computer sees the same
  const view = () => run('const { camera, controls } = stage; return [...camera.position.toArray(), ...controls.target.toArray(), camera.fov].map((v) => Math.round(v * 100) / 100)');
  const stands = () => run("return stage.models.filter((one) => one.about?.at).map((one) => one.root.position.toArray().map((v) => Math.round(v * 100) / 100))");
  const pressed = () => run("return [...document.querySelectorAll('#reels button')].map((one) => one.getAttribute('aria-pressed'))");
  /** The color of the canvas over the picture there, in parts of its width and height */
  const dot = (x, y) => run(`const pane = $('onscreen'); return [...pane.getContext('2d').getImageData(Math.round(pane.width * ${x}), Math.round(pane.height * ${y}), 1, 1).data]`);
  const out = { list: await run("return [...document.querySelectorAll('#reels button')].map((one) => one.textContent)"), before: [await view(), await stands()] };
  await run("document.querySelector('#reels button').click()");
  out.begun = [await run('return Boolean(stage.film)'), await run('return stage.controls.enabled'), await pressed()];
  for (const [name, seconds] of [['dark', 0], ['circles', 3], ['title', 5], ['walks', 8], ['line', 10]]) {
    await run(`stage.film.at(stage.film.now, ${seconds}); stage.film.paint()`);
    out[name] = { view: await view(), stands: await stands(), middle: await dot(0.5, 0.46), top: await dot(0.5, 0.02), low: await dot(0.5, 0.86), side: await dot(0.1, 0.5) };
    if (name === 'title') {
      await run('stage.renderer.render(stage.scene, stage.camera)');
      await shot('reel');
    }
  }
  const over = () => run("return [...document.body.children].filter((one) => !['stage', 'onscreen'].includes(one.id) && getComputedStyle(one).visibility === 'visible' && one.getClientRects().length && one.tagName !== 'SCRIPT').map((one) => one.id)");
  out.alone = await over();
  await call('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
  out.after = [await view(), await stands()];
  out.ended = [await run('return Boolean(stage.film)'), await run('return stage.controls.enabled'), await pressed(), await dot(0.5, 0.02)];
  out.again = [(await over()).includes('about'), await run("return document.activeElement === document.querySelector('#reels button')")];
  await run("document.querySelector('#reels button').click(); $('endfilm').click()");
  out.pressed = await run('return Boolean(stage.film)');
  return out;
});
