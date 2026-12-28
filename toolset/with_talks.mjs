// A conversation by hand: begun with its first line, typed on line by line, moved, copied, led on, taken away and played through, with the buttons and with the keys. In a real browser without a window,
// see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, begin } = atHand({ call, run, shot }, 'with_talks');
  const lines = () => run("return [...document.querySelectorAll('#read .line')].map((one) => [one.dataset.way, one.querySelector('span').innerText, ...[...one.querySelectorAll('.notes > *')].map((note) => note.innerText)].join(' | '))");
  const state = async () => ({ lines: await lines(), at: await run("return document.documentElement.dataset.shown"), undo: await run("return $('undo').disabled ? '' : $('undo').title"),
    told: await run("return $('notice').classList.contains('on') ? $('notice').textContent : ''") });
  const button = (words) => run(`const one = [...document.querySelectorAll('#read .acts button')].find((one) => one.innerText === '${words}'); if (!one) throw new Error('no button ${words}'); one.click()`);
  const keys = async (key, modifiers = 0) => { for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key, modifiers }); };
  const choose = async (way) => {
    await run(`document.querySelector('#read [data-way="${way}"] span').click()`);
    await until(`document.documentElement.dataset.shown.endsWith('/${way}') && document.querySelector('#right h2')?.innerText === 'Line ${way}'`);
    await calm();
  };
  /** Types a new line where the page has opened one, and Enter makes it */
  const say = async (words) => {
    await until("document.activeElement?.closest('.line.new')");
    await call('Input.insertText', { text: words });
    await worked(() => run("document.activeElement.closest('form').requestSubmit()"));
  };
  const out = {};

  await begin(url);
  await run(`document.querySelector('#tree [data-key="in:hall/creature"]').click()`);
  await run(`document.querySelector('#tree [data-key="thing:hall/creature/0"]').click()`);
  await calm();
  await run(`document.querySelector('#tree [data-key="talks"] .add').click()`);
  await until("$('ask').open && document.querySelector('#ask [name=text]')");
  out.asked = await run("return [...document.querySelectorAll('#ask [name]')].map((one) => one.value)");
  await run("document.querySelector('#ask [name=name]').value = 'The bed'; document.querySelector('#ask [name=text]').value = 'Welcome! A bed?'");
  await worked(() => run("document.querySelector('#ask .first').click()"));
  await until("document.documentElement.dataset.shown === 'talk:the_bed.dlg'");
  await calm();
  out.begun = await state();
  await run("window.drawn = 0; for (const name of ['drawElements', 'drawArrays', 'drawElementsInstanced']) { const real = WebGL2RenderingContext.prototype[name]; WebGL2RenderingContext.prototype[name] = function draw(...all) { window.drawn += this.canvas.id === 'view'; return real.apply(this, all); }; }");
  await sleep(400);
  out.rests = await run('return window.drawn');

  await choose('1');
  await button('Add an answer');
  await say('Yes.');
  out.answer = await state();
  await keys('Insert'); // the new one is chosen, so the next goes below it
  await say('Sleep well.');
  await run("$('read').focus()");
  await keys('ArrowUp');
  await until("document.documentElement.dataset.shown.endsWith('/1.1')");
  await calm();
  await keys('Insert', 8);
  await say('No.');
  out.typed = await state();
  await shot('with_talks_lines');

  // marked lines: they are found again, and keep to their words when another line comes before them
  const marks = () => run("return [...document.querySelectorAll('#read .line > i.kept')].map((one) => one.parentElement.querySelector('span').innerText)");
  const at = () => run("return document.documentElement.dataset.shown.split('/')[1]");
  await run("$('read').focus()");
  await keys('F2', 2);
  await choose('1.1.1');
  await button('Mark');
  out.marked = [await marks()];
  await run("$('read').focus()");
  await keys('F2');
  await until("document.documentElement.dataset.shown.endsWith('/1.2')");
  await keys('F2', 8);
  await until("document.documentElement.dataset.shown.endsWith('/1.1.1')");
  out.marked.push(await at());
  await button('Next mark');
  await until("document.documentElement.dataset.shown.endsWith('/1.2')");
  await calm();
  await worked(() => keys('ArrowUp', 2));
  out.marked.push(await at(), await marks());
  await worked(() => keys('ArrowDown', 2));
  await button('Unmark');
  out.marked.push(await marks());
  out.follows = await run(`const { followed } = await import('./page/talk.js');
    const rows = (all) => all.map(([way, words, who = 'npc']) => ({ way, words, who }));
    const before = rows([['1', 'Hail'], ['1.1', '', 'player'], ['1.1.1', 'Bye'], ['1.2', '', 'player'], ['1.2.1', 'Stay']]);
    return [followed(['1.2'], before, rows([['1', 'Hail'], ['1.1', '', 'player'], ['1.1.1', 'Stay']])), followed(['1.1.1'], before, before.map((one) => (one.way === '1.1.1' ? { ...one, words: 'Farewell' } : one))),
      followed(['1.1.1', '1.2'], before, rows([['1', 'Hail'], ['1.1', '', 'player'], ['1.1.1', 'Stay']]))];`);

  const folded = () => run("return [...document.querySelectorAll('#read .line')].map((one) => `${one.dataset.way} ${one.getAttribute('aria-expanded') ?? ''} ${one.querySelector('.notes')?.innerText ?? ''}`.trim())");
  await choose('1.1.1');
  await run("document.querySelector('#read [data-fold=\"1.1\"]').click()"); // the chosen line goes out of sight with it, so the folded one is chosen
  await until("document.documentElement.dataset.shown.endsWith('/1.1')");
  await calm();
  out.folded = await folded();
  await shot('with_talks_folded');
  await run("$('read').focus()");
  await keys('ArrowDown'); // past what isn't seen
  await until("document.documentElement.dataset.shown.endsWith('/1.2')");
  await button('Unfold all');
  out.unfolded = await folded();
  await run("$('read').focus()");
  await keys('ArrowLeft');
  await until("document.documentElement.dataset.shown.endsWith('/1')");
  await keys('-');
  out.closed = await folded();
  await keys('+');
  await choose('1.2');

  await worked(() => button('Up'));
  out.up = await state();
  await choose('1.2');
  await run("$('read').focus()");
  await keys('c', 2);
  await choose('1.1');
  await worked(() => keys('v', 2)); // beside it, for both are of the player
  out.copied = await state();
  await worked(() => keys('Delete'));
  out.less = await state();
  await choose('1.2.1');
  out.link = await run("return [...document.querySelectorAll('#read .acts button')].map((one) => one.innerText)");
  out.far = await run(`const bar = document.querySelector('#read .acts'), play = [...bar.children].at(-1), off = []; // however wide the window is, and wherever the row breaks
    for (let width = 300; width < 900; width += 20) { bar.style.width = width + 'px'; off.push(Math.round(bar.getBoundingClientRect().right - play.getBoundingClientRect().right)); }
    bar.style.width = ''; return [play.innerText, ...new Set(off)]`);
  await button('Copy');
  await choose('1.1');
  await worked(() => button('Paste as link'));
  out.linked = await state();
  await choose('1.1.1');
  out.only = await run("return [[...document.querySelectorAll('#right .tabs button')].map((one) => one.innerText), document.querySelector('#right .word')?.innerText]");

  await choose('1.2.1');
  await until("document.querySelector('#right .colors .names')");
  await run("const box = document.querySelector('#right [data-label=Text]'); box.focus(); box.value = 'Sleep well, !'; box.setSelectionRange(12, 12); const list = document.querySelector('#right .colors .names'); list.value = 'sir/madam'; list.dispatchEvent(new Event('change'))");
  out.named = await run("const box = document.querySelector('#right [data-label=Text]'); return [box.value, box.selectionStart, document.querySelector('#right .seen').innerText, [...document.querySelectorAll('#right .colors .names option')].map((one) => one.innerText), document.activeElement === box]");
  await shot('with_talks_names');
  await run("const box = document.querySelector('#right [data-label=Text]'); box.focus(); box.value = '<gold>Sleep</gold> well!'");
  await worked(() => run("document.activeElement.blur()"));
  out.words = { ...await state(), color: await run("return getComputedStyle(document.querySelector('#read [data-way=\"1.2.1\"] .colored')).color") };

  await run("$('read').focus()");
  await choose('1');
  await button('Play');
  const stage = () => run("return [...document.querySelectorAll('#read .play > *:not(ol), #read .play li')].map((one) => one.innerText)");
  await until("document.querySelector('#read .play')");
  out.play = [await stage()];
  await shot('with_talks_play');
  await keys('1');
  await until("document.querySelector('#read .play .said')");
  out.play.push(await stage());
  await keys('Escape');
  await until("document.querySelector('#read .talk')");
  await calm();
  out.after = await state();

  await run(`document.querySelector('#tree [data-key="talk:the_bed.dlg"]').click()`);
  await until("document.querySelector('#right h2')?.innerText === 'the_bed' && document.querySelector('#right .acts')");
  await worked(() => run("[...document.querySelectorAll('#right .acts button')].find((one) => one.innerText === 'Take away').click()"));
  out.gone = { at: await run("return document.documentElement.dataset.shown"), left: await run("return document.querySelector('#tree [data-key=\"talk:the_bed.dlg\"]') === null"), told: (await state()).told };

  await run("document.querySelector('#tree [data-key=quests] .add').click()");
  await until("$('ask').open && document.querySelector('#ask [name=text]')");
  await run("document.querySelector('#ask [name=name]').value = 'The empty mill'; document.querySelector('#ask [name=text]').value = 'Find the miller.'");
  await worked(() => run("document.querySelector('#ask .first').click()"));
  await run("[...document.querySelectorAll('#right .tabs button')].find((one) => one.innerText === 'Entries').click()");
  out.quest = { at: await run("return document.documentElement.dataset.shown"), entry: await run("return document.querySelector('#right .entry textarea')?.value ?? document.querySelector('#right h2').innerText") };

  await run("document.querySelector('#tree [data-key=factions] .add').click()");
  await until("$('ask').open && document.querySelector('#ask [name=like]')");
  await run("document.querySelector('#ask [name=name]').value = 'The Millers'; document.querySelector('#ask [name=like]').value = 'Merchant'");
  await worked(() => run("document.querySelector('#ask .first').click()"));
  await until("document.querySelector('#right h2')?.innerText === 'The Millers'");
  out.side = [await run("return document.querySelector('#right h2').innerText"), await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''")];
  await worked(() => run("[...document.querySelectorAll('#right .acts button')].find((one) => one.innerText === 'Take away').click()"));
  await until("![...document.querySelectorAll('#tree .row')].some((one) => one.innerText.includes('The Millers'))");
  await run("document.querySelector('#tree [data-key=\"faction:1\"]').click()");
  await until("document.querySelector('#right h2')?.innerText === 'Hostile'");
  out.stays = await run("return [...document.querySelectorAll('#right .acts button')].length");

  for (let n = 0; n < 20 && !await run("return $('undo').disabled"); n += 1) await worked(() => run("$('undo').click()"));
  out.undone = await run("return $('undo').disabled");
  await run("window.drawn = 0; document.querySelector('#tree [data-key=\"area:hall\"]').click()");
  await until("document.documentElement.dataset.shown === 'area:hall' && window.drawn > 0");
  return out;
});
