// Somebody writes words that float over a chest when a player clicks it. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, opens, worked, begin } = atHand({ call, run, shot }, 'with_overit');
  const out = {}, chest = 'thing:hall/placeable/1', box = "document.querySelector('#right [data-label=\"Popup Text\"]')";
  await begin(process.argv[5]);
  await run(`if (!document.querySelector('#tree [data-key="${chest}"]')) document.querySelector('#tree [data-key="in:hall/placeable"]').click()`);
  // the right mouse button on it, and then what the list says
  const listed = async () => {
    await calm();
    await run(`document.querySelector('#tree [data-key="${chest}"]').dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, clientX: 200, clientY: 300 }))`);
    await until("[...document.querySelectorAll('button')].some((one) => one.checkVisibility() && one.innerText.startsWith('Words over it'))");
    return "[...document.querySelectorAll('button')].find((one) => one.checkVisibility() && one.innerText.startsWith('Words over it'))";
  };
  await opens(chest);
  await run(`${await listed()}.click()`);
  await until(`document.activeElement === ${box}`);
  out.before = await run(`return ${box}.value`);
  await worked(() => run(`const at = ${box}; at.value = 'The mill is closed.'; at.dispatchEvent(new Event('change'))`));
  await opens(chest);
  out.row = await run(`return ${await listed()}.innerText`);
  await shot('with_overit_listed');
  await call('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape' });
  out.after = await run(`return ${box}?.value ?? 'gone'`);
  out.undo = await run("return $('undo').title");
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  return out;
});
