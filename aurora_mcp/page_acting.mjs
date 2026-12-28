// A scene that is played again and again, in a real browser: what is seen when, where it is on its way, and that a new round begins. See test_page.py
import { drive } from './phone_browser.mjs';

const url = process.argv[5];

drive(async ({ call, run, until, shot, go }) => {
  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  await go(url);
  await until('document.documentElement.dataset.ready && globalThis.stage?.acting');
  await run('stage.renderer.setAnimationLoop(null)'); // time stands still, so that a slow computer sees the same
  await run('await stage.show(stage.about)'); // and it begins once more: until it stood still, the scene had gone on for as long as that computer needed
  const seen = () => run('return stage.models.map((model) => (model.root.visible ? Math.round(model.root.position.x * 100) / 100 : null))');
  const out = { shown: await seen(), time: await run('return stage.acting.time') };
  for (const [name, at] of [['before', 0.5], ['begins', 1.05], ['after', 2.5]]) {
    await run(`stage.acting.at(${at})`);
    out[name] = await seen();
  }
  await run('stage.acting.at(2.95); stage.acting.update(0.1)');
  out.again = [await run('return stage.acting.time'), await seen()];
  out.names = await run("return document.querySelector('#moves .list').hidden");
  await shot('acting');
  return out;
});
