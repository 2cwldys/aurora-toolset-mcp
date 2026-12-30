// The window at five sizes: nothing of it is cut off or lies over something else, letters grow with it, and a click still means what lies under the mouse. Then the menus above, with the mouse and with keys.
// In a real browser without a window, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, mouse, press, begin, drawn, menu } = atHand({ call, run, shot }, 'with_menus');
  const out = { sizes: {} };
  await begin(process.argv[5]);
  const window_ = async (width, height) => {
    await call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
    await until(`innerWidth === ${width}`);
    await sleep(150);
    await drawn();
  };
  /** What is wrong with where things stand: [what] */
  const wrong = () => run(`const all = [], at = (one) => one.getBoundingClientRect(), said = (one) => (one.innerText || one.title || one.id).replace(/\\s+/g, ' ').slice(0, 40);
    for (const row of ['#bar', '#kit', '#tools', '#does', '#sides', '#right .tabs', '#right .acts', '#tells']) for (const place of document.querySelectorAll(row)) {
      if (!place.checkVisibility()) continue;
      const own = at(place), those = [...place.querySelectorAll('button, textarea')].filter((one) => one.checkVisibility() && !one.closest('#layers'));
      if (own.left < -1 || own.right > innerWidth + 1 || own.bottom > innerHeight + 1) all.push(row + ' leaves the window');
      for (const [n, one] of those.entries()) {
        const { left, right, top, bottom } = at(one);
        if (left < own.left - 1 || right > own.right + 1 || top < own.top - 1 || bottom > own.bottom + 1) all.push(row + ': ' + said(one) + ' is cut off');
        if (one.tagName === 'BUTTON' && one.id !== 'wants' && one.scrollWidth > one.clientWidth + 1) all.push(row + ': the words of ' + said(one) + ' are cut off');
        for (const other of those.slice(n + 1)) { if ([one, other].some(({ id }) => id === 'tell')) continue; const its = at(other); /* the microphone stands in the field, with room of its own */ if (left < its.right - 1 && its.left < right - 1 && top < its.bottom - 1 && its.top < bottom - 1) all.push(row + ': ' + said(one) + ' and ' + said(other) + ' lie over each other'); }
      }
    }
    const [note, side, list] = ['notice', 'right', 'left'].map((one) => at($(one)));
    const rows = new Set([...document.querySelectorAll('#tools > button')].filter((one) => one.checkVisibility()).map((one) => Math.round(at(one).top)));
    if (rows.size !== 1) all.push('the buttons below the picture stand in ' + rows.size + ' rows');
    if (note.right > side.left || note.left < list.right) all.push('the message hides what is beside the picture');
    if (document.documentElement.scrollWidth > document.documentElement.clientWidth) all.push('the page is wider than the window');
    return all;`);
  const even = () => run("const those = [...document.querySelectorAll('#kit button')].map((one) => one.getBoundingClientRect()), { left, right } = $('kit').getBoundingClientRect(); return [those[0].left - left, right - those.at(-1).right]");
  await run("document.querySelector('#tree [data-key=\"in:hall/creature\"]')?.click()");
  await until("document.querySelector('#tree [data-key^=\"thing:hall/creature/\"]')");
  await run("document.querySelector('#tree [data-key^=\"thing:hall/creature/\"]').click()");
  await until("$('right').dataset.of?.startsWith('thing:hall/creature/') && $('does').checkVisibility()");
  await calm();
  await run("$('layered').click(); [...document.querySelectorAll('#layers button')].find((one) => one.innerText === '2 m').click()");
  await until("/2 m/.test($('layered').innerText)"); // its longest words
  await run("if (!$('layers').hidden) $('layered').click()");
  await calm();
  for (const [wide, high] of [[1280, 800], [1480, 900], [1920, 1000], [2560, 1350], [3840, 2050]]) {
    await window_(wide, high);
    await run("$('notice').textContent = 'A long message, as they are when something went wrong. '.repeat(6); $('notice').classList.add('on')");
    out.sizes[wide] = { large: await run("return $('kit').currentCSSZoom"), sharp: await run("const { width } = $('view').getBoundingClientRect(); return [$('stage').currentCSSZoom, $('view').width - Math.round(width)]"), wrong: await wrong(), even: await even() };
    await shot(`with_menus_${wide}`);
  }
  await run("$('notice').classList.remove('on')");

  // in a window where all is drawn larger
  await window_(1920, 1000);
  await run("$('home').click()");
  await until("!('flies' in document.documentElement.dataset)");
  await drawn();
  const sign = await run("const { left, top, width, height } = document.querySelector('#signs [title^=Sound]').getBoundingClientRect(); return [left + width / 2, top + height / 2]");
  await mouse('mousePressed', sign, { button: 'right', buttons: 2 }); await mouse('mouseReleased', sign, { button: 'right' });
  await until("!$('can').hidden");
  out.right = await run(`const { left, top } = $('can').getBoundingClientRect(); return [left - ${sign[0]}, top - ${sign[1]}, $('right').dataset.of]`);
  await press('Escape');
  const line = await run("const { left, width, top } = $('wide-left').getBoundingClientRect(); return [Math.round(left + width / 2), Math.round(top + 200)]");
  await mouse('mouseMoved', line); await mouse('mousePressed', line); await mouse('mouseMoved', [line[0] + 90, line[1]], { buttons: 1 }); await mouse('mouseReleased', [line[0] + 90, line[1]]);
  out.dragged = await run(`return $('left').getBoundingClientRect().right - ${line[0]}`);
  await run("$('wide-left').dispatchEvent(new MouseEvent('dblclick'))");

  const drop = () => run("return [...document.querySelectorAll('#drop button')].map((one) => [one.querySelector('span').innerText, one.querySelector('kbd').innerText, one.title, one.getAttribute('aria-disabled') === 'true', one.getAttribute('aria-checked')])");
  out.menus = {};
  for (const name of await run("return [...$('menus').children].map((one) => one.innerText)")) {
    await run(`[...$('menus').children].find((one) => one.innerText === '${name}').click()`);
    out.menus[name] = await drop();
    const cut = await run("const { left, right, bottom } = $('drop').getBoundingClientRect(); return left < 0 || right > innerWidth || bottom > innerHeight");
    if (cut) out.sizes[1920].wrong.push(`the menu ${name} leaves the window`);
  }
  await press('Escape');
  out.shut = await run("return [$('drop').hidden, document.activeElement.innerText]");
  for (const key of ['ArrowRight', 'ArrowDown']) await press(key); // round from the last one to the first
  out.keys = await run("return [document.querySelector('#menus [aria-expanded=true]').innerText, document.activeElement.innerText.split('\\n')[0]]");
  await press('ArrowRight');
  out.keys.push(...await run("return [document.querySelector('#menus [aria-expanded=true]').innerText, $('drop').contains(document.activeElement)]"));
  await mouse('mousePressed', [960, 500]); await mouse('mouseReleased', [960, 500]);
  out.away = await run("return $('drop').hidden");
  await calm();

  /** With Escape, and a second one if the first only empties the field for searching */
  const closed = async () => {
    for (let n = 0; n < 2 && await run("return $('ask').open"); n += 1) for (const type of ['rawKeyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
    await until("!$('ask').open");
  };
  const dialog = () => run("return [$('ask').querySelector('h2').innerText, [...$('ask').querySelectorAll('button')].map((one) => (one.querySelector('b') ?? one).innerText)]");
  await menu('Tools', 'Scripts');
  await until("$('ask').open");
  out.scripts = await dialog();
  await shot('with_menus_scripts');
  await run("$('ask').querySelector('.fresh').click()");
  await until("$('ask').open && $('ask').querySelector('input')");
  out.fresh = (await dialog())[0];
  await closed();
  const with_ = async (code) => { for (const type of ['rawKeyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key: code.at(-1).toLowerCase(), code, modifiers: 3 }); await until("$('ask').open"); const said = await dialog(); await closed(); return said[0]; };
  await run("$('view').focus()");
  out.aurora = [];
  for (const code of ['KeyS', 'KeyV', 'KeyJ', 'KeyF']) out.aurora.push(await with_(code));
  await run("[...document.querySelectorAll('#kit button')].find((one) => one.innerText === 'Conversations').click()");
  await until("$('ask').open");
  out.talks = (await dialog())[0];
  await run("$('ask').querySelector('.pick button').click()");
  await until("document.documentElement.dataset.shown.startsWith('talk:')");
  await calm();
  await run("$('wants').click()");
  await until("$('ask').open && document.querySelector('#ask .pick')");
  await run("document.activeElement.value = 'faction editor'; document.activeElement.dispatchEvent(new Event('input'))");
  out.found = await run("return [...document.querySelectorAll('#ask .pick button')].map((one) => [one.querySelector('b').innerText, one.querySelector('span').innerText])");
  await closed();
  const pick = (words) => run(`[...document.querySelectorAll('#ask .pick button')].find((one) => one.querySelector('b').innerText === '${words}').click()`);
  const everything = async () => { await menu('Help', 'Where everything is'); await until("$('ask').open && document.querySelector('#ask .pick h3')"); };
  await run("$('notice').classList.remove('on')");
  await everything();
  out.where = await run("return { heads: [...document.querySelectorAll('#ask .pick h3')].map((one) => one.innerText), all: [...document.querySelectorAll('#ask .pick button')].map((one) => [one.querySelector('b').innerText, one.querySelector('span').innerText]), says: document.querySelector('#ask .word').innerText }");
  await shot('with_menus_where');
  out.ways = {};
  const said = "return [$('ask').open, $('notice').classList.contains('on') ? $('notice').innerText : '', document.querySelector('#kit [aria-pressed=true]')?.innerText ?? '', $('layered').getAttribute('aria-expanded') ?? $('layered').getAttribute('aria-pressed')]";
  await pick('Levels for somebody');
  await until("$('notice').classList.contains('on')");
  out.ways.said = await run(said);
  await run("$('notice').classList.remove('on'); document.querySelector('#tree [data-key=\"area:hall\"]').click()");
  await until("document.documentElement.dataset.shown === 'area:hall'");
  await calm();
  await everything();
  await run("document.activeElement.value = 'ground paint'; document.activeElement.dispatchEvent(new Event('input'))"); // two words, in any order
  out.ways.words = await run("return [...document.querySelectorAll('#ask .pick button b')].map((one) => one.innerText)");
  await pick('Paint terrain');
  await until("document.querySelector('#kit [aria-pressed=true]')?.innerText === 'Ground'");
  out.ways.ground = await run(said);
  await run("$('notice').classList.remove('on')");
  await everything();
  await pick('Shadows and fog on or off');
  await until("$('notice').classList.contains('on')");
  out.ways.fog = await run(said);
  await run("document.body.click(); $('notice').classList.remove('on')");
  const before = await run("return $('kit').currentCSSZoom");
  await menu('View', 'Larger');
  await until(`$('kit').currentCSSZoom > ${before}`);
  await calm();
  out.larger = [await run("return $('kit').currentCSSZoom") / before, await wrong()];
  await run("location.reload()");
  await until("document.documentElement?.dataset.ready && document.documentElement.style.getPropertyValue('--size') !== ''");
  await until("$('kit').currentCSSZoom > 1.2");
  out.kept = await run("return $('kit').currentCSSZoom") / before;
  out.keeps = await run("return import('./page/small.js').then(({ read }) => read('choices', 'options')).then(({ rows }) => rows.find(({ name }) => name === 'letters').now)");
  return out;
});
