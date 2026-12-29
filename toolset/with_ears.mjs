// All of an area is heard at once: by day, by night, close to the crows, while somebody changes it, and not any more in a script. In a real browser without a window, and muted. See test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, begin, mouse } = atHand({ call, run, shot }, 'with_ears');
  const out = {};
  await begin(process.argv[5]);
  await run(`window.starts = [];
    const { createAnalyser } = AudioContext.prototype, { start } = AudioBufferSourceNode.prototype;
    AudioContext.prototype.createAnalyser = function () { return (window.meter = createAnalyser.call(this)); };
    AudioBufferSourceNode.prototype.start = function (...more) { window.starts.push(Math.round(this.buffer.duration * 10) / 10); return start.apply(this, more); };
    window.loudest = async () => { let most = 0; for (let n = 0; n < 60; n += 1) { const waves = new Float32Array(window.meter.fftSize); window.meter.getFloatTimeDomainData(waves); most = Math.max(most, ...waves.map(Math.abs)); await new Promise((done) => { setTimeout(done, 25); }); } return Math.round(most * 1000) / 1000; };`);
  const line = () => run("return document.querySelector('.earshot').hidden ? '' : document.querySelector('.earshot').textContent");
  const says = (words) => until(`document.querySelector('.earshot').textContent.includes(${JSON.stringify(words)})`);
  const choose = async (key) => { await run(`document.querySelector('#tree [data-key="${key}"]').click()`); await calm(); };
  await choose('area:hall');
  await run("$('home').click()");
  await calm();
  out.before = [await line(), await run('return window.starts.length')];
  const at = await run("const { x, y, width, height } = $('hears').getBoundingClientRect(); return [x + width / 2, y + height / 2]");
  for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await mouse(type, at); // a browser plays nothing before somebody has really clicked
  await until("$('hears').getAttribute('aria-pressed') === 'true'");
  await says('A tune');
  await until('window.starts.length > 1');
  out.day = [await line(), await run('return window.loudest()'), await run('return window.meter.context.state')];
  await shot('with_ears_day');
  await run("document.querySelector('[data-light=night]').click()");
  await says('Wind');
  out.night = await line();
  await run("document.querySelector('[data-light=day]').click()");
  await says('A tune');
  await run("$('search').value = 'crow'; $('search').dispatchEvent(new Event('input'))");
  await until("document.querySelector('#tree [data-key=\"thing:hall/sound/0\"]')");
  await choose('thing:hall/sound/0');
  await run("$('near').click()");
  await says('crowcaws');
  await calm();
  await until("!('flies' in document.documentElement.dataset)"); // on its way the camera comes closer to the crows, meter by meter
  await sleep(600); // three looks at where it is
  out.near = await line();
  await shot('with_ears_near');
  await run('window.starts.length = 0');
  await worked(() => run("const its = document.querySelector('#right input[data-label=Volume]'); its.value = 60; its.dispatchEvent(new Event('change', { bubbles: true }))"));
  out.changed = [await line(), await run('return window.starts.filter((long) => long > 1)')]; // the tune and the background go on
  await run("$('hears').click()");
  out.off = [await line(), await run("return [window.meter.context.state, $('hears').getAttribute('aria-pressed')]")];
  await run("$('hears').click()");
  await until("$('hears').getAttribute('aria-pressed') === 'true'");
  await run("$('search').value = 'greet'; $('search').dispatchEvent(new Event('input'))");
  await until("document.querySelector('#tree [data-key=\"script:greet.nss\"]')");
  await choose('script:greet.nss');
  await until("$('tools').hidden");
  out.script = [await line(), await run('return window.meter.context.state')];
  return out;
});
