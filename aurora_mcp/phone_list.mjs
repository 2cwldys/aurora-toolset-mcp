// The list on the page for the phone in a real browser without a window: node phone_list.mjs BROWSER FOLDER. The folder has the page as Python wrote it. Tells as JSON what was seen.
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { NOTHING, drive, sleep } from './phone_browser.mjs';

const folder = process.argv[3];
writeFileSync(join(folder, 'list.html'), readFileSync(join(folder, 'index.html'), 'utf8').replace('<script type="application/json"', () => `${NOTHING}<script type="application/json"`));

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
  await kind('Conversations');
  await row('Ann');
  out.talk = await card();
  out.talk_shut = await run("return document.querySelectorAll('#read details:not([open])').length");
  out.low = await run("return [...document.querySelectorAll('#card button, #jump button, #kinds button, #read summary')].filter((one) => one.offsetParent && one.getBoundingClientRect().height < 44).map((one) => one.outerHTML.slice(0, 90))");
  out.wide = await run('return [document.documentElement.scrollWidth, $("card").scrollWidth]');
  for (const theme of ['light', 'dark']) { await run(`document.documentElement.dataset.theme = '${theme}'`); await shot(`talk_${theme}`); }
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
  return out;
});
