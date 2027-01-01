// The window of the local agent. All that happens comes from the program as numbered lines (see window.py), so a page that is loaded anew shows the same talk again.
// Words of the agent, of a module or of a person are only ever put in as text, never as HTML.
import * as speak from './speak.js';

const $ = (id) => document.getElementById(id);
const story = $('story'), scroll = $('scroll'), words = $('words'), body = document.body;

const icon = (path) => {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  const line = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  line.setAttribute('d', path);
  svg.append(line);
  return svg;
};
const make = (tag, look = '', ...inside) => {
  const one = document.createElement(tag);
  if (look) one.className = look;
  one.append(...inside.filter((x) => x !== null && x !== undefined));
  return one;
};
/** A command in a hint, such as "/mend lets me look for it", is a button: it puts the command into the line, and Enter sends it */
const linked = (text) => text.split(/((?<![\w/\\.:])\/[a-z]{3,8}(?![\w/\\.]))/).map((part, n) => {
  if (n % 2 === 0) return part;
  const button = make('button', 'command', part);
  button.type = 'button';
  button.onclick = () => ask(`${part} `);
  return button;
});
const send = (place, what = {}) => fetch(place, { method: 'POST', body: JSON.stringify(what) }).then((r) => { if (!r.ok) throw new Error(String(r.status)); });
const say = (text) => send('said', { words: text }).catch(() => lost());

// ---- the talk ------------------------------------------------------------------------------------
let last = 0; // the number of the newest line that is shown
let steps = null; // the list that the running steps go into
let open = null; // a question that waits for an answer
let near = true; // whether the newest is in sight: only then the talk moves on by itself

const seconds = (s) => (s < 60 ? `${s < 10 ? s.toFixed(1) : Math.round(s)} s` : `${Math.floor(s / 60)} min ${Math.round(s % 60)} s`);

function marked(text) { // **bold** and `code`, the only two that a model writes inside a line
  return text.split(/(\*\*[^*]+\*\*|`[^`]+`)/).filter(Boolean).map((part) => {
    if (part.startsWith('**') && part.length > 4) return make('strong', '', part.slice(2, -2));
    if (part.startsWith('`') && part.length > 2) return make('code', '', part.slice(1, -1));
    return part;
  });
}

function told(text) { // lines of an answer as paragraphs and lists
  const out = [];
  let list = null;
  for (const line of text.split('\n')) {
    const point = line.match(/^\s*(?:([-*•])|(\d+)[.)])\s+(.*)$/);
    if (point) {
      const kind = point[1] ? 'UL' : 'OL';
      if (list?.tagName !== kind) out.push(list = document.createElement(kind));
      if (point[2] && !list.children.length) list.start = Number(point[2]);
      list.append(make('li', '', ...marked(point[3])));
    } else if (line.trim()) {
      list = null;
      out.push(make('p', '', ...marked(line.replace(/^#+\s*/, ''))));
    }
  }
  return out;
}

function closed() { // the steps of one wish become one line
  if (!steps) return;
  steps.count();
  steps.all.open = false;
  steps = null;
}

function begin() {
  const name = make('span'), all = make('details', 'steps', make('summary', '', icon('M9 6l6 6-6 6'), name)), list = make('ol');
  all.append(list);
  all.open = true;
  story.append(all);
  steps = { all, list, now: null, took: 0, failed: 0,
    count() {
      const n = list.children.length;
      name.textContent = `${n} ${n === 1 ? 'step' : 'steps'}${this.took ? `, ${seconds(this.took)}` : ''}${this.failed ? `, ${this.failed} did not work` : ''}`;
    } };
}

const lines = {
  you: (one) => { closed(); story.append(make('p', 'you', one.text)); wish(one); },
  answer: (one) => { closed(); const said = make('div', 'said', ...linked(one.text)); said.raw = one.text; story.append(said); },
  more: (one) => { // the next line of the same answer
    const said = story.lastElementChild;
    if (!said?.raw && said?.raw !== '') return lines.answer(one);
    said.raw += `\n${one.text}`;
    said.replaceChildren(...told(said.raw));
  },
  step: (one) => {
    if (!steps) begin();
    steps.now = make('li', 'step now', make('p', '', one.text, make('time')));
    steps.now.words = one.text;
    steps.list.append(steps.now);
    steps.count();
    works();
  },
  did: (one) => { // what became of the step
    const step = steps?.now;
    if (!step) return;
    step.querySelector('.far')?.remove();
    const [, ...asides] = step.children;
    step.className = `step ${one.fine ? 'fine' : 'failed'}`;
    const line = make('summary', '', step.words, one.took ? make('time', '', seconds(one.took)) : null);
    step.replaceChildren(one.text ? make('details', '', line, make('pre', '', one.text)) : make('p', '', ...line.childNodes), ...asides);
    steps.took += one.took ?? 0;
    steps.failed += one.fine ? 0 : 1;
    steps.count();
    steps.now = null;
    works();
  },
  note: (one) => (steps?.now ?? story).append(make('p', 'note', make('span', '', ...linked(one.text)))), // during a step it says something about that step
  trouble: (one) => { closed(); story.append(make('p', 'trouble', one.text)); },
  picture: (one) => {
    const image = make('img');
    image.src = one.src;
    image.alt = one.about || 'A picture of what was built';
    image.onload = follow;
    const frame = make('button', 'picture', image);
    frame.type = 'button';
    frame.title = 'Large';
    frame.onclick = () => { $('large').firstElementChild.src = one.src; $('large').firstElementChild.alt = image.alt; $('large').showModal(); };
    story.append(frame);
  },
  asks: (one) => {
    closed();
    const row = make('div');
    for (const [n, [typed, name]] of one.choices.entries()) {
      const button = make('button', n ? '' : 'first', name);
      button.type = 'button';
      button.onclick = () => say(typed);
      row.append(button);
    }
    open = make('section', 'asks', make('p', '', one.text), row);
    open.names = new Map(one.choices);
    open.else = one.else || 'Your answer';
    story.append(open);
    invite();
  },
  answered: (one) => { // without words: the question is no longer open
    if (!open) return;
    open.classList.add('answered');
    if (one.text) open.append(make('b', '', open.names.get(one.text) ?? one.text));
    open = null;
    invite();
  },
  new: () => { story.replaceChildren(); $('wishes').querySelector('ol').replaceChildren(); $('wishes').hidden = true; steps = open = null; },
};

function wish(one) {
  const where = story.lastElementChild, button = make('button', '', one.text);
  button.type = 'button';
  button.onclick = () => where.scrollIntoView({ behavior: 'smooth', block: 'start' });
  $('wishes').querySelector('ol').append(make('li', '', button));
  $('wishes').hidden = false;
}

function follow() {
  if (near) scroll.scrollTop = scroll.scrollHeight;
  $('down').hidden = near;
}
scroll.onscroll = () => { near = scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight < 60; $('down').hidden = near; };
$('down').onclick = () => { near = true; scroll.scrollTo({ top: scroll.scrollHeight, behavior: 'smooth' }); };

// ---- how it is right now ---------------------------------------------------------------------------
let since = 0, doing = '', part = null; // part: how far a long step is
const invite = () => { words.placeholder = open ? open.else : doing ? 'Add or change something' : 'What shall I build?'; called(); };

// the name of the page is seen where the window is not: a question waits, or the work is done
let module = '', ready = false;
const called = () => { document.title = `${open ? '? ' : ready ? '\u2713 ' : ''}${module ? `${module} - ` : ''}Aurora`; };
addEventListener('focus', () => { ready = false; called(); });

function works() { // a step that runs says itself what is done, and needs no second line for it
  $('doing').hidden = !doing || steps?.now?.words === doing;
  $('doing').querySelector('.what').textContent = doing;
  $('stop').hidden = !doing;
  far();
  invite();
  clock();
}

function far() { // below the step that runs
  document.querySelector('.far')?.remove();
  if (!doing || !part?.text) return;
  const bar = part.total ? make('progress') : null;
  if (bar) Object.assign(bar, { max: part.total, value: part.done });
  (steps?.now ?? $('doing')).append(make('p', 'far', bar, bar ? make('b', '', `${part.done} of ${part.total}`) : null, make('span', '', part.text)));
  follow();
}

const states = {
  doing: (what) => {
    ready = Boolean(doing) && !what.text && !document.hasFocus();
    doing = what.text;
    since = what.since * 1000;
    $('share').hidden = !what.share;
    $('share').value = what.share ?? 0;
    works();
  },
  far: (what) => { part = what; far(); },
  model: (what) => { $('model').textContent = what.name; $('model').hidden = !what.name; },
  memory: (what) => {
    $('memory').hidden = !what.all;
    $('memory').style.setProperty('--full', `${Math.round((100 * what.used) / what.all)}%`);
    $('memory').querySelector('span').textContent = `${what.used.toFixed(1)} of ${Math.round(what.all)} GB`;
  },
  module: (what) => { $('module').textContent = module = what.name ?? ''; called(); },
  fast: (what) => $('fast').setAttribute('aria-pressed', String(what.on)),
  speak: () => speak.fresh(), // the user wrote /speak
  preview: (what) => {
    const frame = $('preview');
    frame.hidden = !what.address;
    $('nothing').hidden = Boolean(what.address);
    if (what.address && frame.src !== what.address) frame.src = what.address;
  },
  program: (what) => { // whether this window can become a program of its own, and how far that is
    const [button, share] = [$('program'), $('program').querySelector('progress')];
    button.hidden = !what.offer && !what.text;
    button.disabled = !what.offer;
    button.querySelector('b').textContent = what.text || 'Make this a program';
    button.querySelector('span').textContent = what.trouble || (what.offer ? `Gets Electron: ${what.offer}` : '');
    share.hidden = !what.text;
    share.value = what.share ?? 0;
  },
  ideas: (what) => $('ideas').replaceChildren(...what.all.map(([title, text, path]) => {
    const button = make('button', '', icon(path), make('div', '', make('b', '', title), make('span', '', text)));
    button.type = 'button';
    button.onclick = () => ask(text);
    return button;
  })),
  world: (what) => { // what is said about the whole world: a click takes the line, to say it in another way
    fill('world', what.lines.map(([part, text, region]) => [text, text, '', region ? `${part}, ${region}` : part]), ([text]) => ask(`In the whole world, instead of "${text}": `));
    $('world').hidden = false;
    $('tell').querySelector('span').textContent = what.lines.length ? 'Say more about it' : 'What kind of world is it?';
  },
  modules: (what) => fill('modules', what.all.map(([name, when]) => [name, name, when]), ([name]) => say(`Open the module ${name}.`)),
  past: (what) => fill('past', what.all, ([name]) => say(`/resume ${name}`)),
  own: (what) => fill('own', what.all, ([name]) => ask(`Do ${name} once more: `)),
};

const ask = (text) => { words.value = text; grow(); words.focus(); words.setSelectionRange(text.length, text.length); }; // words that the user goes on with

function fill(id, all, does) {
  $(id).hidden = !all.length;
  $(id).querySelector('ol').replaceChildren(...all.map((one) => {
    const button = make('button', '', one[3] ? make('b', '', `${one[3]}: `) : null, one[1], one[2] ? make('span', '', one[2]) : null);
    button.type = 'button';
    button.title = one[1];
    button.onclick = () => does(one);
    return make('li', '', button);
  }));
}

function clock() {
  const so = doing ? seconds(Math.max(0, Math.floor((Date.now() - since) / 1000))).replace('.0', '') : '';
  $('doing').querySelector('time').textContent = so;
  if (steps?.now) steps.now.querySelector('time').textContent = steps.now.words === doing ? so : '';
}
setInterval(clock, 1000);

// ---- what comes from the program ---------------------------------------------------------------------
function lost() { $('gone').textContent = 'The agent is not running any more. Start it again with window.cmd.'; $('gone').hidden = false; doing = ''; works(); }
const news = new EventSource('news');
let away = 0;
news.onopen = () => { clearTimeout(away); $('gone').hidden = true; };
news.onerror = () => { clearTimeout(away); away = setTimeout(lost, 4000); };
news.onmessage = (event) => {
  const one = JSON.parse(event.data);
  if (one.now) states[one.now]?.(one);
  else if (one.n > last) {
    last = one.n;
    $('welcome').hidden = story.hidden = false;
    lines[one.is]?.(one);
    $('welcome').hidden = Boolean(story.children.length);
    follow();
  }
  document.documentElement.dataset.ready = String(last);
};

// ---- what the user does --------------------------------------------------------------------------------
function grow() { words.style.height = 'auto'; words.style.height = `${words.scrollHeight}px`; $('send').disabled = !words.value.trim(); }
let past = [], back = 0, typed = 0, writes = false;
words.oninput = () => { // it waits before its next step while somebody writes
  grow();
  const on = Boolean(words.value.trim()) && !words.value.startsWith('/');
  if (on === writes && (!on || Date.now() - typed < 3000)) return;
  typed = Date.now();
  writes = on;
  send('typing', { on }).catch(() => {});
};
$('say').onsubmit = (event) => {
  event.preventDefault();
  const text = words.value.trim();
  if (!text) return;
  past.push(text);
  back = 0;
  words.value = '';
  writes = false;
  near = true;
  grow();
  say(text);
};
words.onkeydown = (event) => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) { event.preventDefault(); $('say').requestSubmit(); }
  if ((event.key === 'ArrowUp' || event.key === 'ArrowDown') && past.length && (!words.value || back) && !event.shiftKey) {
    event.preventDefault();
    back = Math.max(0, Math.min(past.length, back + (event.key === 'ArrowUp' ? 1 : -1)));
    words.value = back ? past.at(-back) : '';
    grow();
  }
};
const stop = () => { if (!$('stop').hidden) send('stop').catch(() => lost()); };
$('stop').onclick = stop;
$('new').onclick = () => say('/new');
$('model').onclick = () => say('/model');
$('tell').onclick = () => ask('In the whole world: ');
$('fast').onclick = () => say('/fast');
$('program').onclick = () => send('program').catch(() => lost());
$('large').onclick = () => $('large').close();
const rail = () => { const small = matchMedia('(max-width: 1180px)').matches, shown = small ? body.classList.toggle('wide') : !body.classList.toggle('narrow'); $('aside').setAttribute('aria-expanded', String(shown)); };
$('aside').onclick = rail;
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && !$('large').open) { if (words.value) { words.value = ''; grow(); } else stop(); }
  if (event.ctrlKey && event.key.toLowerCase() === 'b') { event.preventDefault(); rail(); }
});

// the width of the preview
const split = $('split'), wide = (share) => { const part = Math.max(24, Math.min(68, share)); body.style.setProperty('--stage', `${part}%`); localStorage.setItem('stage', part); };
if (localStorage.getItem('stage')) wide(Number(localStorage.getItem('stage')));
split.onpointerdown = (event) => { split.setPointerCapture(event.pointerId); body.classList.add('moving'); };
split.onpointermove = (event) => { if (split.hasPointerCapture(event.pointerId)) wide(100 * (1 - event.clientX / innerWidth)); };
split.onpointerup = split.onpointercancel = () => body.classList.remove('moving');
split.onkeydown = (event) => { const way = { ArrowLeft: 2, ArrowRight: -2 }[event.key]; if (way) wide(parseFloat(getComputedStyle(body).getPropertyValue('--stage')) + way); };

// a few tiles, drawn like the ground of an area
const ground = $('tiles'), at = (x, y, z = 0) => `${120 + (x - y) * 17} ${26 + (x + y) * 8.4 - z * 15}`;
for (let x = 0; x < 6; x += 1) for (let y = 0; y < 6; y += 1) {
  const tile = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  tile.setAttribute('d', `M${at(x, y)}L${at(x + 1, y)}L${at(x + 1, y + 1)}L${at(x, y + 1)}Z`);
  ground.append(tile);
}
for (const [x, y, z] of [[2, 2, 1.7], [3, 2, 1.1], [4, 4, 0.6]]) {
  const house = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  house.setAttribute('d', `M${at(x, y + 1)}L${at(x, y + 1, z)}L${at(x + 1, y + 1, z)}L${at(x + 1, y + 1)}M${at(x + 1, y + 1, z)}L${at(x + 1, y, z)}L${at(x + 1, y)}M${at(x, y + 1, z)}L${at(x, y, z)}L${at(x + 1, y, z)}`);
  house.style.stroke = 'rgb(220 183 103 / 80%)';
  ground.append(house);
}
grow();
words.focus();

// speaking instead of typing: the same microphone as on the preview page. The agent waits before its next step while somebody speaks, as it does while they type
const hint = $('hint').textContent;
let hinted;
speak.start({ back: 'Write /speak on to have it back.', hears: (on) => send('typing', { on: on || Boolean(words.value.trim()) }).catch(() => {}), tell: (text, bad) => {
  $('hint').textContent = text;
  $('hint').className = bad ? 'said bad' : 'said';
  clearTimeout(hinted);
  hinted = setTimeout(() => { $('hint').textContent = hint; $('hint').className = ''; }, (bad ? 12000 : 6000) * (window.patience ?? 1));
} });
speak.beside(words);
