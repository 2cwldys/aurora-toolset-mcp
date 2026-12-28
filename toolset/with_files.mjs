// Somebody changes a chest's name, looks what has changed, goes back, saves all of it under another name, and packs an area as an .erf that the new module takes. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, begin } = atHand({ call, run, shot }, 'with_files');
  const out = {};
  const button = (words) => run(`[...document.querySelectorAll('#ask button')].find((one) => (one.querySelector('b') ?? one).innerText === ${JSON.stringify(words)}).click()`);
  const file = async (words) => {
    await run("$('file').click()");
    await until("$('ask').open && document.querySelector('.ways')");
    if (!words) return;
    await button(words);
    await until(`$('ask').open && $('ask').querySelector('h2').innerText === ${JSON.stringify(words)}`);
  };
  const lines = () => run("return [...document.querySelectorAll('#ask .since p')].map((one) => one.innerText)");
  const ready = () => until("!document.querySelector('#ask .answers .first').disabled");
  const titled = () => run("return $('title').innerText");
  await begin(process.argv[5]);
  await file();
  await shot('with_files_1');
  await button('Close');
  await worked(() => run("const its = [...document.querySelectorAll('#right input')].find((one) => one.value === 'Hall'); its.value = 'Great Hall'; its.dispatchEvent(new Event('change', { bubbles: true }))"));
  await file('How it was earlier');
  await run("[...document.querySelectorAll('#ask .pick button')].at(-1).click()");
  await ready();
  out.since = await lines();
  await shot('with_files_2');
  await worked(() => button('Go back to that'));
  await until("$('title').innerText === 'Hall'");
  out.back = [await titled(), await run("return $('notice').innerText")];

  await file('Compile all scripts');
  await until("$('ask').open && document.querySelector('#ask .word')?.innerText.includes('in order')");
  out.compiled = await run("return $('ask').querySelector('.word').innerText");
  await shot('with_files_5');
  await button('Good');
  await calm();

  await file('What nobody uses');
  await until("$('ask').open && $('ask').querySelector('h2').innerText === 'What nobody uses'");
  out.idle = await run("return [...document.querySelectorAll('#ask .pick button')].map((one) => [one.dataset.value, one.querySelector('span').innerText])");
  await shot('with_files_6');
  await run("document.querySelector('#ask .pick [data-value=\"script:old_idea.nss\"]').click()");
  await until("document.documentElement.dataset.shown === 'script:old_idea.nss' || document.querySelector('#tree [aria-selected=true]')?.dataset.key === 'script:old_idea.nss'");
  await calm();
  out.lone = await run("return $('ask').open");

  await file('Give away as an .erf');
  await run("document.querySelector('#ask .pick [data-value=\"hall.are\"]').click()");
  await ready();
  await shot('with_files_3');
  await button('Go on');
  await until("document.querySelector('#ask .named input')");
  out.called = await run("return document.querySelector('#ask .named input').value");
  await button('Write it');
  await until("$('ask').open && $('ask').querySelector('h2').innerText === 'It is written'");
  out.written = await run("return $('ask').querySelector('.word').innerText");
  await button('Good');

  await file('Pack it for players');
  out.pack = await run("return [...document.querySelectorAll('#ask .takes')].map((one) => one.innerText.trim())");
  await run("document.querySelector('#ask input').value = '0.9'; document.querySelector('#ask textarea').value = 'For two bold ones.'");
  await shot('with_files_pack');
  await button('Pack it');
  await until("$('ask').open && /^It is packed/.test($('ask').querySelector('h2').innerText)");
  out.packed = await run("return $('ask').innerText");
  await shot('with_files_packed');
  await button('Good');
  await file('Save under another name');
  await run("document.querySelector('#ask .named input').value = 'Yard by night'");
  await button('Save it');
  await until("$('module').textContent.includes('Yard by night')");
  await calm();
  await file('Bring in an .erf');
  await run("document.querySelector('#ask .pick [data-value=\"hall\"]').click()");
  await ready();
  out.holds = await lines();
  await shot('with_files_4');
  await button('Back');
  await until("document.querySelector('.ways')");
  await button('Another module');
  await until("!$('first').hidden");
  await calm();
  out.modules = await run("return [...document.querySelectorAll('#first .rows b')].map((one) => one.firstChild.data)");
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  return out;
});
