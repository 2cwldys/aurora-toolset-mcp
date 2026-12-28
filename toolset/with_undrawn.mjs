// A module is opened in a browser that can't draw just then, and can a while later. See test_by_hand.py
import { BLIND, drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, begin } = atHand({ call, run, shot }, 'with_undrawn');
  await call('Page.addScriptToEvaluateOnNewDocument', { source: BLIND });
  await call('Network.enable');
  await call('Network.setBlockedURLs', { urls: ['*page/tree.js*'] });
  const opened = begin(process.argv[5]);
  await until("location.protocol === 'http:' && sessionStorage.getItem('tries')");
  await call('Network.setBlockedURLs', { urls: [] });
  await until("$('notice')?.textContent.startsWith('Your browser')");
  const says = await run("return $('notice').textContent");
  await run('window.blind = false');
  await opened;
  return { says, tries: true, shown: await run('return document.documentElement.dataset.shown'), notice: await run("return $('notice').classList.contains('on')") };
});
