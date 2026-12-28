// Playing a module with others: with NWSync, with DeltaPatcher and on a server of one's own. Each writes its folder, and says step by step what is left. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, begin, screen } = atHand({ call, run, shot }, 'with_together');
  const out = {};
  const press = async (words, where = '#ask') => { const its = `[...document.querySelectorAll('${where} button')].find((one) => (one.querySelector('b') ?? one).innerText === '${words}')`; await until(its); await run(`${its}.click()`); };
  const seen = () => run(`const box = document.querySelector('#ask .told'); return { steps: [...box.querySelectorAll('li')].map((one) => one.innerText), heads: [...box.querySelectorAll('h3')].map((one) => one.innerText),
    lines: [...box.querySelectorAll('pre')].map((one) => one.innerText), all: box.innerText, links: [...box.querySelectorAll('a')].map((one) => one.href), wide: $('ask').scrollWidth <= $('ask').clientWidth }`);
  const asked = async (name) => { await run("document.querySelector('#ask .answer').replaceChildren()"); await press(name, '#ask .acts'); await until("document.querySelector('#ask .told') && !$('work').classList.contains('busy')"); return seen(); };
  await begin(url);
  await run("$('file').click()");
  await press('Play it with others', '#ask .ways');
  await press('With NWSync', '#ask .ways');
  await until("document.querySelector('#ask .acts')");
  out.without = await asked('Get it ready');
  await run("document.querySelector('#ask input').value = 'https://files.example.org/yard'");
  out.nwsync = await asked('Get it ready');
  await shot('with_together');
  out.looked = await asked("It doesn\\'t work");
  out.tidy = await asked('Clean it up');
  await press('Back', '#ask .answers');
  await press('With DeltaPatcher', '#ask .ways');
  await until("document.querySelector('#ask h2').innerText.includes('DeltaPatcher')");
  out.patcher = await asked('Get it ready');
  await press('Back', '#ask .answers');
  await press('A server of your own on Linux', '#ask .ways');
  await until("document.querySelector('#ask h2').innerText.includes('server')");
  await run("const [name, players, port] = document.querySelectorAll('#ask input'); name.value = 'Old Harbor'; players.value = 30; port.value = 5122");
  out.server = await asked('Get it ready');
  await shot('with_together_server');
  await press('What is wrong?', '#ask .acts');
  await until("document.querySelector('#ask textarea').offsetParent"); // the field for the log comes with the first press
  await run("document.querySelector('#ask textarea').value = \"E [10:00:00] [NWNX_Core] [ScriptAPI.cpp:78] Plugin 'NWNX_Rename' is not loaded but NWScript 'greet' tried to call function 'SetPCNameOverride'.\"");
  out.log = await asked('What is wrong?');
  await screen(true);
  out.phone = (await seen()).wide;
  await shot('with_together_phone');
  return out;
});
