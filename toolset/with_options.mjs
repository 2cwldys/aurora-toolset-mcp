// Somebody says in the window how the program shall behave: it is kept at once, what an agent may not take back stands fast, and the next look shows it. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, begin } = atHand({ call, run, shot }, 'with_options');
  const out = {};
  const press = (words, where) => run(`[...document.querySelectorAll('${where} button')].find((one) => one.innerText.startsWith('${words}')).click()`);
  const opened = async () => {
    await press('File', '#bar');
    await until("$('ask').open && document.querySelector('#ask .ways')");
    await press('Options', '#ask .ways');
    await until("document.querySelector('#ask .options label')");
  };
  const row = (name) => run(`const box = document.querySelector('#ask .options [name="${name}"]'); return [box.value, box.disabled, box.closest('label').querySelector('small').innerText]`);
  const choose = async (name, value) => {
    await run(`const box = document.querySelector('#ask .options [name="${name}"]'); box.value = '${value}'; box.dispatchEvent(new Event('change'))`);
    await calm();
  };
  await begin(process.argv[5]);
  await opened();
  out.many = await run("return document.querySelectorAll('#ask .options label').length");
  out.before = await row('web');
  await choose('web', 'offline');
  await until("$('notice').textContent === 'Web: offline'");
  out.after = await row('web');
  out.folder = await row('game folder');
  await shot('with_options_1');
  await choose('yes', 'button');
  await until("$('notice').textContent === 'Yes: button'");
  await run("[...document.querySelectorAll('#ask .answers button')].at(-1).click()");
  await opened();
  out.again = [await row('web'), await row('yes')];
  await choose('preview', 'off'); // then there would be no button to click
  await until("$('notice').classList.contains('bad')");
  out.wrong = [await run("return $('notice').textContent"), (await row('preview'))[0]];
  return out;
});
