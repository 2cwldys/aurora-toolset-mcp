// The Help button: a field that finds the pages of the wiki while somebody types, with a slip in the word, too. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, begin } = atHand({ call, run, shot }, 'with_help');
  await begin(process.argv[5]);
  await run("[...document.querySelectorAll('header button, #bar button, button')].find((one) => one.innerText.trim() === 'Help').click()");
  await until("document.activeElement?.tagName === 'INPUT' && document.activeElement.closest('dialog')");
  await call('Input.insertText', { text: 'tavren' });
  await until("document.activeElement.closest('dialog').querySelector('a')");
  await shot('with_help');
  return { found: await run("return [...document.activeElement.closest('dialog').querySelectorAll('a')].map((one) => [one.innerText, one.href, one.target])") };
});
