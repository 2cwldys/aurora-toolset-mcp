// Something of somebody that is set with sliders while one sees it: their face. The engine says which sliders there are and how somebody looks with them (aurora_mcp/sliding.py), and what is kept goes the way of every
// other change, in words that an agent could say, too: "face number 12, jaw width +70%". Nothing is written before "Keep it"
import { Pictures } from './pictures.js';
import { $, element, read, thingsOf } from './small.js';

const DOTS = 640; // of the picture, each way
const STEP = 1; // percent. A wider one would round where somebody stands in the beginning
const PAUSE = 120; // ms without another move before it is drawn: the engine makes a whole head for each look
const TURN = 0.5; // degrees for each dot that the mouse goes

let pictures;
const signed = (much) => (much > 0 ? `+${much}` : `${much}`);

/** what: the name of the sliders, "face". key: of whom. -> [tool, what it is told], or null if they leave it */
export async function slides(what, key) {
  let its = await read('choices', `sliders ${what} of ${key}`), turn = 25, wanted = 0, drawn = 0, waits = 0, open = true;
  const changed = new Map();
  const box = $('ask'), form = element('form', undefined, { method: 'dialog' });
  const seen = element('div', undefined, { className: 'seenso' }), boxes = element('div', undefined, { className: 'sliders' }), said = element('p', undefined, { className: 'hint' });
  said.setAttribute('role', 'status');
  pictures ??= new Pictures(null, thingsOf, () => false, DOTS);

  /** One look after the other: what was moved meanwhile is in the next one */
  const draw = async () => {
    wanted += 1;
    if (drawn) return;
    drawn = 1;
    try {
      while (wanted && open) {
        wanted = 0;
        said.textContent = 'One moment \u2026';
        const picture = await pictures.take(`slid:${what}/${JSON.stringify({ of: key, start: its.start, set: Object.fromEntries(changed) })}`, { near: its.near, turn });
        if (picture && open) { seen.replaceChildren(picture); seen.dataset.of = JSON.stringify([its.start, ...changed]); }
      }
      said.textContent = 'Pull at the picture to turn it. Nothing is changed before you keep it.';
    } catch (err) { said.textContent = err.message; } finally { drawn = 0; }
  };
  const soon = () => { clearTimeout(waits); waits = setTimeout(draw, PAUSE); };

  const list = () => {
    const parts = new Map();
    for (const row of its.rows) {
      if (!parts.has(row.part)) parts.set(row.part, element('fieldset'));
      const place = parts.get(row.part);
      if (!place.childNodes.length) place.append(element('legend', row.part));
      const now = changed.get(row.name) ?? row.now, line = element('label', undefined, { className: 'slider' });
      const slider = element('input', undefined, { type: 'range', name: row.name, min: row.least, max: row.most, step: STEP, value: now });
      const much = element('output', signed(now));
      slider.setAttribute('aria-label', `${row.title}, from ${row.low} to ${row.high}`);
      slider.addEventListener('input', () => {
        const value = Number(slider.value);
        much.textContent = signed(value);
        if (value === row.now) changed.delete(row.name); else changed.set(row.name, value);
        back.disabled = !changed.size;
        soon();
      });
      slider.addEventListener('dblclick', () => { slider.value = row.now; slider.dispatchEvent(new Event('input')); });
      line.append(element('span', row.title), much, element('small', row.low), slider, element('small', row.high));
      place.append(line);
    }
    boxes.replaceChildren(...parts.values());
  };

  const row = element('div', undefined, { className: 'acts' }), other = element('button', 'Another person', { type: 'button', title: 'Somebody else to begin with. Each has a number, and with it the same one can be made again anywhere' });
  const back = element('button', 'As it was', { type: 'button', title: 'All sliders as they were in the beginning. A double click puts back a single one', disabled: true });
  other.addEventListener('click', async () => {
    const next = await read('choices', `sliders ${what} of ${key} from ${1 + Math.floor(Math.random() * 996)}`).catch((err) => { said.textContent = err.message; });
    if (!next || !open) return; // whoever has left meanwhile, or has opened it anew: the box is the same one
    its = next;
    changed.clear();
    back.disabled = true;
    list();
    draw();
  });
  back.addEventListener('click', () => { changed.clear(); back.disabled = true; list(); draw(); });
  row.append(other, back);
  seen.addEventListener('pointerdown', (event) => {
    const [from, was] = [event.clientX, turn];
    seen.setPointerCapture(event.pointerId);
    seen.onpointermove = (now) => {
      turn = was + (now.clientX - from) * TURN;
      const [picture, pen] = [pictures.again({ near: its.near, turn }), seen.querySelector('canvas')?.getContext('2d')];
      if (!picture || !pen) return;
      pen.clearRect(0, 0, DOTS, DOTS); // on the same one, so nothing goes from below a finger
      pen.drawImage(picture, 0, 0);
    };
    seen.onpointerup = seen.onpointercancel = () => { seen.onpointermove = null; };
  });
  const left = element('div', undefined, { className: 'left' }), both = element('div', undefined, { className: 'shape' }), answers = element('div', undefined, { className: 'answers' });
  left.append(seen, said, row);
  both.append(left, boxes);
  const not = element('button', 'Not now', { type: 'button' });
  answers.append(not, element('button', 'Keep it', { className: 'first' }));
  form.append(both, answers);
  box.className = 'form shaping';
  box.replaceChildren(element('h2', `${its.title}: ${its.who}`), form);
  list();
  box.showModal();
  draw();
  const kept = await new Promise((done) => {
    const end = (given) => { open = false; box.oncancel = null; clearTimeout(waits); if (box.open) box.close(); done(given); };
    box.oncancel = () => end(false);
    not.addEventListener('click', () => end(false));
    form.addEventListener('submit', (event) => { event.preventDefault(); end(true); });
  });
  pictures.gone();
  if (!kept) return null;
  const { tool, given } = await read('choices', `slid ${what} of ${key} from ${its.start} ${JSON.stringify(Object.fromEntries(changed))}`);
  return [tool, given];
}
