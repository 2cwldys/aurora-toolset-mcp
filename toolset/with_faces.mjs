// Somebody chooses a portrait, a loading screen and what a placeable looks like, each from a list with pictures. In a real browser without a window, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, opens, worked, begin } = atHand({ call, run, shot }, 'with_faces');
  const out = { lists: {} };
  await begin(process.argv[5]);
  const field = (label) => `[...document.querySelectorAll('.fields .field')].find((one) => one.querySelector('[data-label="${label}"]'))`;
  /** What the picture of it shows: how many of its points aren't empty, and the color in its middle */
  const seen = (canvas) => run(`{ const one = ${canvas}, dots = one.getContext('2d').getImageData(0, 0, one.width, one.height).data; let full = 0; for (let n = 3; n < dots.length; n += 4) full += dots[n] > 60;
    const at = 4 * (one.width * (one.height >> 1) + (one.width >> 1)), { width, height } = one.getBoundingClientRect(); return { full: full / (one.width * one.height), color: [...dots.slice(at, at + 3)], width, height }; }`);
  async function chosen(label, name, picture) {
    await until(`${field(label)}?.querySelector('.choose')`);
    const had = await run(`return ${field(label)}.querySelector('.choose').innerText.trim()`);
    await run(`${field(label)}.querySelector('.choose').click()`);
    const row = `[...document.querySelectorAll('#ask .picks button')].find((one) => one.querySelector('span').innerText === '${name}')`;
    await until(`$('ask').open && ${row}?.querySelector('canvas')`);
    const list = { had, shape: await run("return document.querySelector('#ask .picks').dataset.shape"), rows: await run("return document.querySelectorAll('#ask .picks button').length"), its: await seen(`${row}.querySelector('canvas')`) };
    await shot(`with_faces_${picture}`);
    await worked(() => run(`${row}.click()`));
    for (let n = 0; n < 200 && await run(`return ${field(label)}?.querySelector('.choose').innerText.trim()`) !== name; n += 1) await sleep(50);
    await until(`${field(label)}?.querySelector('.choose .face')`);
    out.lists[label] = { ...list, now: await run(`return ${field(label)}.querySelector('.choose').innerText.trim()`), beside: await seen(`${field(label)}.querySelector('.choose .face')`) };
  }
  for (const kind of ['creature', 'placeable']) await run(`if (!document.querySelector('#tree [data-key^="thing:hall/${kind}/"]')) document.querySelector('#tree [data-key="in:hall/${kind}"]').click()`);
  await opens('thing:hall/creature/0', 'Basic');
  await chosen('Portrait', 'wolf', 'portrait');
  await shot('with_faces_beside');
  await opens('area:hall', 'Advanced');
  await chosen('Loading Screen', 'Ship01', 'waiting');
  await opens('thing:hall/placeable/0', 'Basic');
  await chosen('Appearance Type', 'plc chest2', 'placeable');
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  return out;
});
