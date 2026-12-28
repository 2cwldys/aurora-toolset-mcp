// Somebody chooses from a list where a door leads. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, opens, worked, begin } = atHand({ call, run, shot }, 'with_leads');
  const out = {};
  await begin(process.argv[5]);
  await run("if (!document.querySelector('#tree [data-key^=\"thing:hall/door/\"]')) document.querySelector('#tree [data-key=\"in:hall/door\"]').click()");
  const asks = async (n) => {
    await opens(`thing:hall/door/${n}`, 'Basic');
    await run("[...document.querySelectorAll('#right .acts button')].find((one) => one.innerText === 'Leads to').click()");
    await until("$('ask').open && document.querySelector('#ask .picks button')");
  };
  const now = () => run("return document.querySelector('#ask .picks [aria-pressed=true] span')?.innerText ?? ''");
  await asks(0);
  out.title = await run("return document.querySelector('#ask h2').innerText");
  out.rows = await run("return [...document.querySelectorAll('#ask .picks button span')].map((one) => one.innerText)");
  out.where = await run("return [...document.querySelectorAll('#ask .picks button i')].map((one) => one.innerText)");
  out.before = await now();
  const door = "[...document.querySelectorAll('#ask .picks button')].find((one) => one.querySelector('i').innerText.includes('leads nowhere'))";
  out.chosen = await run(`return ${door}.querySelector('span').innerText`);
  await shot('with_leads_asks');
  await worked(() => run(`${door}.click()`));
  out.undo = await run("return $('undo').title");
  await asks(0);
  out.after = await now();
  await run("$('ask').close()");
  await asks(1);
  out.other = await run("return document.querySelector('#ask .picks [aria-pressed=true] i')?.innerText ?? ''");
  await run("$('ask').close()");
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  return out;
});
