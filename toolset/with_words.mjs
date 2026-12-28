// Somebody says in their own words whom they want in a hall, without any agent: they click where, the page shows her in the window, they want her to be an elf, press "Make it", and she stands there.
// Then they take her back. It tells what they saw, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot, go, says }) => {
  const until = async (what, seconds = process.env.CI ? 120 : 60) => {
    for (const end = Date.now() + seconds * 1000; Date.now() < end; await sleep(50)) if (typeof what === 'string' ? await run(`return Boolean(${what})`) : await what()) return;
    await shot('with_words_stuck');
    throw new Error(`never: ${what}. The page says: ${await says('work', 'notice', 'hint', 'undo')}${run.trouble()}`);
  };
  const calm = async () => { await sleep(50); await until("!$('work').classList.contains('busy')"); };
  /** Does something that sets the page to work, and waits until that is done. The page itself counts how often it began: on a slow computer the sign of it was gone before anybody looked */
  const worked = async (act) => {
    let before; // read in the same moment in which it does nothing: if it is still busy with what was before, nothing begins
    while ((before = await run("return $('work').classList.contains('busy') ? null : window.began")) === null) await calm();
    await act();
    await until(`window.began > ${before}`);
    await calm();
  };
  const click = async (at) => { for (const [type, more] of [['mouseMoved', {}], ['mousePressed', { buttons: 1 }], ['mouseReleased', {}]]) await mouse(type, at, more); };
  /** Does something in the page that the frame shows */
  const inside = async (what) => {
    const { frameTree } = await call('Page.getFrameTree');
    const { executionContextId } = await call('Page.createIsolatedWorld', { frameId: frameTree.childFrames[0].frame.id });
    return (await call('Runtime.evaluate', { contextId: executionContextId, expression: `(() => { ${what} })()`, returnByValue: true })).result?.value;
  };
  const mouse = (type, [x, y], more = {}) => call('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' ? 'none' : 'left', clickCount: 1, ...more });
  const people = () => run("return [...document.querySelectorAll('#tree .row')].filter((one) => one.dataset.key?.startsWith('thing:hall/creature/')).map((one) => one.innerText.trim())");
  const state = async () => ({ front: await run("return !$('shown').hidden"), people: await people(), undo: await run("return $('undo').disabled ? '' : $('undo').title"),
    at: await run("return document.querySelector('#tree [aria-selected=true]')?.dataset.key"), hint: await run("return $('hint').hidden ? '' : $('hint').innerText") });
  const out = {};

  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  await go(url);
  await until("document.documentElement?.dataset.ready");
  await run("window.patience = 30; window.began = 0; new MutationObserver((all) => { window.began += all.filter((one) => !/\\bbusy\\b/.test(one.oldValue ?? '')).length; }).observe($('work'), { attributes: true, attributeFilter: ['class'], attributeOldValue: true })");
  await run("[...document.querySelectorAll('#first .rows button')].find((one) => one.innerText.startsWith('yard')).click()");
  await until("document.documentElement?.dataset.shown === 'area:hall'");
  await calm();
  await run("document.querySelector('[data-key=\"in:hall/creature\"]').click()");
  out.begins = await state();

  await run("document.querySelector('[data-side=palette]').click()");
  await until("!$('say').hidden && document.querySelector('#palette .row')");
  await calm();
  await run("$('wish').value = 'Mirna: a commoner'; document.querySelector('[data-say=person]').click()");
  await until("document.documentElement?.dataset.inhand");
  out.held = await state();
  await shot('with_words_1');
  const at = await run("const { left, top, width, height } = $('view').getBoundingClientRect(); return [Math.round(left + width * 0.4), Math.round(top + height * 0.55)]");
  await click(at);
  await until("!$('shown').hidden");
  await until(() => inside("return Boolean(document.querySelector('#yes')?.checkVisibility())"));
  await calm();
  out.shown = { ...await state(), says: await inside("return document.body.innerText"), asks: await inside("return document.querySelector('#words').placeholder") };
  await worked(() => inside("document.querySelector('#words').value = 'an elf'; document.querySelector('#words').dispatchEvent(new Event('input')); document.querySelector('#words').form.requestSubmit()"));
  await sleep(1700); // a yes in the very moment in which it became another one doesn't count
  await shot('with_words_2');
  out.changed = await state();
  await inside("document.querySelector('#yes').click()");
  await run("document.querySelector('[data-side=tree]').click()");
  await until(async () => (await people()).length > out.begins.people.length);
  await until("document.querySelector('#tree [aria-selected=true]')?.dataset.key.startsWith('thing:hall/creature/') && document.querySelector('.fields [data-label=\"Race\"]')");
  await calm();
  out.made = { ...await state(), told: await run("return $('notice').innerText"), fields: await run("return [...document.querySelectorAll('.fields [data-label]')].map((one) => `${one.dataset.label}: ${one.selectedOptions?.[0]?.text ?? one.value}`)") };
  await shot('with_words_3');
  await run("$('undo').click()");
  await until("$('undo').disabled");
  await calm();
  await sleep(300);
  out.undone = { ...await state(), told: await run("return $('notice').textContent") };

  await run("document.querySelector('#tree [data-key=\"area:hall\"]').click()"); // the yes to her is none to what they say next
  await until("document.documentElement?.dataset.shown === 'area:hall' && document.querySelector('#tree [aria-selected=true]')?.dataset.key === 'area:hall'");
  await calm();
  await run("document.querySelector('[data-side=palette]').click(); $('wish').value = 'Bert: a commoner with a zorblax'; document.querySelector('[data-say=person]').click()");
  await until("document.documentElement?.dataset.inhand");
  await worked(() => click(at));
  await until("!$('shown').hidden");
  await until(() => inside("return Boolean(document.querySelector('#yes')?.checkVisibility())"));
  await calm();
  out.next = { ...await state(), told: await run("return $('notice').classList.contains('on') ? $('notice').textContent : ''") };
  await shot('with_words_5');
  await run("$('agent').click()");
  await run("$('wish').value = 'a long table with two chairs'; document.querySelector('[data-say=furniture]').click()"); // without the person who was shown before and not wanted
  await until("document.documentElement?.dataset.inhand");
  await worked(() => click(at));
  await until("!$('shown').hidden");
  await sleep(1700);
  await inside("document.querySelector('#yes').click()");
  await until("!$('undo').disabled && $('shown').hidden");
  await calm();
  out.table = await state();
  await shot('with_words_4');
  await run("$('undo').click()");
  await until("$('undo').disabled");
  await calm();
  return out;
});
