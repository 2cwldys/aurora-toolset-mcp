// A window of a module as the game draws it: rows and columns with texts, buttons and pictures in them, in the game's own frame and letters if they are there. data: what the engine says of it
// (aurora_mcp/windowbook.py: page, pictured). Whoever shows it says what a click on a part does, or lets somebody try it
const AROUND = 4; // free around each part, in points
const HOLDS = new Set(['row', 'column', 'frame']);
const known = new Set(); // letters that this page has already

const make = (tag, words, more = {}) => Object.assign(document.createElement(tag), words === undefined ? {} : { textContent: words }, more);

/** The letters of the game, once */
export async function letters(from) {
  if (!from || known.has(from)) return;
  known.add(from);
  const face = new FontFace('of the game', await (await fetch(from)).arrayBuffer());
  document.fonts.add(await face.load());
}

/** Whether a part takes what room there is above and below it */
const grows = (part) => !part.h && (part.kind === 'row' ? part.below.length > 0 && part.below.every((one) => one.kind === 'space' || grows(one)) : HOLDS.has(part.kind) ? part.kind === 'frame' || part.below.some(grows) : true);

/** places: a path before each picture. tries: {said(words), opens(name), ends()} if somebody tries it: then its fields can be filled in and its buttons do something */
export function windowOf(data, { places = '', tries = null } = {}) {
  const box = make('div', undefined, { className: 'nui' }), values = {}, pressed = new Map();
  const picture = (name) => data.pictures?.[name] && `url("${new URL(`${places}${data.pictures[name]}`, document.baseURI)}")`; // whole: in the style sheet a part of an address counts from there
  const framed = (one, name, edge) => { const its = picture(name); if (its) one.style.borderImage = `${its} ${edge} fill / ${edge}px`; };
  box.style.width = `${data.w}px`;
  box.style.height = `${data.h}px`;
  box.classList.toggle('nui-bare', !data.border);
  box.classList.toggle('nui-through', data.through);
  if (!data.through) framed(box, 'nui_windowh', 3);
  if (data.bar) {
    const bar = make('header', data.title);
    framed(bar, 'nui_header', 3);
    if (data.cross) {
      const cross = make('button', data.pictures?.nui_close ? '' : '\u00d7', { type: 'button', title: 'Close', tabIndex: tries ? 0 : -1 });
      cross.style.backgroundImage = picture('nui_close') || '';
      if (tries) cross.addEventListener('click', () => tries.ends());
      bar.append(cross);
    }
    box.append(bar);
  }

  /** What a button does when somebody tries it */
  const press = (part) => {
    const { runs, opens, closes } = part.does;
    const kept = Object.entries(values).map(([name, value]) => `${name} = ${typeof value === 'string' ? `"${value}"` : Number(value)}`);
    tries.said([runs ? `The script ${runs} runs${kept.length ? `, and the player has ${kept.join(', ')}` : ''}` : kept.length ? `The player has ${kept.join(', ')}` : '', opens ? `The window ${opens} opens` : closes ? 'The window closes' : ''].filter(Boolean).join('. ') || 'Nothing happens with it yet');
    if (opens) tries.opens(opens); else if (closes) tries.ends();
  };

  const kinds = {
    text: (part) => make('span', part.words, { className: 'nui-words' }),
    'long text': (part) => make('div', part.words, { className: 'nui-words' }),
    space: () => make('i'),
    bar: (part) => { const inner = make('i'); inner.style.width = `${100 * (Number(part.start) || 0)}%`; return inner; },
    color: () => make('div', undefined, { className: 'nui-rainbow' }),
    slider: (part) => {
      const one = make('input', undefined, { type: 'range', min: part.low ?? 0, max: part.high ?? 10, value: part.start ?? 0, disabled: !tries });
      one.addEventListener('input', () => { values[part.name] = Number(one.value); });
      return one;
    },
    input: (part) => {
      const one = make(part.lines ? 'textarea' : 'input', undefined, { value: part.start ?? '', placeholder: part.words, maxLength: part.high || 200, readOnly: !tries, tabIndex: tries ? 0 : -1 });
      one.addEventListener('input', () => { values[part.name] = one.value; });
      return one;
    },
    tick: (part) => {
      const one = make('label'), mark = make('input', undefined, { type: 'checkbox', checked: Boolean(part.start), disabled: !tries });
      mark.addEventListener('change', () => { values[part.name] = mark.checked; });
      one.append(mark, make('span', part.words));
      return one;
    },
    choice: (part) => {
      const one = make('select', undefined, { disabled: !tries });
      one.append(...(part.those ?? []).map((words, n) => make('option', words, { value: n, selected: n === (part.start ?? 0) })));
      one.addEventListener('change', () => { values[part.name] = Number(one.value); });
      return one;
    },
    options: (part) => {
      const one = make('div', undefined, { className: part.across === 0 ? 'nui-across' : '' });
      one.append(...(part.those ?? []).map((words, n) => {
        const row = make('label'), mark = make('input', undefined, { type: 'radio', name: `${data.code} ${part.way}`, checked: n === part.start, disabled: !tries });
        mark.addEventListener('change', () => { values[part.name] = n; });
        row.append(mark, make('span', words));
        return row;
      }));
      return one;
    },
    tabs: (part) => {
      const one = make('div', undefined, { className: part.across === 1 ? '' : 'nui-across' });
      const all = (part.those ?? []).map((words, n) => {
        const tab = make('button', words, { type: 'button', tabIndex: tries ? 0 : -1, className: n === part.start ? 'nui-on' : '' });
        framed(tab, n === part.start ? 'nui_button_a' : 'nui_button_n', 4);
        tab.addEventListener('click', () => { if (!tries) return; values[part.name] = n; all.forEach((other, k) => { other.className = k === n ? 'nui-on' : ''; framed(other, k === n ? 'nui_button_a' : 'nui_button_n', 4); }); });
        return tab;
      });
      one.append(...all);
      return one;
    },
    picture: (part) => {
      const its = data.pictures?.[part.words.toLowerCase()];
      if (!its) return make('span', part.words, { className: 'nui-lacks' });
      const one = make('img', undefined, { src: `${places}${its}`, alt: '', draggable: false });
      one.style.objectFit = { 1: 'cover', 3: 'none', 5: 'fill' }[part.fit] ?? 'contain';
      one.style.objectPosition = { 1: 'left', 2: 'right' }[part.pictureside] ?? 'center';
      return one;
    },
  };
  for (const kind of ['button', 'switch', 'picture button'])
    kinds[kind] = (part) => {
      const one = make('button', undefined, { type: 'button', tabIndex: tries ? 0 : -1 }), rests = part.start ? 'nui_button_a' : 'nui_button_n';
      one.append(kind === 'picture button' ? kinds.picture(part) : make('span', part.words));
      framed(one, rests, 4);
      one.addEventListener('pointerenter', () => framed(one, 'nui_button_h', 4));
      one.addEventListener('pointerleave', () => framed(one, pressed.get(part) ? 'nui_button_a' : rests, 4));
      if (tries) one.addEventListener('click', () => { if (kind === 'switch') { pressed.set(part, !(pressed.get(part) ?? part.start)); values[part.name] = pressed.get(part); } press(part); });
      return one;
    };

  const draw = (part, into) => {
    const held = HOLDS.has(part.kind), one = make('div', undefined, { className: `nui-part nui-${part.kind.replace(' ', '')}` });
    one.dataset.way = part.way;
    if (held) one.append(...part.below.map((below) => draw(below, part.kind)));
    else one.append(kinds[part.kind]?.(part) ?? make('span', `A ${part.kind}`, { className: 'nui-lacks' }));
    if (tries && part.start !== undefined && part.name && !['text', 'long text', 'bar'].includes(part.kind)) values[part.name] ??= part.start;
    const free = part.kind === 'row' || part.kind === 'column' ? 0 : part.margin ?? AROUND;
    one.style.margin = `${free}px`;
    if (into === 'row') { one.style.flex = part.w ? `0 0 ${part.w}px` : '1 1 0'; if (part.h) one.style.height = `${part.h}px`; } else {
      one.style.flex = part.h ? `0 0 ${part.h}px` : grows(part) ? '1 1 0' : '0 0 auto';
      if (part.w) one.style.width = `${part.w}px`;
    }
    if (part.kind === 'frame' && part.border !== false) one.classList.add('nui-edged');
    if (part.kind === 'long text' && part.border) one.classList.add('nui-edged');
    if (part.kind === 'text') one.style.justifyContent = { 0: 'center', 2: 'flex-end' }[part.side] ?? 'flex-start';
    if (/^#/.test(part.color)) one.style.color = part.color;
    if (part.tip) one.title = part.tip;
    return one;
  };
  const body = draw(data.root, 'column');
  body.classList.add('nui-body');
  if (data.pictures?.nui_checkbox_n) for (const [name, what] of [['tick', 'nui_checkbox_n'], ['ticked', 'nui_checkbox_x'], ['ring', 'nui_radial_n'], ['ringed', 'nui_radial_x'], ['down', 'nui_shld_down'], ['knob', 'nui_slider'], ['fills', 'nui_progress']]) if (picture(what)) box.style.setProperty(`--${name}`, picture(what));
  box.append(body);
  return box;
}
