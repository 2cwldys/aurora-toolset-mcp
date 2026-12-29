// A scene of the preview page as a clip: only what stands there, without the page around it. See film_scene.py, which starts this. Time goes by only from one picture to the next
import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { drive } from '../aurora_mcp/phone_browser.mjs';
const [url, scene, into, ...numbers] = process.argv.slice(5), [rate, seconds, width, height, left, up, near, x, y, z = 1] = numbers.map(Number);
rmSync(into, { recursive: true, force: true }); mkdirSync(into, { recursive: true });
drive(async ({ call, run, until, go }) => {
  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
  await go(url);
  await until(`document.documentElement.dataset.ready === ${JSON.stringify(scene)}`);
  await run(`window.film = { t: performance.now(), q: [], real: requestAnimationFrame.bind(window) };
    performance.now = () => film.t; window.requestAnimationFrame = (run) => { film.q.push(run); return film.q.length; };
    film.step = (ms) => { film.t += ms; for (const one of film.q.splice(0)) one(film.t); };
    const canvas = stage.renderer.domElement;
    for (let one = canvas; one !== document.body; one = one.parentElement) { for (const other of one.parentElement.children) if (other !== one) other.style.display = 'none';
      Object.assign(one.style, { position: 'fixed', inset: '0', width: '100vw', height: '100vh', margin: 0, padding: 0, border: 0 }); }
    window.dispatchEvent(new Event('resize'));`);
  await new Promise((done) => setTimeout(done, 800));
  await run(`film.step(50); film.step(50);
    const { camera, controls } = stage, away = camera.position.clone().sub(controls.target), turn = ${left} * Math.PI / 180, flat = Math.hypot(away.x, away.z), high = Math.atan2(away.y, flat) + ${up} * Math.PI / 180;
    ${x === undefined ? '' : `controls.target.set(${x}, ${z}, ${-y});`}
    const way = Math.atan2(away.x, away.z) + turn, far = away.length() / ${near};
    camera.position.set(controls.target.x + far * Math.cos(high) * Math.sin(way), controls.target.y + far * Math.sin(high), controls.target.z + far * Math.cos(high) * Math.cos(way)); controls.update();`);
  for (let n = 0; n < 12; n += 1) await run('film.step(80); return new Promise((done) => film.real(() => done()))'); // the camera glides to its place
  for (let n = 0; n < Math.round(seconds * rate); n += 1) {
    await run(`film.step(${1000 / rate}); return new Promise((done) => film.real(() => done()))`);
    const { data } = await call('Page.captureScreenshot', { format: 'jpeg', quality: 94 });
    writeFileSync(join(into, `${String(n).padStart(4, '0')}.jpg`), Buffer.from(data, 'base64'));
  }
  return { sees: await run("const { x, y, z } = stage.controls.target; return [x, -z, y].map((one) => Math.round(one * 10) / 10)"), size: await run("return stage.about?.size") };
});
