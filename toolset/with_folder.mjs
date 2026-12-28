// Somebody saves the module as a folder for git, and somebody else changes a file in it, as git brings it. Then both change the same. In the end a new module is made out of the folder. In a real browser without a window, see
// test_by_hand.py
import { mkdtemp, readFile, readdir, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, worked, begin } = atHand({ call, run, shot }, 'with_folder');
  const out = {};
  const button = (words) => run(`[...document.querySelectorAll('#ask button')].find((one) => (one.querySelector('b') ?? one).innerText === ${JSON.stringify(words)}).click()`);
  const headed = (words) => until(`$('ask').open && $('ask').querySelector('h2').innerText === ${JSON.stringify(words)}`);
  const told = () => run("return [...document.querySelectorAll('#ask > p, #ask .since p')].map((one) => one.innerText)");
  const window_ = async () => {
    await run("$('file').click()");
    await until("$('ask').open && document.querySelector('.ways')");
    await button('A folder for git');
    await headed('A folder for git');
    return told();
  };
  const titled = (words) => until(`$('title').innerText === ${JSON.stringify(words)}`);
  /** Somebody else gives the hall another name, and git brings it */
  const hall = () => join(out.folder, 'src', 'areas', 'hall.are.json');
  const theirs = async (from, to, more = (text) => text) => {
    const text = await readFile(hall(), 'utf8'), other = more(text.replace(`{"0": "${from}"}`, `{"0": "${to}"}`));
    await writeFile(hall(), other);
    return text !== other;
  };
  await begin(process.argv[5]);
  out.first = await window_();
  out.folder = await run("return document.querySelector('#ask .named input').value");
  await button('Save it there');
  await headed('It is written');
  out.written = await told();
  out.files = (await readdir(join(out.folder, 'src'), { recursive: true })).map((one) => one.replaceAll('\\', '/')).filter((one) => /\.\w+$/.test(one)).sort();
  await button('Good');

  out.changed = await theirs('Hall', 'Long Hall');
  out.news = await window_();
  await shot('with_folder');
  await button('Take in what is new there');
  await headed('It is taken in');
  out.taken = await told();
  await button('Good');
  await titled('Long Hall');
  await worked(() => run("$('undo').click()"));
  await titled('Hall');
  out.undone = await window_();
  await button('Take in what is new there');
  await headed('It is taken in');
  await button('Good');
  await titled('Long Hall');

  await theirs('Long Hall', 'Dark Hall', (text) => text.replace(/("Comments": \{"type": "\w+", "value": )"[^"]*"/, '$1"Hers: the roof leaks"'));
  await worked(() => run("const its = [...document.querySelectorAll('#right input')].find((one) => one.value === 'Long Hall'); its.value = 'Bright Hall'; its.dispatchEvent(new Event('change', { bubbles: true }))"));
  await titled('Bright Hall');
  out.both = await window_();
  await button('Save it there');
  await headed('Somebody else was there');
  out.stopped = await told();
  await button('Take theirs in first');
  await headed('Both of you have changed the same');
  out.asked = await run("return [...document.querySelectorAll('#ask .sides')].map((one) => one.innerText.replace(/\\s+/g, ' ').trim())");
  await shot('with_folder_both');
  await call('Emulation.setDeviceMetricsOverride', { width: 390, height: 780, deviceScaleFactor: 2, mobile: true });
  await until("innerWidth === 390");
  out.narrow = await run("return [...document.querySelectorAll('#ask .sides label, #ask .answers button')].map((one) => one.getBoundingClientRect()).map(({ left, right, height }) => left >= 0 && right <= 390 && height >= 44)");
  await shot('with_folder_narrow');
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  await until("innerWidth === 1280");
  await button('Take it in like that'); // yours is chosen
  await headed('It is taken in');
  out.joined = await told();
  await button('Save it there');
  await headed('It is written');
  await button('Good');
  await titled('Bright Hall');
  out.together = (await readFile(hall(), 'utf8')).match(/Bright Hall|Hers: the roof leaks/g);
  out.after = await window_();
  await button('Back');
  await until("document.querySelector('.ways')");
  await run("$('ask').close()");

  await theirs('Bright Hall', 'Dark Hall');
  await worked(() => run("const its = [...document.querySelectorAll('#right input')].find((one) => one.value === 'Bright Hall'); its.value = 'Small Hall'; its.dispatchEvent(new Event('change', { bubbles: true }))"));
  await titled('Small Hall');
  await window_();
  await button('Take in what is new there');
  await headed('Both of you have changed the same');
  await run("document.querySelector('#ask .sides [value=theirs]').click()");
  await button('Take it in like that');
  await headed('It is taken in');
  await button('Good');
  await titled('Dark Hall');

  // a repository that lies somewhere else: the person is asked, and only for that folder
  const away = await mkdtemp(join(tmpdir(), 'far_away_')), far = join(away, 'our module');
  await window_();
  await run(`const its = document.querySelector('#ask .named input'); its.value = ${JSON.stringify(far)}; its.dispatchEvent(new Event('input', { bubbles: true }))`);
  await button('Save it there');
  await until("$('ask').open && [...document.querySelectorAll('#ask .answers button')].some((one) => one.innerText === 'Always this folder')");
  out.may = await run("return $('ask').querySelector('p').innerText");
  await button('Only now');
  await headed('It is written');
  out.far = (await readdir(far)).sort();
  out.new = await told();
  await rm(away, { recursive: true, force: true });
  await button('Good');

  await window_();
  await button('A new module out of it');
  await headed('A new module out of the folder');
  await run("document.querySelector('#ask .named input').value = 'second_yard'");
  await button('Make it');
  await until("!$('ask').open && $('module').innerText.includes('second_yard')");
  out.second = await run("return $('module').innerText");
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  return out;
});
