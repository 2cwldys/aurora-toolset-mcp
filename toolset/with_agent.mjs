// Somebody and their agent work in one module: the agent shows a cook, its page appears in the window of the toolset, they press "Make it" there, and she stands in the area
// before them. They take her back, the agent puts a chest there, which is seen at once, give another chest a name by hand, and the agent hears of it. Tells what was seen, see test_by_hand.py
import { readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { Engine } from './engine.mjs';

const [url, command, where] = process.argv.slice(5);
const agent = new Engine(JSON.parse(command), { name: 'claude-code', env: { AURORA_HAND: '', AURORA_TRIAL: '', AURORA_PREVIEW: 'address' } });
// Everything on the preview page that one can see or press, with its place, but for the line that says for some seconds what is new
const SEEN = `return [...document.querySelectorAll('body *')].filter((one) => one.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && !one.closest('svg') && (one.matches('button, input, canvas') || !one.children.length) && one.id !== 'notice')
  .map((one) => { const { x, y, width, height } = one.getBoundingClientRect(); return [one.tagName, one.id, one.matches('canvas') ? '' : one.innerText.trim(), Math.round(x), Math.round(y), Math.round(width), Math.round(height)].join(' '); })`;

drive(async ({ call, run, shot, go, says }) => {
  const answers = [];
  const until = async (what, seconds = 60) => {
    for (const end = Date.now() + seconds * 1000; Date.now() < end; await sleep(50)) if (await what()) return;
    await shot('with_agent_stuck');
    throw new Error(`never: ${what}. The agent heard: ${answers.join(' / ').slice(-700)}. The page says: ${await says('work', 'notice', 'ask')}, and has ${await run("return document.querySelectorAll('#tree .row').length")} rows`);
  };
  /** Does something in the page that the frame shows */
  const inside = async (what) => {
    const { frameTree } = await call('Page.getFrameTree');
    const { executionContextId } = await call('Page.createIsolatedWorld', { frameId: frameTree.childFrames[0].frame.id });
    const got = await call('Runtime.evaluate', { contextId: executionContextId, expression: `(() => { ${what} })()`, returnByValue: true });
    if (got.exceptionDetails) throw new Error(`${what}: ${got.exceptionDetails.exception?.description}`);
    return got.result?.value;
  };
  const page = (what) => () => run(`return Boolean(${what})`);
  const calm = async () => { await sleep(50); await until(page("!$('work').classList.contains('busy')")); };
  const rows = (kind) => run(`return [...document.querySelectorAll('#tree .row')].filter((one) => one.dataset.key?.startsWith('thing:hall/${kind}/')).map((one) => one.innerText.trim())`);
  const state = async () => ({ front: await run("return !$('shown').hidden"), button: await run("return !$('agent').hidden"), undo: await run("return $('undo').disabled ? '' : $('undo').title"),
    at: await run("return document.querySelector('#tree [aria-selected=true]')?.dataset.key"), chests: (await rows('placeable')).length, people: await rows('creature'), elsewhere: await run("return !$('elsewhere').hidden") });
  const does = async (tool, given) => { const { text } = await agent.call(tool, given); answers.push(text); return text; };
  const out = { answers };

  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  await go(url);
  await until(page("document.documentElement?.dataset.ready"));
  await run("[...document.querySelectorAll('#first .rows button')].find((one) => one.innerText.startsWith('yard')).click()");
  await until(page("document.documentElement?.dataset.shown === 'area:hall'"));
  await calm();
  const unfold = async () => { for (const kind of ['placeable', 'creature']) await run(`document.querySelector('[data-key="in:hall/${kind}"]').click()`); };
  await unfold();
  out.begins = await state();

  await does('open_module', { module: join(readFileSync(where, 'utf8'), 'yard.mod') });
  const made = does('make_person', { who: 'Mirna: a commoner', area: 'Hall' });
  await until(page("!$('shown').hidden"));
  const asks = "return Boolean(document.querySelector('#yes')?.checkVisibility())";
  await until(() => inside(asks));
  await made; // it has more than one picture, and the page goes along with them
  await sleep(1500);
  out.shows = await state();
  await shot('with_agent_1');
  out.over = await run("const { left, top, width, height } = $('shown').getBoundingClientRect(), all = []; for (let y = 4; y < height; y += 12) for (let x = 4; x < width; x += 24) { const one = document.elementFromPoint(left + x, top + y); if (one !== $('shown')) all.push(one?.id || one?.className || one?.tagName); } return [...new Set(all)]"); // what lies on that page
  const { width, height } = await run("const { width, height } = $('shown').getBoundingClientRect(); return { width, height }");
  out.framed = await inside(SEEN);
  const title = await inside("return document.querySelector('#title').innerText");
  const address = (await call('Page.getFrameTree')).frameTree.childFrames[0].frame.url;
  await call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false }); // the same page alone, as in a browser
  await go(address);
  await until(() => run("return Boolean($('yes')?.checkVisibility() && $('state')?.checkVisibility())")); // the button stands there before the page knows what to show
  await until(() => run(`return $('title').innerText === ${JSON.stringify(title)}`)); // it opens with the hall, and goes on to her by itself
  let before = '';
  await until(async () => { const now = JSON.stringify(await run(SEEN)), same = now === before; before = now; await sleep(700); return same; }); // on a busy computer that took longer than any fixed time
  out.alone = await run(SEEN);
  await shot('with_agent_alone');
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  await go(url);
  await until(page("document.documentElement?.dataset.ready && !$('agent').hidden")); // and whoever opens the window later has it behind its button
  await calm();
  await unfold();
  out.later = await state();
  await run("$('agent').click()");
  await until(() => inside(asks));
  await inside("document.querySelector('#yes').click()");
  for (let n = 0; n < 1200 && (await inside("return document.documentElement.dataset.saying")); n += 1) await sleep(50); // their yes is with the agent's program now. On a busy computer that took longer than a second
  await run(`const asks = window.fetch; let fell = false; window.fetched = []; window.fetch = async (what, more) => { // once it reads what is new, one answer is no answer: the computer is busy
    if (fell) { fell = false; window.fetch = asks; window.fetched.push(String(what)); return new Response(JSON.stringify({ trouble: 'yard.mod is being written' })); }
    const got = await asks(what, more);
    fell ||= String(more?.body ?? '').includes('open_module');
    return got; };`);
  await does('make_it', {}); // without a word of theirs in the chat: the click is their yes
  for (let n = 0; n < 20 && /has not said yes/.test(answers.at(-1)); n += 1) { await sleep(500); await does('make_it', {}); } // on a busy computer the click came a moment after the question. The answer tells of it, and an agent asks again
  await until(async () => (await rows('creature')).length > out.begins.people.length);
  await calm();
  await sleep(1500); // the camera is on its way
  out.made = await state();
  out.fell = await run('return window.fetched');
  await shot('with_agent_2');

  await run("$('undo').click()");
  await until(async () => (await rows('creature')).length === out.begins.people.length);
  await calm();
  out.undone = await state();
  await does('place', { area: 'Hall', things: [{ what: 'Chest', x: 30, y: 30, tag: 'NEW_CHEST' }] }); // so little is not shown first
  await until(async () => (await rows('placeable')).length > out.begins.chests);
  await calm();
  out.placed = await state();
  const agents = join(dirname(where), 'agents'), local = join(agents, '1.json'), card = join(agents, 'card.json'), at = Date.now() / 1000; // a picture is painted, and the local agent needs the same graphics card
  writeFileSync(local, JSON.stringify({ name: 'Local agent', wakes: true, does: '', module: 'yard', at, box: join(dirname(where), 'inbox', 'agent-1') }));
  writeFileSync(card, JSON.stringify({ name: 'The painter', does: 'Paints 3 pictures: a longsword with a blue gem in its hilt and runes along the blade', beside: false, at: at + 600 }));
  await until(page("$('toldso').innerText.includes('The painter')"));
  const whole = "const one = $('toldso').querySelector('span'); return [one.innerText, one.scrollWidth <= one.clientWidth, one.title]";
  await run("[...document.querySelectorAll('#towhom button')].find((one) => one.innerText === 'Local agent').click()");
  out.paints = await run(whole);
  await shot('with_agent_paints');
  for (const file of [local, card]) rmSync(file, { force: true });
  await until(page("!$('toldso').innerText.includes('The painter')"));
  await run("document.querySelector('[data-key=\"thing:hall/placeable/0\"]').click()");
  await until(page("document.querySelector('.fields [data-label=\"Name\"]')?.value === 'Chest'"));
  await calm();
  await run("const one = document.querySelector('.fields [data-label=\"Name\"]'); one.focus(); one.select()");
  await call('Input.insertText', { text: 'The iron chest' });
  for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key: 'Enter', windowsVirtualKeyCode: 13 });
  await until(page("$('undo').title.includes('iron')"));
  await does('inspect_module', {});
  await run("$('agent').click()");
  out.back = await state();

  await agent.stop();
  await until(page("$('agent').hidden"), 20);
  out.gone = await state();
  return out;
}).finally(() => agent.stop());
