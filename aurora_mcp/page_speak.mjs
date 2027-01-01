// Somebody speaks into the box of a page instead of typing, in a real browser with a microphone that is made up. The preview page (kind: page), our own toolset or the window of the
// local agent: the microphone is the same in all three. See test_page.py, toolset/test_by_hand.py and window/test_window.py. The folder is that of tools/pretend_hex.py, where the answers of Hex lie
import { readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { drive, sleep } from './phone_browser.mjs';

const [pictures, url, kind, folder] = process.argv.slice(4);
const toolset = kind === 'toolset';
const box = toolset ? 'wish' : 'words';
const answers = (says) => writeFileSync(join(folder, 'answers.json'), JSON.stringify(says));
const asked = () => { try { return JSON.parse(readFileSync(join(folder, 'asked.json'), 'utf8')); } catch { return []; } };
const mic = `$('${box}').nextElementSibling`;

drive(async ({ call, run, until, shot, go, type }) => {
  const press = (words) => run(`[...document.querySelectorAll('.speakoffer button')].find((one) => one.textContent.startsWith('${words}')).click()`);
  const keys = async (...all) => { for (const key of all) for (const what of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type: what, key, code: key, ...({ Enter: { windowsVirtualKeyCode: 13, text: what === 'keyDown' ? '\r' : undefined }, Tab: { windowsVirtualKeyCode: 9 }, Escape: { windowsVirtualKeyCode: 27 } }[key]) }); };
  const looks = () => run(`const one = ${mic}; return { does: one.dataset.does, pressed: one.getAttribute('aria-pressed'), hidden: getComputedStyle(one).display === 'none', time: one.querySelector('time').textContent, said: $('${box}').value, on: document.activeElement === $('${box}') ? 'box' : document.activeElement === one ? 'microphone' : document.activeElement?.closest('.speakoffer') ? 'card' : document.activeElement?.tagName, notice: $('${kind === 'window' ? 'hint' : 'notice'}').textContent }`);
  const live = () => run('return window.streams.flatMap((one) => one.getTracks()).filter((one) => one.readyState === "live").length');
  const size = (width, height, mobile = false) => call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: pictures ? 2 : 1, mobile });
  const ready = async () => {
    await go(url);
    await until('document.documentElement?.dataset.ready');
    if (toolset && await run("return $('desk').hidden")) {
      await run("[...document.querySelectorAll('#first .rows button')].find((one) => one.innerText.startsWith('yard')).click()");
      await until("document.documentElement.dataset.shown === 'area:hall'");
    }
    if (toolset) await run("document.querySelector('#sides [data-side=palette]').click()");
    await until(`$('${box}').checkVisibility() && ${mic}?.matches('.speak')`);
  };
  /** Says something: listens until the made-up microphone was heard, and is written down */
  const speaks = async () => {
    await run(`${mic}.focus()`);
    await keys('Enter'); // a real key: a browser lets no page listen to how loud it is before somebody has touched it
    await until(`${mic}.dataset.does === 'hears' && Number(${mic}.style.getPropertyValue('--loud')) > 0.05`);
  };
  const written = async () => {
    await run(`${mic}.click()`);
    await until(`!${mic}.dataset.does`);
  };
  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await size(1280, 800);
  await call('Page.addScriptToEvaluateOnNewDocument', { source: `window.streams = []; window.patience = 30;
    { const real = navigator.mediaDevices?.getUserMedia.bind(navigator.mediaDevices); if (real) navigator.mediaDevices.getUserMedia = async (...all) => { await window.thinks; const one = await real(...all); window.streams.push(one); return one; };
      const mouse = window.matchMedia.bind(window); window.matchMedia = (what) => (what === '(any-pointer: fine)' ? { matches: !navigator.maxTouchPoints } : mouse(what)); }` }); // a computer of GitHub has no mouse
  await ready();
  const out = {};
  if (kind === 'window') { // a command that a hint names is a button, which puts it into the line
    out.command = await run(`const all = [...document.querySelectorAll('.command')]; all[0].click();
      const got = [all.map((one) => one.textContent), $('words').value, document.activeElement.id]; $('words').value = ''; $('words').oninput(); return got`);
    await shot('speak_window_command');
  }

  const card = () => run(`const at = document.querySelector('.speakoffer').getBoundingClientRect();
    return { words: [...document.querySelectorAll('.speakoffer :is(h3, p, button)')].map((one) => one.textContent), seen: at.left >= 0 && at.top >= 0 && at.right <= innerWidth && at.bottom <= innerHeight }`);
  await run(`$('${box}').focus()`);
  await until("document.querySelector('.speakoffer')"); // nobody has pressed anything: the page asks by itself
  out.itself = { ...await looks(), ...await card() };
  await shot(`speak_${kind}_itself`);
  await press('Not now');
  await until("!document.querySelector('.speakoffer')");
  out.itself.notice = (await looks()).notice;
  for (; (await run("return (await (await fetch('speak')).json()).choice")) !== 'later'; await sleep(50)) ; // the page doesn't wait until that is kept
  await ready();
  await until(`!${mic}.hidden`); // nothing is fetched yet, and it is there all the same
  await sleep(1500); // longer than it waits before it asks
  out.once = await run("return { ...await (await fetch('speak')).json(), card: Boolean(document.querySelector('.speakoffer')) }");
  await run(`${mic}.focus()`);
  await keys('Enter');
  await until("document.querySelector('.speakoffer')");
  out.offer = { ...await looks(), ...await card() };
  await shot(`speak_${kind}_offer`);
  await keys('Escape');
  out.later = { ...await looks(), card: await run("return Boolean(document.querySelector('.speakoffer'))") };
  await run(`${mic}.click()`);
  await until("document.querySelector('.speakoffer')");
  await press('Yes');
  await until(`${mic}.title.includes('10 of 35 MB')`);
  out.comes = await looks();
  await shot(`speak_${kind}_comes`);
  answers({ says: 'two old sailors' });
  rmSync(join(folder, 'hex'), { recursive: true });
  await until(`!${mic}.dataset.does`);
  out.here = await looks();

  await run(`$('${box}').focus()`);
  await type('Put  at the window');
  await run(`$('${box}').setSelectionRange(4, 4)`);
  await keys('Tab'); // by keys alone
  out.tab = (await looks()).on;
  await speaks();
  if (pictures) await until(`${mic}.querySelector('time').textContent === '0:02'`); // so that the picture shows what the seconds look like
  out.hears = { ...await looks(), live: await live(), border: await run(`return getComputedStyle(${mic}).backgroundColor`) };
  await shot(`speak_${kind}_hears`);
  await keys('Enter');
  await until(`!${mic}.dataset.does`);
  out.written = { ...await looks(), live: await live(), asked: asked().at(-1) };
  await shot(`speak_${kind}_written`);
  await run("document.execCommand('undo')");
  out.undone = (await looks()).said;

  await run(`$('${box}').value = ''; window.thinks = new Promise((done) => { window.agrees = done; }); ${mic}.focus()`);
  await keys('Enter');
  await until(`${mic}.dataset.does`); // the browser asks, and the user reads that first
  out.asks = { ...await looks(), live: await live(), border: await run(`return getComputedStyle(${mic}).backgroundColor`) };
  await run('window.agrees()');
  await until(`${mic}.dataset.does === 'hears'`);
  await keys('Escape');
  out.forgotten = { ...await looks(), live: await live(), asked: asked().length };
  answers({ fails: 'No model is chosen' });
  await speaks();
  await written();
  out.fails = await looks();
  answers({ says: '' });
  await speaks();
  await written();
  out.nothing = await looks();
  answers({ says: 'word '.repeat(await run(`return $('${box}').maxLength / 4`)).trim() });
  await speaks();
  await written();
  out.much = { ...await looks(), most: await run(`return $('${box}').maxLength`) };
  await run(`$('${box}').value = ''`);

  if (toolset) { // a question in words
    answers({ says: 'a mill by the river' });
    await run("document.activeElement.blur(); import('./page/newarea.js').then(({ newArea }) => newArea()).then((said) => { window.answered = said; })");
    await until("$('ask').open && $('ask').querySelector('.speak:not([hidden])')");
    out.question = await run("return [...$('ask').querySelectorAll('.speak')].map((one) => [one.previousElementSibling.name, one.previousElementSibling.getAttribute('aria-label')])");
    const words = "$('ask').querySelector('textarea[name=rooms]')";
    await run(`${words}.nextElementSibling.click()`);
    await until(`${words}.nextElementSibling.dataset.does === 'hears'`);
    out.question.push(await run(`const said = $('ask').querySelector('.speaksaid'), at = said.getBoundingClientRect(); return [said.textContent, document.elementFromPoint(at.left + 9, at.top + 9) === said]`));
    await shot(`speak_${kind}_question`);
    await run(`${words}.nextElementSibling.click()`);
    await until(`${words}.value`);
    out.question.push(await run(`return ${words}.value`));
    await run(`${words}.nextElementSibling.click()`);
    await until(`${words}.nextElementSibling.dataset.does === 'hears'`);
    await keys('Escape'); // forgets what is said, and leaves the question open
    out.question.push(await run("return $('ask').open"), await live());
    await run("[...$('ask').querySelectorAll('button')].find((one) => one.textContent === 'Not now').click()");
  }

  rmSync(join(folder, 'answers.json'), { maxRetries: 50, retryDelay: 100 });
  await speaks(); // it has gone meanwhile, and the page hears that with the first recording
  await written();
  out.gone = await looks();
  await run(`${mic}.click()`);
  await until("document.querySelector('.speakoffer')");
  await press('No,');
  await until(`${mic}.hidden`);
  out.no = await looks();
  if (toolset) {
    for (; !/voice input: off/.test(readFileSync(join(folder, 'settings.txt'), 'utf8')); await sleep(50)) ; // the page doesn't wait for that, and nor does the user
    rmSync(join(folder, 'settings.txt'), { maxRetries: 50, retryDelay: 100 }); // the options of the engine are kept there, too, and it may be reading them just now. Here it has a file of its own
    await run("$('ask').showModal(); $('ask').close()"); // the options are such a window, and it looks anew when they close
  } else if (kind === 'window') {
    await run(`$('${box}').value = '/speak on'; $('say').requestSubmit()`);
  } else {
    await until("document.querySelector('#switches button')?.getAttribute('aria-checked') === 'false'"); // it knows of the no, too
    await run("document.querySelector('#switches button').click()");
  }
  await until(`!${mic}.hidden`);
  out.back = await looks();

  // Hex itself goes
  const right = () => run(`${mic}.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true }))`);
  answers({ says: 'a tavern' });
  rmSync(join(folder, 'hex'), { recursive: true, force: true, maxRetries: 50, retryDelay: 100 });
  if (!await run(`return ${mic}.dataset.does`)) { // else it is on its way since the switch was turned on, and the page looks by itself
    await run(`${mic}.click()`); // the page looks once more, and it is there by now
    await until(`${mic}.dataset.does === 'hears'`);
    await keys('Escape');
  }
  await until(`!${mic}.dataset.does`);
  await right();
  await until("document.querySelector('.speakoffer .also')");
  out.leave = { ...await looks(), ...await card(), also: await run("return document.querySelector('.speakoffer .also').textContent"), ticked: await run("return document.querySelector('.speakoffer input').checked") };
  await shot(`speak_${kind}_leave`);
  await press('No,');
  out.leave.kept = await run("return !document.querySelector('.speakoffer') && (await (await fetch('speak')).json()).here");
  if (toolset) { // the options have it, too
    await run("import('./page/options.js').then(({ options }) => options())");
    await until("[...$('ask').querySelectorAll('button')].some((one) => one.textContent === 'Remove Hex')");
    await run("const one = [...$('ask').querySelectorAll('button')].find((its) => its.textContent === 'Remove Hex'); one.scrollIntoView({ block: 'center' }); one.click()");
    await until("$('ask').querySelector('.speakoffer .also')");
    out.options = await card();
    await shot(`speak_${kind}_options`);
    await press('No,');
    await run("$('ask').close()");
  }
  await right();
  await until("document.querySelector('.speakoffer .also')");
  await run("document.querySelector('.speakoffer input').click()");
  await press('Yes, remove');
  await until(`${mic}.title.startsWith('The uninstaller of Hex is open')`);
  out.leaves = await run(`return ${mic}.title`);
  rmSync(join(folder, 'answers.json'), { maxRetries: 50, retryDelay: 100 });
  rmSync(join(folder, 'hex'), { recursive: true, maxRetries: 50, retryDelay: 100 });
  await until(`!${mic}.dataset.does`);
  out.left = { ...await looks(), tip: await run(`return ${mic}.title`), card: await run("return Boolean(document.querySelector('.speakoffer'))") };

  if (kind === 'page') {
    await size(390, 760, true);
    await call('Emulation.setTouchEmulationEnabled', { enabled: true });
    await go(url);
    await until('document.documentElement?.dataset.ready');
    out.phone = await run("return document.querySelectorAll('.speak:not([hidden])').length");
  }
  return out;
});
