// The toolset on a phone. In the window somebody presses "On my phone", their phone opens what the code says, and both show the same module: what one of them changes is on the other one. The agent shows a cook, she is
// looked at and made on the phone. Then the way in is shut. The browser here is the window first and the phone afterwards, and this script stays at the window meanwhile. See test_by_hand.py
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';
import { Engine } from './engine.mjs';

const [url, command, where] = process.argv.slice(5);
const agent = new Engine(JSON.parse(command), { env: { AURORA_HAND: '', AURORA_TRIAL: '', AURORA_PREVIEW: 'address' } });

drive(async ({ call, run, shot, go }) => {
  const { until, calm, begin, screen } = atHand({ call, run, shot }, 'with_onphone');
  const out = {}, told = [];
  const news = await fetch(`${url}news?page=script`); // the window stays open while the browser is the phone
  (async () => { for await (const part of news.body.pipeThrough(new TextDecoderStream())) told.push(...part.split('\n').filter((one) => one.startsWith('data: ')).map((one) => JSON.parse(one.slice(6)))); })().catch(() => {});
  const asWindow = (place, what) => fetch(`${url}${place}`, { method: 'POST', headers: { Origin: new URL(url).origin }, body: JSON.stringify(what) }).then((got) => got.json());
  const press = async (words) => { const its = `[...document.querySelectorAll('#ask button')].find((one) => (one.querySelector('b') ?? one).innerText === '${words}')`; await until(its); await run(`${its}.click()`); };
  const says = async (title) => { await until(`document.querySelector('#ask h2')?.innerText === '${title}'`); return run("return $('ask').innerText"); };
  const names = () => run("return [...document.querySelectorAll('#tree .row')].filter((one) => one.dataset.key?.startsWith('thing:hall/')).map((one) => one.textContent.trim())");
  const unfold = async () => { for (const kind of ['placeable', 'creature']) await run(`document.querySelector('[data-key="in:hall/${kind}"]').click()`); };
  const heard = async (what) => { for (let n = 0; n < 600 && !told.some(what); n += 1) await sleep(50); if (!told.some(what)) throw new Error(`The window never heard of it: ${JSON.stringify(told.slice(-5))}`); };
  const inside = async (what) => {
    const { frameTree } = await call('Page.getFrameTree');
    const { executionContextId } = await call('Page.createIsolatedWorld', { frameId: frameTree.childFrames[0].frame.id });
    return (await call('Runtime.evaluate', { contextId: executionContextId, expression: `(() => { ${what} })()`, returnByValue: true })).result?.value;
  };

  await begin(url);
  out.hidden = await run("return !$('phone').checkVisibility()");
  await run("$('file').click()");
  await press('On my phone');
  out.asks = await says('On my phone');
  await shot('with_onphone_asks');
  await press('Show the code');
  await until("document.querySelector('#ask .scans svg')");
  out.code = await says('On my phone');
  out.bar = await run("return $('phone').checkVisibility()");
  await shot('with_onphone_code');
  const { x, y, width, height } = await run("const { x, y, width, height } = document.querySelector('#ask .scans svg').getBoundingClientRect(); return { x, y, width, height }");
  out.scan = (await call('Page.captureScreenshot', { format: 'png', clip: { x, y, width, height, scale: 4 } })).data; // as a camera sees it: what the styles of the page do to it counts, too
  const address = await run("return document.querySelector('#ask .address').innerText");

  await screen(true);
  await go(address);
  await until("document.documentElement?.dataset.ready && document.documentElement.dataset.shown === 'area:hall'");
  await calm();
  out.phone = { own: (await run('return location.pathname')) !== new URL(url).pathname, bar: await run("return $('phone').checkVisibility()"), microphones: await run("return [...document.querySelectorAll('.speaks')].filter((one) => one.checkVisibility()).length"), wide: await run('return document.documentElement.scrollWidth <= innerWidth') };
  await heard((one) => one.home?.phones.length === 1);
  await shot('with_onphone_phone');
  await run("$('file').click()");
  await until("$('ask').open");
  out.files = await run("return [...document.querySelectorAll('#ask .ways b')].map((one) => one.innerText)");
  await press('Close');
  await unfold();
  await calm();
  out.before = await names();

  await run("document.querySelector('#tree [data-key=\"thing:hall/placeable/0\"]').click()");
  await until("document.querySelector('.fields [data-label=\"Name\"]')?.value === 'Chest'");
  await calm();
  await run("const one = document.querySelector('.fields [data-label=\"Name\"]'); one.value = 'Chest of the phone'; one.dispatchEvent(new Event('change', { bubbles: true }))");
  await heard((one) => one.renewed);
  await calm();
  if (!(await names()).some((one) => one.includes('Chest of the phone'))) throw new Error(`The tree says: ${JSON.stringify(await names())}`);
  await calm();

  await run("document.querySelector('#parts [data-part=right]').click()");
  await until("document.querySelector('.fields [data-label=\"Name\"]')?.checkVisibility()");
  await run("const one = document.querySelector('.fields [data-label=\"Name\"]'); one.focus(); one.value = 'half a wor'");
  const { tool, given } = await (await fetch(`${url}read/settings/${encodeURIComponent('thing:hall/placeable/1')}`)).json();
  out.window = await asWindow('call', { tool, given: { ...given, values: { Name: 'Chest of the window' } }, page: 'script', hand: 'A name' });
  await sleep(1500);
  out.typing = { field: await run("return document.querySelector('.fields [data-label=\"Name\"]')?.value"), there: (await names()).some((one) => one.includes('Chest of the window')) };
  await run("const one = document.querySelector('.fields [data-label=\"Name\"]'); one.value = 'Chest of the phone'; one.blur()");
  await until("[...document.querySelectorAll('#tree .row')].some((one) => one.textContent.includes('Chest of the window'))");
  await calm();
  out.after = await names();

  await agent.call('open_module', { module: join(readFileSync(where, 'utf8'), 'yard.mod') });
  const shown = agent.call('make_person', { who: 'Mirna: a commoner', area: 'Hall' });
  await until("!$('shown').hidden");
  for (let n = 0; n < 1200 && !(await inside("return Boolean(document.querySelector('#yes')?.checkVisibility())").catch(() => false)); n += 1) await sleep(50);
  await shown;
  await sleep(1500);
  out.shown = await run("return $('shown').src.replace(location.href.replace(/#.*/, ''), '')");
  out.over = await run("const { left, top, width, height } = $('shown').getBoundingClientRect(), all = []; for (let y = 4; y < height; y += 12) for (let x = 4; x < width; x += 24) { const one = document.elementFromPoint(left + x, top + y); if (one !== $('shown')) all.push(one?.id || one?.className || one?.tagName); } return [...new Set(all)]"); // what lies on the agent's page: the line for the agent once covered its "Make it"
  await shot('with_onphone_shown');
  let made; // whoever taps while the picture is just changing is asked to look once more, and taps again (aurora_mcp.on_page: SEEN). On a busy computer that is the first tap
  for (let n = 0; n < 8 && (!made || made.wrong); n += 1) {
    await inside("document.querySelector('#yes').click()");
    await sleep(1000); // their yes is on its way
    made = await agent.call('make_it', {});
    if (made.wrong && !made.text.includes('the user has not said yes')) break;
  }
  if (made.wrong) throw new Error(`After the tap make_it says: ${made.text}`);
  await until("[...document.querySelectorAll('#tree .row')].some((one) => one.dataset.key?.startsWith('thing:hall/creature/') && one.textContent.includes('Mirna'))");
  await calm();
  out.people = await names();
  await agent.stop();

  await asWindow('home', { do: 'shut' });
  await until("$('notice').classList.contains('bad')");
  out.shut = await run("return $('notice').innerText");
  await screen(false);
  await go(url);
  await until("document.documentElement?.dataset.ready && document.documentElement.dataset.shown");
  out.end = await run("return !$('phone').checkVisibility()");
  return out;
}).finally(() => agent.stop());
