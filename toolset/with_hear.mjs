// Somebody listens to the crows in the palette, to those in the hall, and to a piece of music before it is chosen. What would be played is noted instead of heard. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, begin } = atHand({ call, run, shot }, 'with_hear');
  const out = {};
  await begin(process.argv[5]);
  await run("window.heard = []; HTMLMediaElement.prototype.play = function () { window.heard.push(this.getAttribute('src')); this.dataset.on = 1; return Promise.resolve(); }; HTMLMediaElement.prototype.pause = function () { window.stopped = (window.stopped ?? 0) + 1; }");
  const heard = () => run("return Promise.all(window.heard.splice(0).map(async (src) => { const got = await fetch(src); return [got.status, got.headers.get('content-type')]; }))");
  await run("document.querySelector('#kit [data-kit=sound]').click()");
  await until("[...document.querySelectorAll('#palette .row')].some((row) => row.innerText.includes('Crow Caws') && row.querySelector('.hear'))");
  await calm();
  await run("[...document.querySelectorAll('#palette .row')].find((row) => row.innerText.includes('Crow Caws')).querySelector('.hear').click()");
  await until('window.heard.length');
  out.palette = await heard();
  out.hand = await run("return $('hint').hidden || !$('hint').innerText"); // to listen is not to take
  await shot('with_hear_1');
  await run("document.querySelector('#palette .hear[aria-pressed=true]').click()");
  out.stopped = await run("return window.stopped > 0 && !document.querySelector('.hear[aria-pressed=true]')");

  await run("document.querySelector('#sides [data-side=tree]').click()");
  await until("!$('tree').hidden");
  await run("$('search').value = 'crow'; $('search').dispatchEvent(new Event('input'))");
  await until("document.querySelector('#tree [data-key=\"thing:hall/sound/0\"]')");
  await run("document.querySelector('#tree [data-key=\"thing:hall/sound/0\"]').click()");
  await until("document.querySelector('.voices:not([hidden]) .hear')");
  await calm();
  out.lies = await run("return [...document.querySelectorAll('.voices .hear')].map((one) => one.innerText)");
  await run("document.querySelector('.voices .hear').click()");
  await until('window.heard.length');
  out.there = await heard();
  await shot('with_hear_2');

  await run("$('search').value = ''; $('search').dispatchEvent(new Event('input')); document.querySelector('#tree [data-key=\"area:hall\"]').click()");
  await until("[...document.querySelectorAll('#right .tabs button')].some((one) => one.innerText === 'Audio')");
  await calm();
  await run("[...document.querySelectorAll('#right .tabs button')].find((one) => one.innerText === 'Audio').click()");
  await run("document.querySelector('#right [data-label=\"Music, Day\"]').click()");
  await until("$('ask').open && document.querySelector('.picks .hear')");
  out.music = await run("return document.querySelectorAll('.picks .hear').length === document.querySelectorAll('.picks > div').length");
  await shot('with_hear_3');
  await run("document.querySelector('.picks .hear').click()");
  await until("$('notice').innerText.includes('nothing to hear')");
  out.open = await run("return $('ask').open");
  return out;
});
