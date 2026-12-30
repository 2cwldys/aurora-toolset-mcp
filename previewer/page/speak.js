// A microphone beside a box in which somebody says what they want. One press, and it listens; one more, and what was said stands in the box as text. There it is read and changed, and nobody but the user sends it.
// Hex writes it down on this computer (aurora_mcp/dictation.py). The browser's own recognition of speech is never used: it sends the voice to a company. The preview page, our own toolset and the window of the local
// agent all use this one:
//
//   start({ tell, back })   once. tell(words, bad): the page's own line for news, back: where the microphone is turned on again after a no. hears(on), if a page wants it: somebody speaks just now, as if they were typing
//   beside(box)             a microphone behind this box. As often as one likes
//   fresh()                 something about it may have been changed elsewhere
//   isHere(), leaving(by)   whether Hex is on this computer, and the question whether it shall go, beside this button. The right button of the mouse on a microphone asks the same
const SIGN = 'M12 3.2a2.8 2.8 0 012.8 2.8v5.4a2.8 2.8 0 01-5.6 0V6A2.8 2.8 0 0112 3.2zM6 11.4a6 6 0 0012 0M12 17.4v3.4M8.8 20.8h6.4';
const LONGEST = 120; // seconds. Then it writes down what it has
const KINDS = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4'];
const ASKS = 2000; // ms between two looks at how far the fetching is
const QUIET = 1200; // ms: so often it looks whether it is the moment to ask by itself
const LOOKS = 5; // so often it may not have begun yet
const SILENT = 0.01; // the loudest moment of a microphone that hears nothing at all
const typing = 'input:not([type=checkbox]):not([type=range]), textarea';

let page = { tell: () => {}, back: '', hears: () => {} }; // see start()
let state = null; // what dictation.py says of it, null until it was asked
let now = null; // the one of now: { does: 'asks' the browser for the microphone, 'hears', or 'writes', box, button, at, recorder, parts, stream, began, loudest }
let card = null;
let waits = 0;
let last = null; // the button that was pressed last
let asks = 0; // the timer until the page asks by itself whether Hex shall be fetched
const told = { line: null, ends: 0 };
const all = new Map(); // box -> its button

const make = (kind, text, more = {}) => Object.assign(document.createElement(kind), text === undefined ? {} : { textContent: text }, more);
const there = () => matchMedia('(any-pointer: fine)').matches && Boolean(navigator.mediaDevices?.getUserMedia) && 'MediaRecorder' in window; // a phone has a microphone on its own keyboard

/** News for whoever pressed it. A question lies over the line that the page has for that, so there it stands below its box, too */
function tell(words, bad = false) {
  page.tell(words, bad);
  clearTimeout(told.ends);
  told.line?.remove();
  if (!last?.isConnected || !last.closest('dialog[open]')) return;
  told.line = make('small', words, { className: `speaksaid${bad ? ' trouble' : ''}` });
  told.line.setAttribute('role', 'status');
  last.after(told.line);
  told.ends = setTimeout(() => told.line.remove(), (bad ? 9000 : 5000) * (window.patience ?? 1));
}

async function ask(way = '', more = {}) {
  try {
    const got = await fetch(`speak${way}`, more);
    return got.ok ? await got.json() : { trouble: 'This page has lost its program, so nothing can be written down. Type it, or load the page anew.' };
  } catch {
    return { trouble: 'This page has lost its program, so nothing can be written down. Type it, or load the page anew.' };
  }
}

/** Each button as it stands now: hidden after a no, and it says in words what a press does */
function drawn() {
  for (const [box, button] of all) {
    if (!box.isConnected && now?.button !== button) { button.remove(); all.delete(box); continue; }
    const does = now?.button === button ? now.does : state?.coming ? 'comes' : '';
    button.hidden = !state || state.choice === 'off' || !there();
    button.dataset.does = does;
    button.setAttribute('aria-pressed', String(does === 'hears'));
    button.title = { asks: 'Your browser asks whether this page may hear you', hears: 'It listens. Press once more when you are done, or Esc to forget it', writes: 'What you said is being written down', comes: state?.coming }[does]
      ?? state?.tip ?? 'Speak instead of typing';
  }
}

export async function fresh(anew = false) {
  const said = await ask(anew ? '?anew' : '');
  if (said.trouble && !('here' in said)) { if (anew) tell(said.trouble, true); return; } // an older program behind this page, or none any more: then there is no microphone, and typing goes on
  const came = state?.coming && !said.coming, went = Boolean(state?.leaves);
  clearTimeout(waits);
  if (came && state.looks && said.here === went && !said.trouble) { // it was only just pressed, and the program behind the page has other things to do, too
    state = { ...state, looks: state.looks - 1 };
    waits = setTimeout(fresh, ASKS);
    return;
  }
  state = said;
  if (said.coming) waits = setTimeout(fresh, ASKS);
  else if (came && went) tell(said.trouble || (said.here ? 'Hex is still here.' : 'Hex is gone from this computer. The microphone stays, and asks when you press it.'), said.here || Boolean(said.trouble));
  else if (came) tell(said.here ? `Hex is here. ${said.ready}` : said.trouble || 'Hex was not fetched. Press the microphone to try it once more.', !said.here);
  drawn();
  clearTimeout(asks);
  asks = setTimeout(asked, state.asks ? QUIET : 0);
}

/** Nobody has said yet whether they want Hex. So the page asks once, as soon as a microphone is to be seen and nothing else asks. It takes no key and no focus away: whoever is at work goes on, and answers later */
function asked() {
  if (!state?.asks) { if (card?.itself) shut(); return; } // they have answered it on another page
  const seen = (button) => !button.hidden && button.checkVisibility() && button.getBoundingClientRect().top < innerHeight;
  if (card?.itself && !seen(card.by)) { card.remove(); card = null; } // they look at something else now, and it would stand there beside nothing
  const button = !card && !now && !document.hidden && !document.querySelector('dialog[open]') && [...all.values()].find(seen);
  if (button) offered(button, true);
  asks = setTimeout(asked, QUIET);
}

export function start(how) {
  page = { ...page, ...how };
  const look = document.createElement('link');
  Object.assign(look, { rel: 'stylesheet', href: new URL('speak.css', import.meta.url).href });
  document.head.append(look);
  if (!there()) return;
  addEventListener('pagehide', () => ends(false));
  document.addEventListener('visibilitychange', () => { if (document.hidden) ends(); }); // nobody would see any more that it listens
  addEventListener('keydown', (event) => { // before the page and its windows take that key for themselves
    const mine = card?.isConnected && (!card.itself || card.contains(document.activeElement)); // of a question that came by itself it is only this key when they are in it
    if (event.key !== 'Escape' || !((now && now.does !== 'writes') || mine)) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (mine) later();
    else { ends(false); tell('Forgotten. Nothing was written down.'); }
  }, true);
  fresh();
}

export function beside(box) {
  if (all.has(box)) return all.get(box);
  const button = make('button', undefined, { type: 'button', className: 'speak', hidden: true });
  button.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${SIGN}"/></svg><time aria-hidden="true"></time>`;
  button.setAttribute('aria-label', 'Speak');
  button.addEventListener('click', (event) => { event.preventDefault(); pressed(box, button); });
  button.addEventListener('contextmenu', (event) => { if (!state?.here || now) return; event.preventDefault(); event.stopPropagation(); last = button; leaving(button); });
  const called = box.getAttribute('aria-label') ?? box.labels?.[0]?.textContent;
  box.after(button);
  if (called && box.labels?.[0]?.contains(button)) box.setAttribute('aria-label', called); // or a reader for the blind takes the button for a part of its name
  all.set(box, button);
  drawn();
  return button;
}

async function pressed(box, button) {
  last = button;
  if (now) {
    const mine = now.button === button;
    await ends();
    if (mine || now) return; // what was said first is written down first
  }
  if (card?.itself) { card.itself = false; card.querySelector('button').focus(); return; } // it stands there already
  if (card?.isConnected) { later(); return; }
  if (!state?.here) {
    if (state?.coming) { tell(state.coming); return; }
    await fresh(true); // somebody may have installed it themselves meanwhile
    if (!state?.here) { if (state && !state.coming) offered(button); return; }
  }
  await hears(box, button);
}

// ---- listening ----------------------------------------------------------------------------------------------
async function hears(box, button) {
  const mine = now = { box, button, does: 'asks', at: [box.selectionStart ?? box.value.length, box.selectionEnd ?? box.value.length], parts: [], loudest: 0 };
  drawn();
  try {
    mine.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch (err) {
    if (now === mine) now = null;
    drawn();
    tell({ NotAllowedError: 'Your browser doesn\'t let this page hear you. Allow it the microphone, beside the address or in the settings of the browser, and press once more. The key of Hex works without that.',
      NotFoundError: 'No microphone was found. Is it plugged in and switched on?' }[err.name] ?? `The microphone can't be used just now: ${err.message}`, true);
    return;
  }
  if (now !== mine) { quiet(mine); return; } // forgotten while the browser was still asking
  mine.recorder = new MediaRecorder(mine.stream, { mimeType: KINDS.find((kind) => MediaRecorder.isTypeSupported(kind)), audioBitsPerSecond: 32000 });
  mine.recorder.addEventListener('dataavailable', ({ data }) => { if (data.size) mine.parts.push(data); });
  mine.recorder.addEventListener('error', () => { ends(false); tell('The microphone stopped in the middle. Press once more.', true); });
  mine.stream.getAudioTracks()[0].addEventListener('ended', () => { if (now === mine) ends(); }); // it was pulled out
  mine.recorder.start();
  mine.began = performance.now();
  mine.does = 'hears';
  page.hears(true);
  loud(mine);
  tell('It listens. Press the microphone once more when you are done. Esc forgets it.');
  drawn();
}

/** How loud it is shows at the button, so one sees that it hears them */
function loud(mine) {
  const sound = mine.sound = new AudioContext();
  const meter = Object.assign(sound.createAnalyser(), { fftSize: 1024 });
  sound.createMediaStreamSource(mine.stream).connect(meter); // and to nothing else: nobody hears themselves
  const wave = new Float32Array(meter.fftSize);
  const seconds = mine.button.querySelector('time');
  let next = 10;
  mine.look = setInterval(() => {
    if (!mine.box.isConnected || !mine.box.checkVisibility()) { ends(false); return; } // its window was shut
    meter.getFloatTimeDomainData(wave);
    const most = wave.reduce((so, one) => Math.max(so, Math.abs(one)), 0);
    mine.loudest = Math.max(mine.loudest, most);
    mine.button.style.setProperty('--loud', Math.min(1, most * 3).toFixed(2));
    const spent = Math.floor((performance.now() - mine.began) / 1000);
    if (spent >= next) { next += 10; page.hears(true); } // whoever types is given up after a while, too
    seconds.textContent = `${Math.floor(spent / 60)}:${String(spent % 60).padStart(2, '0')}`;
    if (spent >= LONGEST) { tell(`That was ${LONGEST / 60} minutes, so it is written down now. Press once more to go on.`); ends(); }
  }, 100);
}

/** The microphone is let go at once, whatever comes of what it heard */
function quiet(mine) {
  clearInterval(mine.look);
  mine.sound?.close().catch(() => {});
  for (const track of mine.stream?.getTracks() ?? []) track.stop();
  mine.button.style.removeProperty('--loud');
  mine.button.querySelector('time').textContent = '';
}

/** It listens no longer. keep: what was said is written down */
async function ends(keep = true) {
  const mine = now;
  if (!mine || mine.does === 'writes') return;
  if (!keep || !mine.recorder) { now = null; page.hears(false); if (mine.recorder?.state === 'recording') mine.recorder.stop(); quiet(mine); drawn(); return; }
  mine.does = 'writes';
  drawn();
  const over = new Promise((done) => { mine.recorder.addEventListener('stop', done, { once: true }); });
  if (mine.recorder.state !== 'inactive') { mine.recorder.stop(); await over; }
  quiet(mine);
  const what = new Blob(mine.parts, { type: mine.recorder.mimeType });
  mine.parts = [];
  const said = what.size ? await ask('', { method: 'POST', body: what, headers: { 'Content-Type': what.type } }) : { text: '' };
  now = null;
  page.hears(false);
  drawn();
  if (said.trouble) { tell(said.trouble, true); state = { ...state, here: false }; return; } // is it still there? The next press asks anew
  if (!said.text) { tell(mine.loudest < SILENT ? 'The microphone was silent. Is it switched on, and is it the one that your browser uses?' : 'Hex heard no words in that. Press once more, and speak a little longer.', true); return; }
  written(mine, said.text);
}

/** The words go where the cursor was. Nothing is sent */
function written({ box, at }, text) {
  if (!box.isConnected || box.disabled || box.readOnly) { tell(`Its box is gone. You said: ${text}`, true); return; }
  const [from, to] = at.map((spot) => Math.min(spot, box.value.length));
  const [before, behind] = [box.value.slice(0, from), box.value.slice(to)];
  const whole = `${before && !/\s$/.test(before) ? ' ' : ''}${text}${behind && !/^[\s,.;:!?]/.test(behind) ? ' ' : ''}`;
  const room = box.maxLength >= 0 ? Math.max(0, box.maxLength - before.length - behind.length) : Infinity;
  const words = whole.slice(0, room);
  const free = !document.activeElement?.matches(typing) || document.activeElement === box; // nobody loses the word that they are just writing elsewhere
  if (free) { box.focus(); box.setSelectionRange(from, to); }
  if (!free || !document.execCommand('insertText', false, words)) { // that way Ctrl+Z takes it back
    box.setRangeText(words, from, to, 'end');
    box.dispatchEvent(new InputEvent('input', { bubbles: true }));
  }
  tell(words.length < whole.length ? `Not all of it had room in this box. The rest: ${whole.slice(room)}` : 'Read it, change what is wrong, and send it.', words.length < whole.length);
}

// ---- without Hex -------------------------------------------------------------------------------------------------
function shut() {
  const by = card?.by, inside = card?.contains(document.activeElement);
  card?.remove();
  card = null;
  if (inside) by.focus();
}

/** Not now: the microphone stays, and from now on it only asks whoever presses it */
function later() {
  const by = card?.by;
  shut();
  if (!state.asks) return;
  state = { ...state, asks: false, choice: 'later' };
  last = by;
  tell('Whenever you like: the microphone stays here.');
  ask('/later', { method: 'POST' });
}

/** A card beside a button: its title, its lines, and what can be pressed there, [[words, what it does, whether it is the usual one]]. more: what stands between */
function asking(button, title, lines, answers, { itself = false, trouble = '', more = [] } = {}) {
  const does = make('div', undefined, { className: 'does' });
  for (const [words, run, first] of answers) {
    const one = make('button', words, { type: 'button', className: first ? 'first' : '' });
    one.addEventListener('click', run);
    does.append(one);
  }
  card = make('div', undefined, { className: 'speakoffer', by: button, itself });
  card.setAttribute('role', 'dialog');
  card.setAttribute('aria-label', title);
  card.append(make('h3', title), ...(trouble ? [make('p', trouble, { className: 'trouble' })] : []), ...lines.map((line) => make('p', line)), ...more, does);
  (button.closest('dialog') ?? document.body).append(card); // behind a window that is open nothing can be pressed
  const [at, own] = [button, card].map((one) => one.getBoundingClientRect());
  const left = Math.max(8, Math.min(at.right - own.width, innerWidth - own.width - 8));
  const top = Math.max(8, at.top - own.height - 10 > 8 ? Math.min(at.top, innerHeight - 8) - own.height - 10 : Math.min(at.bottom + 10, innerHeight - own.height - 8));
  const large = card.currentCSSZoom ?? 1; // our toolset draws all of it larger on a large screen
  Object.assign(card.style, { left: `${(left - own.left) / large}px`, top: `${(top - own.top) / large}px` }); // it stands at 0, 0, and in a window with a frame of its own that isn't the corner of the page
  if (!itself) does.querySelector('.first').focus();
}

export const isHere = () => Boolean(state?.here);

/** Whether Hex itself shall go. Nothing happens before the yes, and its own uninstaller does it */
export function leaving(button) {
  if (card) shut();
  const can = !state.leave.at(-1).includes('Settings >'), all = make('input', undefined, { type: 'checkbox' }), line = make('label', undefined, { className: 'also' });
  line.append(all, ` Also delete what it has gathered, ${state.gathered}: its speech model, its settings and its history`);
  asking(button, 'Remove Hex?', state.leave, [
    ...(can ? [['Yes, remove Hex', async () => {
      const way = all.checked ? '/leave-all' : '/leave';
      shut();
      state = { ...state, leaves: true, coming: 'The uninstaller of Hex opens', looks: LOOKS };
      drawn();
      tell('The uninstaller of Hex opens. Go through it.');
      await ask(way, { method: 'POST' });
      clearTimeout(waits);
      waits = setTimeout(fresh, ASKS);
    }]] : []),
    [can ? 'No, keep it' : 'Good', shut, true],
  ], { trouble: state.trouble, more: can && state.gathered ? [line] : [] });
}

/** What it is, how large it is, and what happens then. Nothing is fetched before the yes. itself: nobody has pressed the microphone, the page asks */
function offered(button, itself = false) {
  const answers = [], say = (...one) => answers.push(one);
  const off = async () => { shut(); state = { ...state, asks: false, choice: 'off' }; drawn(); tell(`No microphone any more. ${page.back}`); await ask('/off', { method: 'POST' }); };
  if (!state.unfit) {
    say('Yes, fetch it', async () => {
      shut();
      state = { ...state, asks: false, coming: 'Hex is being fetched', looks: LOOKS };
      drawn();
      tell('Hex is being fetched. Go on meanwhile: its own setup opens when it is there.');
      await ask('/on', { method: 'POST' });
      clearTimeout(waits);
      waits = setTimeout(fresh, ASKS);
    }, true);
  }
  say(state.unfit ? 'Good' : 'Not now', later, Boolean(state.unfit));
  say('No, take the microphone away', off);
  asking(button, 'Speak instead of typing?', (state.unfit || state.offer).split('\n'), answers, { itself, trouble: state.trouble });
}
