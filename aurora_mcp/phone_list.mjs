// The list on the page for the phone in a real browser without a window: node phone_list.mjs BROWSER FOLDER. The folder has the page as Python wrote it. Tells as JSON what was seen.
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { NOTHING, drive, sleep } from './phone_browser.mjs';

const folder = process.argv[3];
// a store as small as this page needs it: see phone_taps.mjs for one that is slow
const STORE = `<script>{ const docs = new Map(JSON.parse(localStorage.getItem('store') ?? '[]')); let next; window.docs = docs;
const tell = () => { localStorage.setItem('store', JSON.stringify([...docs])); next?.({ docs: [...docs].map(([id, body]) => ({ id, data: () => body })), metadata: { fromCache: false } }); };
window.claude = { use: async () => ({ doc: (path) => ({ set: async (body) => { docs.set(path.split('/')[1], body); tell(); }, delete: async () => { docs.delete(path.split('/')[1]); tell(); } }), collection: () => ({ onSnapshot: (heard) => { next = heard; tell(); } }) }) }; }</script>`;
for (const [name, more] of [['list.html', NOTHING], ['store.html', NOTHING + STORE]]) writeFileSync(join(folder, name), readFileSync(join(folder, 'index.html'), 'utf8').replace('<script type="application/json"', () => `${more}<script type="application/json"`));

await drive(async ({ run, until, shot, open, type, touch }) => {
  const out = {};
  const kind = (name) => run(`[...$('kinds').children].find((one) => one.textContent.startsWith('${name}')).click()`);
  const row = (name) => run(`[...document.querySelectorAll('.one')].find((one) => one.querySelector('strong').textContent === '${name}').click()`);
  const card = async () => { await until("!$('read').textContent.startsWith('Loading')"); return run("return $('card').innerText"); };
  await open('list.html');
  out.when = await run("return $('when').textContent");
  out.jump = await run("return [...$('jump').children].map((one) => one.textContent)");
  out.kinds = await run("return [...$('kinds').children].filter((one) => !one.hidden).map((one) => one.textContent)");
  out.one_row = await run("return new Set([...$('kinds').children].filter((one) => !one.hidden).map((one) => one.offsetTop)).size");
  out.could = await run("return $('could').textContent");
  out.light = await run("return document.querySelectorAll('script[src]').length"); // nothing that can be read is loaded yet
  await shot('list');
  out.calls = {};
  for (const name of out.kinds) {
    await kind(name.replace(/ \d+$/, ''));
    Object.assign(out.calls, await run("return Object.fromEntries([...document.querySelectorAll('.one')].map((one) => { one.click(); const said = [one.querySelector('strong').textContent, $('say').textContent]; $('card').close(); return said; }))"));
  }
  await run("document.querySelector('figure button').click()"); // from a picture of what was built to its area
  await until("$('read').textContent");
  out.place = [await run("return $('name').textContent"), await run("return $('still').firstChild.style.backgroundImage.includes('large-')"), await card()];
  await shot('place');
  await run("$('card').close()");
  await kind('Birds');
  await row('Hen');
  await run("$('read').querySelector('audio').load(); $('read').querySelector('audio').preload = 'metadata'");
  await until("$('read').querySelector('audio').duration > 0");
  out.sound = await run("const one = $('read').querySelector('figure'); return [one.innerText.trim(), one.lastChild.duration, one.lastChild.autoplay]");
  await shot('sound');
  await run("$('card').close()");
  await kind('Conversations');
  await row('Ann');
  out.talk = await card();
  const pressed = () => run("return document.querySelector('#read .hear').getAttribute('aria-pressed')");
  out.voice = [await run("return document.querySelectorAll('#read .hear').length"), String(await pressed() ?? false)];
  for (let n = 0; n < 2; n++) {
    const [x, y] = await run("const one = document.querySelector('#read .hear'); one.scrollIntoView({ block: 'center' }); const { x, y, width, height } = one.getBoundingClientRect(); return [x + width / 2, y + height / 2]");
    await touch('touchStart', x, y); // a page may play something only after a real tap
    await touch('touchEnd');
    await sleep(400); // long enough for a sound that can't be played to give up
    out.voice.push(await pressed());
  }
  out.talk_shut = await run("return document.querySelectorAll('#read details:not([open])').length");
  out.low = await run("return [...document.querySelectorAll('#card button, #jump button, #kinds button, #read summary')].filter((one) => one.offsetParent && one.getBoundingClientRect().height < 44).map((one) => one.outerHTML.slice(0, 90))");
  out.wide = await run('return [document.documentElement.scrollWidth, $("card").scrollWidth]');
  for (const theme of ['light', 'dark']) { await run(`document.documentElement.dataset.theme = '${theme}'`); await shot(`talk_${theme}`); }
  await run("$('card').close()");
  await kind('Windows in the game');
  await row('Notice board');
  await sleep(100);
  await shot('window');
  const its = await run("const one = [...document.querySelectorAll('#read .nui button')].find((one) => one.innerText.trim() === 'Go in'), { width, height } = one.getBoundingClientRect(); one.click(); return [width, height]");
  out.window = [await run("return document.querySelector('#read .shown-window p').innerText"), its[0], await run("return document.querySelector('#read .nui').getBoundingClientRect().right <= 390")];
  await run("$('card').close()");
  await kind('Conversations');
  await row('Ann');
  await run("for (const one of document.querySelectorAll('#read details')) one.open = true; [...document.querySelectorAll('#read .marks button')].find((one) => one.textContent.includes('mill_yes')).click()");
  out.script = await card();
  await shot('script');
  await run("$('read').querySelector('details').open = true");
  out.code = await run("return $('read').querySelector('pre').textContent");
  await run("$('back').click()");
  await sleep(50);
  out.back = [await run("return $('name').textContent"), await run("return $('back').hidden")];
  await touch('touchStart', 195, 12); // beside the card
  await touch('touchEnd');
  await sleep(100);
  out.closed = await run("return !$('card').open");
  await run("$('find').focus()");
  await type('Mill');
  out.found = await run("return [...$('list').children].map((one) => one.tagName === 'H3' ? one.textContent : one.querySelector('strong').textContent)");
  await shot('found');
  await kind('Scripts');
  out.narrow = await run("return [...$('list').children].map((one) => one.querySelector('strong').textContent)");
  await run("$('find').value = ''; $('find').dispatchEvent(new Event('input'))");
  await kind('Previews');
  out.previews = [await run("return $('list').innerText"), await run("return $('old').textContent")];
  await run("$('old').click()");
  out.old = await run("return $('list').innerText");
  await run("$('jump').lastChild.click()");
  await sleep(600);
  out.there = await run("return [scrollY > 0, $('jump').lastChild.getAttribute('aria-current')]");
  // what they want to see
  const wish = async (tab, name) => { await kind(tab); await row(name); await run("$('ask').click()"); const said = await run("return $('say').textContent"); await run("$('card').close()"); return said; };
  out.wished = await wish('People', 'Ann');
  await wish('Previews', 'Tower');
  await wish('Items', 'Bell');
  await wish('Items', 'Bell'); // taken back
  await run("$('wanted').querySelector(':scope > button').click()");
  await sleep(100);
  out.line = await run("return $('wanted').querySelector('textarea').value");
  await run("$('hand').scrollIntoView()");
  await shot('wanted');
  out.wanted_low = await run("return [...document.querySelectorAll('#wanted button')].filter((one) => one.getBoundingClientRect().height < 44).length");
  await open('list.html');
  out.stay = await run("return $('wanted').innerText"); // after a reload
  await run("localStorage.setItem('store', JSON.stringify([['wish-1700000000000', { key: 'x', wish: 'preview 9', set: 1700000000000 }]]))"); // heard by the agent already
  await open('store.html');
  await until('docs.size === 2 && !docs.has("wish-1700000000000")');
  out.told = await run("return $('wanted').innerText");
  out.docs = await run('return [...docs.values()]');
  await run("$('wanted').querySelector('li button').click()");
  await until('docs.size === 1');
  return out;
});
