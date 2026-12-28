// The windows on the screen of a phone in which somebody looks for something and chooses it: all files, the options, a script from a list of pieces, a script of the game, and a conversation as a text. Whatever a tap brings has to be
// seen without looking for it, and on each page every button is measured. It tells what they saw, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand, withFingers } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const NAME = 'with_phone_lists';
  const { until, calm, worked, begin } = atHand({ call, run, shot }, NAME);
  const { tap, button, part, pages, measured, to } = withFingers({ call, run, shot }, { until, calm }, NAME);
  const out = { pages };
  /** How much of it is on the screen, from 0 to 1. A phone rolls slowly to it */
  const seen = (what) => run(`const one = document.querySelector('${what}'), { left, top, width, height } = one.getBoundingClientRect(); let [from, to] = [top, top + height];
    for (let over = one.parentElement; over; over = over.parentElement) if (getComputedStyle(over).overflowY !== 'visible') { const its = over.getBoundingClientRect(); from = Math.max(from, its.top); to = Math.min(to, its.bottom); }
    return Math.round(Math.max(0, to - from) / Math.min(height, innerHeight) * 100) / 100`);
  /** A phone has a wheel of its own for a list: what is chosen there comes to the page like this */
  const choose = (what, value, event = 'change') => run(`const one = document.querySelector(\`${what}\`); one.value = ${JSON.stringify(value)}; one.dispatchEvent(new Event('${event}'))`);
  const shut = async (words) => { await button(words); await until("!$('ask').open"); };
  await begin(process.argv[5], true);

  // all files
  await button('Haks', '#kit');
  await until("$('ask').open && document.querySelector('#ask .haks')");
  await button('All files');
  await until("document.querySelector('.allfiles .pick button')");
  await measured('files');
  const open = async (name) => {
    await choose('#ask [type=search]', name, 'input');
    await until(`document.querySelector('.allfiles .pick button')?.dataset.value === '${name}'`);
    await tap('.allfiles .pick button');
    await until(`document.querySelector('.onefile h3')?.innerText === '${name}'`);
  };
  await open('oak_song.nss');
  await until("document.querySelector('.onefile pre')");
  await measured('read');
  out.song = [await seen('.onefile h3'), await seen('.onefile pre'), await run("return document.querySelector('.onefile pre').innerText")];
  await tap('#ask [type=search]'); // and up again to the next one
  await open('plc_chest1.mdl');
  await until("document.querySelector('.onefile canvas')");
  await measured('model');
  out.chest = [await seen('.onefile h3'), await seen('.onefile canvas')];
  await shut('Close');

  // the options
  await tap('#file');
  await until("$('ask').open && document.querySelector('.ways')");
  await button('Options');
  await until("document.querySelector('#ask .options label')");
  await measured('options');
  await choose('#ask .options [name=web]', 'offline');
  await until("$('notice').textContent === 'Web: offline'");
  out.web = await run("return document.querySelector('#ask .options [name=web]').closest('label').querySelector('small').innerText");
  await calm();
  await shut('Close');

  // a script from a list
  await to('left');
  await tap('#tree [data-key=scripts] .add');
  await until("$('ask').open && document.querySelector('#ask [name=kind]')");
  await choose('#ask [name=name]', 'reward');
  await choose('#ask [name=kind]', 'does');
  await measured('script');
  await button('Begin it');
  await until("document.querySelector('#ask .pieces')");
  await measured('pieces');
  const ready = () => until("!document.querySelector('#ask .first').disabled");
  await run("[...document.querySelectorAll('#ask .pieces')].forEach((one, n) => { one.dataset.n = n; })");
  await choose('#ask .pieces[data-n="0"] > select:last-child', 'xp');
  await ready();
  out.piece = await seen('#ask .pieces .one');
  await choose('#ask .pieces[data-n="1"] > select:last-child', 'gold');
  await until("document.querySelector('#ask .grows').innerText.includes('GetGold')");
  await ready();
  await measured('chosen');
  out.condition = await seen('#ask .pieces[data-n="1"] .one');
  out.answer = [await seen('#ask .first')];
  out.grows = await run("return document.querySelector('#ask .grows').innerText.includes('GiveXPToCreature')");
  await worked(() => button('Make it'));
  await until("document.documentElement.dataset.shown === 'script:reward.nss' && document.querySelector('#read .code textarea')");
  await calm();
  out.made = [await part()];

  // a script of the game, where it hangs
  await to('left');
  if (!await run("return Boolean(document.querySelector('#tree [data-key^=\"in:hall/\"]'))")) await tap('#tree [data-key="area:hall"] .fold');
  if (!await run("return Boolean(document.querySelector('#tree [data-key^=\"thing:hall/placeable/\"]'))")) await tap('#tree [data-key="in:hall/placeable"]');
  await tap('#tree [data-key="thing:hall/placeable/0"]');
  await calm();
  await to('right');
  await button('Scripts', '#right .tabs');
  const hangs = '#right .fields [data-label=OnOpen]';
  await until(`document.querySelector('${hangs}')`);
  await tap(hangs);
  await call('Input.insertText', { text: 'nw_lid' });
  await worked(async () => { for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key: 'Enter', windowsVirtualKeyCode: 13 }); });
  await measured('scripts');
  await tap(`.both:has(> [data-label=OnOpen]) > button`);
  await until("$('ask').open && document.querySelector('#ask.foreign pre')");
  await measured('foreign');
  out.answer.push(await seen('#ask .first'));
  await button('Make my own copy');
  await until("$('ask').open && document.querySelector('#ask [name=name]')");
  await worked(() => button('Make it'));
  await until("document.documentElement.dataset.shown === 'script:my_lid.nss'");
  await calm();
  out.made.push(await part());

  // a conversation as a text
  await to('left');
  await tap('#tree [data-key=talks] .add');
  await until("$('ask').open && document.querySelector('#ask [name=text]')");
  await choose('#ask [name=name]', 'The bed');
  await choose('#ask [name=text]', 'Welcome! A bed?');
  await worked(() => tap('#ask .first'));
  await until("document.documentElement.dataset.shown === 'talk:the_bed.dlg'");
  await calm();
  out.made.push(await part());
  await button('As a text', '#read');
  await until("$('ask').open && document.querySelector('#ask a[download]')");
  await measured('text');
  out.link = await run("return document.querySelector('#ask a[download]').getBoundingClientRect().height");
  await shut('Close');
  out.bad = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  return out;
}, 300);
