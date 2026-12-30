// What the tests of the window have at hand, see with_ground.mjs and with_colors.mjs. On a slow computer a sign that comes and goes is over before anybody looks: so they wait for what stays, and count
// how often the page began to work. AURORA_SLOW_BROWSER=6 makes the browser here as slow, see phone_browser.mjs
import { goes, sleep, tells } from '../aurora_mcp/phone_browser.mjs';

export function atHand({ call, run, shot }, name) {
  const [go, says, waited] = [goes(call), tells(run), []];
  /** How long a wait was. If it was long, with what: the page at work itself, or the slowest requests in it */
  const kept = async (ms, what) => {
    const why = ms < 5000 ? '' : await run(`const from = performance.now() - ${ms}, its = (window.was ?? []).filter(([, to]) => to > from).map(([began, to, one]) => [(to - Math.max(began, from)) / 1000, one]);
      const asked = its.filter(([, one]) => one).sort(([a], [b]) => b - a), own = its.filter(([, one]) => !one).reduce((all, [much]) => all + much, 0);
      return 'the page itself ' + own.toFixed(1) + ' s, ' + asked.length + ' requests: ' + asked.slice(0, 5).map(([much, one]) => much.toFixed(1) + ' s ' + one.slice(0, 70)).join(' | ');`);
    waited.push([ms, waited.length + 1, `${what.slice(0, 90)}${why && `\n    ${why}`}`]);
  };
  const longest = () => [...waited].sort(([a], [b]) => b - a).slice(0, 6).map(([ms, n, what]) => `${(ms / 1000).toFixed(1)} s for wait ${n}: ${what}`).join('\n');
  if (process.env.AURORA_WAITS) process.on('exit', () => process.stderr.write(`The longest of ${waited.length} waits:\n${longest()}\n`));
  const until = async (what, seconds = Number(process.env.STUCK_AFTER ?? (process.env.CI ? 120 : 60))) => {
    const began = Date.now();
    for (; Date.now() < began + seconds * 1000; await sleep(50)) if (await run(`return Boolean(${what})`)) { await kept(Date.now() - began, what); return; }
    await shot(`${name}_stuck`);
    throw new Error(`never: ${what}. The page says: ${await says('work', 'notice', 'hint', 'undo', 'ask')}. No answer so far to: ${await run("return [...window.asks ?? []].join(', ') || 'nothing'")}${run.trouble?.() ?? ''}\nThe longest waits before it, ${waited.length} in all:\n${longest()}`);
  };
  const calm = async () => { await sleep(50); await until("!$('work').classList.contains('busy')"); };
  /** Does something that sets the page to work, and waits until that is done */
  const worked = async (act) => {
    let before; // read in the same moment in which it does nothing: if it is still busy with what was before, nothing begins
    while ((before = await run("return $('work').classList.contains('busy') ? null : window.began")) === null) await calm();
    await act();
    await until(`window.began > ${before}`);
    await calm();
  };
  /** This tab in front. Right after something else was chosen the page of what was chosen before still stands there, with other tabs: a quick computer looked for one that wasn't there yet */
  const tab = async (name) => {
    const its = `[...document.querySelectorAll('#right .tabs button')].find((one) => one.innerText === '${name}')`;
    await calm();
    await until(its);
    await run(`${its}.click()`);
  };
  /** Chooses it in the tree, and waits for its own page at the right, with this tab in front: the page of what was chosen before may have a tab of the same name */
  const opens = async (key, name) => {
    await run(`document.querySelector('#tree [data-key="${key}"]').click()`);
    await until(`$('right').dataset.of === '${key}'`);
    await calm();
    if (name) await tab(name);
  };
  const press = async (key) => { for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key }); };
  const mouse = (type, [x, y], more = {}) => call('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' && !more.buttons ? 'none' : 'left', clickCount: 1, ...more });
  /** The screen of a phone that is held upright, or a window on a desk */
  const screen = async (phone) => {
    await call('Emulation.setTouchEmulationEnabled', { enabled: phone });
    await call('Emulation.setDeviceMetricsOverride', phone ? { width: 390, height: 844, deviceScaleFactor: 2, mobile: true } : { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  };
  /** The window of the module "yard", with its hall in the picture. till: what is waited for if there can't be one */
  const begin = async (url, phone = false, till = "document.documentElement?.dataset.shown === 'area:hall'") => {
    await screen(phone);
    await go(url);
    await until('document.documentElement?.dataset.ready');
    await run("const real = window.fetch; window.asks = new Set(); window.was = []; window.fetch = async (what, ...more) => { const one = Object(`${what} ${String(more[0]?.body ?? '').slice(0, 120)}`), began = performance.now(); asks.add(one); try { return await real(what, ...more); } finally { asks.delete(one); was.push([began, performance.now(), String(one)]); } }"); // whoever gets stuck says what it waits for
    await run("new PerformanceObserver((all) => { for (const { startTime, duration } of all.getEntries()) was.push([startTime, startTime + duration, '']); }).observe({ entryTypes: ['longtask'] })");
    await run("window.patience = 30; window.began = 0; new MutationObserver((all) => { window.began += all.filter((one) => !/\\bbusy\\b/.test(one.oldValue ?? '')).length; }).observe($('work'), { attributes: true, attributeFilter: ['class'], attributeOldValue: true })");
    await run("[...document.querySelectorAll('#first .rows button')].find((one) => one.innerText.startsWith('yard')).click()");
    await until(till);
    await calm();
  };
  /** Until the picture was drawn once more: the signs over things go by it, and a slow view rests in between */
  const drawn = async () => until(`$('view').pictures > ${await run("return $('view').pictures")}`);
  /** Looks at the points of the picture in the moment in which it is drawn: a slow view rests between two pictures, and then a browser hands out an empty one. words: what done(...) gets of all, four numbers for each point */
  const looked = async (wide, high, words) => {
    await until("!('flies' in document.documentElement.dataset)");
    return run(`const had = $('view').pictures; return new Promise((done) => { const next = () => {
      if ($('view').pictures === had) { requestAnimationFrame(next); return; }
      const pen = Object.assign(document.createElement('canvas'), { width: ${wide}, height: ${high} }).getContext('2d');
      pen.drawImage($('view'), 0, 0, ${wide}, ${high});
      const all = pen.getImageData(0, 0, ${wide}, ${high}).data;
      ${words}
    }; requestAnimationFrame(next); })`);
  };
  /** A row of the menus above, as somebody chooses it. One that can't be done now isn't chosen by anybody */
  const menu = async (name, words) => {
    await run(`[...$('menus').children].find((one) => one.innerText === ${JSON.stringify(name)}).click()`);
    const row = `[...document.querySelectorAll('#drop button:not([aria-disabled=true])')].find((one) => one.querySelector('span').innerText === ${JSON.stringify(words)})`;
    await until(row);
    await run(`${row}.click()`);
  };
  return { until, calm, worked, tab, opens, press, mouse, begin, screen, drawn, looked, menu };
}

/** The same with fingers, and a look at each page: whether they meet every button of it */
export function withFingers({ call, run, shot }, { until, calm }, name) {
  const fingers = (type, ...points) => call('Input.dispatchTouchEvent', { type, touchPoints: points.map(([x, y], id) => ({ x, y, id })) });
  const touch = async (at) => { await fingers('touchStart', at); await fingers('touchEnd'); };
  /** Somebody taps on what they see. It has to be that which lies on top there */
  const tap = async (what) => {
    const at = await run(`const one = [...document.querySelectorAll(${JSON.stringify(what)})].find((one) => one.checkVisibility({ visibilityProperty: true }));
      if (!one) return 'is not to be seen';
      one.scrollIntoView({ block: 'nearest' });
      const { left, top, width, height } = one.getBoundingClientRect(), [x, y] = [left + width / 2, top + height / 2], on = document.elementFromPoint(x, y);
      return one.contains(on) ? [x, y] : 'lies below ' + (on?.id || on?.className || on?.tagName);`);
    if (typeof at === 'string') { await shot(`${name}_stuck`); throw new Error(`${what} ${at}`); }
    await touch(at);
  };
  /** Taps on it in the tree, and waits for its own page at the right: reading that sets nothing to work, so calm() knows nothing of it, and on a slow computer its buttons weren't there yet */
  const opened = async (key) => {
    await tap(`#tree [data-key="${key}"]`);
    await until(`$('right').dataset.of === '${key}'`);
    await calm();
  };
  /** The same with the button that is called so, wherever it is */
  const button = async (words, where = '#ask') => {
    await run(`for (const one of document.querySelectorAll('[data-tapped]')) delete one.dataset.tapped;
      const its = [...document.querySelectorAll('${where} button')].find((one) => (one.querySelector('b') ?? one).innerText === ${JSON.stringify(words)});
      if (its) its.dataset.tapped = ''`);
    await tap('[data-tapped]');
  };
  const part = () => run('return document.body.dataset.part');
  const pages = {};
  /** What a finger would miss on this page, and what goes beyond the edge of the screen */
  const measured = async (page) => {
    await calm();
    pages[page] = { part: await part(), faults: await run(`const wide = innerWidth, faults = [];
      const named = (one) => one.tagName + ' ' + (one.id || one.className || '') + ' ' + (one.innerText || one.title || one.name || '').slice(0, 30);
      if (document.documentElement.scrollWidth > wide || wide !== 390) faults.push('the page is ' + document.documentElement.scrollWidth + ' wide on ' + wide);
      for (const one of document.querySelectorAll('body *')) {
        if (!one.checkVisibility({ visibilityProperty: true }) || one.closest('svg')?.contains(one) && one.tagName !== 'svg') continue;
        const { left, right, width, height } = one.getBoundingClientRect();
        if (!width || !height) continue;
        const written = one.closest('pre, .code, .grid, #signs, #kit, #tools'); // a table and the bars go sideways under the finger
        if (!written && (right > wide + 1 || left < -1)) faults.push('beyond the edge: ' + named(one) + ' ' + Math.round(left) + ' to ' + Math.round(right));
        if (!written && one.scrollWidth > one.clientWidth + 1 && ['auto', 'scroll'].includes(getComputedStyle(one).overflowX)) faults.push('scrolls sideways: ' + named(one));
        const met = one.matches('button, select, summary, input, .row[data-key]') && !one.matches('#signs *') && !(one.type === 'checkbox' && one.closest('label'));
        if (met && (width < 43.5 || height < 43.5)) faults.push('too small: ' + named(one) + ' ' + Math.round(width) + ' x ' + Math.round(height));
      }
      return faults.slice(0, 12);`) };
    await shot(`${name}_${page}`);
  };
  const to = async (one) => { await tap(`#parts [data-part=${one}]`); await until(`document.body.dataset.part === '${one}'`); };
  return { fingers, touch, tap, opened, button, part, pages, measured, to };
}
