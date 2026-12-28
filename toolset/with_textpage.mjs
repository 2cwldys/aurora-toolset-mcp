// A conversation goes out as a text and comes in again, with other words and new lines, as one step. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, begin } = atHand({ call, run, shot }, 'with_textpage');
  const out = {};
  const lines = () => run("return [...document.querySelectorAll('#read .line')].map((one) => `${one.dataset.way} ${one.querySelector('span').innerText}`)");
  const german = async () => {
    await run("const one = document.querySelector('#ask .textways select'); one.value = 'German'; one.dispatchEvent(new Event('change'))");
    await until("document.querySelector('#ask a[download]').download === 'the_bed German.txt'");
    return run("return fetch(document.querySelector('#ask a[download]').href).then((got) => got.text())");
  };
  const opened = async () => {
    await run("[...document.querySelectorAll('#read .acts button')].find((one) => one.innerText === 'As a text').click()");
    await until("$('ask').open && document.querySelector('#ask a[download]')");
    return run("const link = document.querySelector('#ask a[download]'); return fetch(link.href).then((got) => got.arrayBuffer()).then((data) => ({ name: link.download, bytes: [...new Uint8Array(data).slice(0, 3)], text: new TextDecoder().decode(data) }))");
  };
  const readIn = (text) => worked(() => run(`const pick = document.querySelector('#ask [type=file]'), all = new DataTransfer(); all.items.add(new File([${JSON.stringify(text)}], 'bed.txt', { type: 'text/plain' })); pick.files = all.files; pick.dispatchEvent(new Event('change'))`));

  await begin(process.argv[5]);
  await run(`document.querySelector('#tree [data-key="talks"] .add').click()`);
  await until("$('ask').open && document.querySelector('#ask [name=text]')");
  await run("document.querySelector('#ask [name=name]').value = 'The bed'; document.querySelector('#ask [name=text]').value = 'Welcome! A bed?'");
  await worked(() => run("document.querySelector('#ask .first').click()"));
  await until("document.documentElement.dataset.shown === 'talk:the_bed.dlg'");
  await calm();
  out.begun = await run("return $('notice').textContent");
  out.gone = await opened();
  await readIn(`${out.gone.text.replace('A bed?', 'Do you want a bed?')}    [1.1] > Yes, please.\r\n        [1.1.1] Sleep well.\r\n    [1.2] > No.\r\n        [1.2.1] Then farewell,\r\n        and mind the step.\r\n`);
  await until("document.querySelectorAll('#read .line').length === 5");
  await calm();
  out.lines = await lines();
  out.told = await run("return $('notice').textContent");
  out.undo = await run("return $('undo').title");
  out.again = (await opened()).text;
  await shot('with_textpage_1');
  out.german = { gone: await german() }; // for a translator, and back again. Whoever plays in English reads what they read before
  await readIn(out.german.gone.replace('Sleep well.', 'Schlaf gut.').replace('Yes, please.', 'Ja, bitte.'));
  Object.assign(out.german, { told: await run("return $('notice').textContent"), lines: await lines() });
  await opened();
  out.german.again = await german();
  await shot('with_textpage_2');
  await run("[...document.querySelectorAll('#ask .answers button')].at(-1).click()");
  await worked(() => run("$('undo').click()"));
  await opened();
  await run("[...document.querySelectorAll('#ask .answers button')].at(-1).click()");
  await worked(() => run("$('undo').click()"));
  await until("document.querySelectorAll('#read .line').length === 1");
  out.back = await lines();
  await calm();
  await opened();
  await run("window.said = ''; new MutationObserver(() => { window.said ||= $('notice').classList.contains('bad') ? $('notice').textContent : ''; }).observe($('notice'), { attributes: true, childList: true, subtree: true, characterData: true })");
  await readIn('A letter to my aunt');
  await until('window.said');
  out.wrong = await run('return window.said');
  out.still = await lines();
  return out;
});
