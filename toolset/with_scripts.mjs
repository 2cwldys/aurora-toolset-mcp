// A script by hand: begun, typed with the names that the page offers, saved with a mistake in it, mended where the compiler points to, and written into the module when one goes on. And one that a line of a talk asks
// for, from the button beside its field. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, begin } = atHand({ call, run, shot }, 'with_scripts');
  const box = "document.querySelector('#read .code textarea')";
  const keys = async (key, modifiers = 0) => { for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key, modifiers }); };
  const type = (text) => call('Input.insertText', { text });
  const state = async () => ({ code: await run(`return ${box}?.value`), at: await run("return document.documentElement.dataset.shown"), undo: await run("return $('undo').disabled ? '' : $('undo').title"),
    faults: await run("return [...document.querySelectorAll('#read .faults > *')].map((one) => one.innerText)"), told: await run("return $('notice').classList.contains('on') ? $('notice').textContent : ''"),
    wrong: await run("return [...document.querySelectorAll('#read .numbers .wrong')].map((one) => one.textContent.trim())") });
  const begun = async (name, kind) => {
    await until("$('ask').open && document.querySelector('#ask [name=kind]')");
    const first = await run("return document.querySelector('#ask [name=kind]').value");
    await run(`document.querySelector('#ask [name=name]').value = '${name}'; if (${kind !== undefined}) document.querySelector('#ask [name=kind]').value = '${kind}'`);
    await worked(() => run("document.querySelector('#ask .first').click()"));
    return first;
  };
  const out = {};

  await begin(url);
  // F12: to where a name comes from, in this script, in one that it takes in, and in one that this one takes in. And back
  await run("document.querySelector('#tree [data-key=scripts]').click()");
  await run("document.querySelector('#tree [data-key=\"script:tower.nss\"]').click()");
  await until(`document.documentElement.dataset.shown === 'script:tower.nss' && ${box}`);
  await calm();
  const place = () => run(`return document.documentElement.dataset.shown.slice(7) + ' ' + ${box}.value.slice(0, ${box}.selectionStart).split('\\n').length`);
  const from = async (words, more = 0) => { await run(`const at = ${box}.value.lastIndexOf('${words}') + 1; ${box}.focus(); ${box}.setSelectionRange(at, at)`); await keys('F12', more); };
  await from('Bells(');
  out.leads = [await place()];
  await from('nBells);');
  out.leads.push(await place());
  await from('Ring(');
  await until("document.documentElement.dataset.shown === 'script:inc_bell.nss'");
  await calm();
  await until(`${box}.selectionStart !== ${box}.selectionEnd`);
  out.leads.push(await place());
  await keys('ArrowLeft', 1);
  await until("document.documentElement.dataset.shown === 'script:tower.nss'");
  await calm();
  out.leads.push(await place());
  await from('Deep(');
  await until("document.documentElement.dataset.shown === 'script:inc_deep.nss'");
  await calm();
  out.leads.push(await place());
  await from('SpeakString');
  await until("$('notice').classList.contains('on')");
  out.leads.push(await run("return $('notice').innerText"));
  await from('Deep', 8);
  await until("$('search').value === 'Deep' && document.querySelectorAll('#tree .row').length > 1");
  out.leads.push(await run("return document.querySelector('#tree').innerText.includes('tower')"));
  await run("$('search').value = ''; $('search').dispatchEvent(new Event('input'))");
  await until("document.querySelector('#tree [data-key=scripts] .add')");
  await run("document.querySelector('#tree [data-key=scripts] .add').click()");
  await begun('Ring_Bell', 0);
  await until(`document.documentElement.dataset.shown === 'script:ring_bell.nss' && ${box}`);
  await calm();
  out.begun = await state();

  await run(`${box}.focus(); ${box}.setSelectionRange(${box}.value.indexOf('{') + 2, ${box}.value.lastIndexOf('}') + 1)`);
  await type('    Speak');
  await until("!document.querySelector('#read .offer').hidden");
  out.offered = await run("return [...document.querySelectorAll('#read .offer button')].map((one) => one.innerText)");
  await keys('Tab');
  await type('("Ding"');
  out.help = await run("return document.querySelector('#read .help b')?.innerText");
  await type(')');
  await keys('Enter');
  await keys('}'); // it goes back by itself to where the block begins
  out.typed = await state();
  await run(`${box}.setSelectionRange(${box}.value.length, ${box}.value.length)`);
  await shot('with_scripts_typed');
  await worked(() => keys('F7'));
  await until("document.querySelector('#read .faults button')");
  out.wrong = await state();
  await shot('with_scripts_wrong');
  await run("document.querySelector('#read .faults button').click()");
  out.marked = await run(`return ${box}.value.slice(${box}.selectionStart, ${box}.selectionEnd)`);
  await run(`const at = ${box}.value.indexOf('("Ding")') + 8; ${box}.focus(); ${box}.setSelectionRange(at, at)`);
  await type(';');
  await worked(() => run(`document.querySelector('#tree [data-key="talks"]').click(); document.querySelector('#tree [data-key="talk:talk.dlg"]').click()`)); // it is written when one goes on
  await until("document.documentElement.dataset.shown === 'talk:talk.dlg'");
  await calm();
  out.left = await run("const { read } = await import('./page/small.js'); return { ...await read('choices', 'code of ring_bell.nss'), undo: $('undo').title }");

  await run("document.querySelector('#read [data-way=\"1.1\"] span').click()");
  await until("document.querySelector('#right h2')?.innerText === 'Line 1.1'");
  await run("[...document.querySelectorAll('#right .tabs button')].find((one) => one.innerText === 'Text Appears When').click()");
  await run("[...document.querySelectorAll('#right .both button')].find((one) => one.innerText === 'New').click()");
  out.asks = await begun('may_leave');
  await until(`document.documentElement.dataset.shown === 'script:may_leave.nss' && ${box}`);
  await calm();
  out.condition = await state();
  await run(`${box}.focus(); ${box}.select()`);
  await type('int StartingConditional()\n{\n    SpeakString("Who goes there?");\n    return GetIsNight();\n}\n');
  await keys('F9'); // it is saved, compiled and played, without the game
  await until("document.querySelector('#read .trial .says')");
  const trial = () => run("return [...document.querySelectorAll('#read .trial li')].map((one) => one.innerText.trim())");
  out.tried = [await trial(), await run("return [...document.querySelectorAll('#read .trial label')].map((one) => one.innerText.trim())")];
  await run("document.querySelector('#read .trial label input').click()");
  await until("document.querySelector('#read .trial .good')");
  out.other = await trial();
  await shot('with_scripts_tried');
  await run("document.querySelector('#read .trial header button').click()");
  out.shut = await run("return document.querySelector('#read .trial').hidden");
  await run("[...document.querySelectorAll('#right .tabs button')].find((one) => one.innerText === 'Where it hangs').click()");
  await until("document.querySelector('#right .leaf button')");
  out.hangs = await run("return document.querySelector('#right .leaf').innerText");
  await run("[...document.querySelectorAll('#right .tabs button')].find((one) => one.innerText === 'Functions').click()");
  await run("const search = document.querySelector('.functions input'); search.value = 'speak string'; search.dispatchEvent(new Event('input'))");
  await until("document.querySelector('.functions summary')");
  out.found = await run("return document.querySelector('.functions summary').innerText");
  await shot('with_scripts_condition');
  const was = await run(`return ${box}.value`), whole = (text) => run(`${box}.focus(); ${box}.select(); document.execCommand('insertText', false, ${JSON.stringify(text)}); ${box}.setSelectionRange(0, 0)`);
  const field = (name, words) => run(`const one = document.querySelector('.inside [name=${name}]'); one.focus(); one.value = '${words}'; one.dispatchEvent(new Event('input'))`);
  const finder = (words) => run(`[...document.querySelectorAll('.inside button')].find((one) => one.innerText === '${words}').click()`);
  const counted = () => run("return document.querySelector('.inside .note').innerText");
  await whole('Greet("ding"); Say("DING");');
  await keys('f', 2);
  await field('find', 'ding');
  out.finds = await counted();
  await keys('Enter');
  await keys('Enter');
  out.nexts = await counted();
  await shot('with_scripts_find');
  await field('instead', 'dong');
  await keys('Enter'); // the marked one, and on to the other
  await keys('Enter');
  out.one = await run(`return ${box}.value`);
  await field('find', 'dong');
  await field('instead', 'ding');
  await finder('All');
  await field('find', 'Greet'); // with a capital it is only found so
  await field('instead', 'Hail');
  await finder('All');
  out.all = await run(`return ${box}.value`);
  await run(`${box}.focus(); document.execCommand('undo'); document.execCommand('undo')`);
  out.back = await run(`return ${box}.value`);
  await keys('Escape');
  await whole('    a();\n    b();');
  await run(`${box}.select()`);
  await keys('/', 2);
  out.remark = [await run(`return ${box}.value.trim()`)];
  await keys('/', 2);
  out.remark.push(await run(`return ${box}.value.trim()`));
  // marked lines keep to their words, and F2 goes from one to the next and around
  const marks = () => run("return [...document.querySelectorAll('#read .numbers .kept')].map((one) => one.innerText.trim())");
  const caret = () => run(`return ${box}.value.slice(0, ${box}.selectionStart).split('\\n').length`);
  await whole('one();\ntwo();\nthree();\nfour();');
  await run("document.querySelector('#read .numbers span:nth-child(2)').click()");
  await run(`${box}.focus(); ${box}.setSelectionRange(${box}.value.length, ${box}.value.length)`);
  await keys('F2', 2);
  out.marks = [await marks()];
  await keys('F2');
  out.leaps = [await caret()];
  await keys('F2');
  out.leaps.push(await caret());
  await run(`${box}.setSelectionRange(0, 0); document.execCommand('insertText', false, 'zero();\\n')`);
  out.marks.push(await marks());
  await shot('with_scripts_marks');
  await run("dispatchEvent(new Event('beforeprint'))");
  await call('Emulation.setEmulatedMedia', { media: 'print' });
  out.paper = await run("return [document.querySelector('#paper').innerText.trim(), $('desk').checkVisibility(), getComputedStyle(document.body).backgroundColor]");
  await shot('with_scripts_paper');
  await call('Emulation.setEmulatedMedia', { media: '' });
  await run("dispatchEvent(new Event('afterprint'))");
  out.paper.push(await run("return document.querySelector('#paper') === null"));
  await run("document.querySelector('#read .numbers span:nth-child(3)').click()");
  out.marks.push(await marks());
  await whole(was);

  await run("document.querySelector('#right .leaf button')?.click()");

  await run(`document.querySelector('#tree [data-key="script:ring_bell.nss"]')?.click() ?? document.querySelector('#tree [data-key=scripts]').click()`);
  await run(`document.querySelector('#tree [data-key="script:ring_bell.nss"]').click()`);
  await until("document.querySelector('#right h2')?.innerText === 'ring_bell'");
  await worked(() => run("[...document.querySelectorAll('#right .acts button')].find((one) => one.innerText === 'Take away').click()"));
  out.gone = await run(`return document.querySelector('#tree [data-key="script:ring_bell.nss"]') === null`);

  for (let n = 0; n < 12 && !await run("return $('undo').disabled"); n += 1) await worked(() => run("$('undo').click()"));
  out.undone = await run("return $('undo').disabled");
  return out;
});
