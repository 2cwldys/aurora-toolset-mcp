// This same toolset on a phone, in the network of one's home: home.mjs opens a door for it when somebody presses the button here, and the phone scans the way in. As long as that door is open, "Phone" stands in
// the bar above, and there it is shut again
import { $, during, element, notice, send } from './small.js';
import { show } from './handover.js';
import { scancode } from './scancode.js';

const wrong = (err) => notice(err.message, { bad: true, long: 20000 });
let now = { on: false, phones: [] }, seen = null;

/** What the server says of its door, also when a phone has just come in */
export function door(state) {
  const came = state.phones.length > now.phones.length ? state.phones.at(-1) : null;
  now = state;
  $('phone').hidden = !state.on;
  $('phone').lastElementChild.textContent = state.phones.length > 1 ? `${state.phones.length} phones` : 'Phone';
  $('phone').classList.toggle('in', state.phones.length > 0);
  if (seen?.isConnected && $('ask').open) return onPhone(seen.back);
  if (came) notice(`${came.name} is in. It shows this module, too.`, { long: 8000 });
  return undefined;
}

const asks = (what) => send('home', what).then(door);

/** back: what leads to where they came from, if they came from somewhere */
export function onPhone(back) {
  const parts = [], answers = [back ? ['Back', () => { seen = null; back(); }] : ['Close', null]];
  if (!now.on) {
    parts.push(element('p', 'Your phone shows this same module, with all that you can do here. What one of the two changes is on the other one at once.'),
      element('p', 'Phone and computer have to be in the same home network. Nobody from the internet gets in, and the way in is shut as soon as you close this window.', { className: 'word' }),
      element('p', 'Windows may ask once whether Node.js may be reached. Allow it for private networks, and only for those.', { className: 'word' }));
    answers.push(['Show the code', () => during('Opening it for your phone', asks({ do: 'open' })).then(() => onPhone(back)).catch(wrong), true]);
  } else {
    if (now.url) {
      const box = element('div', undefined, { className: 'scans' }), side = element('div');
      side.append(element('p', 'Hold the camera of your phone over it, and open what it finds. Or type this:'), element('p', now.url, { className: 'address' }), element('p', 'It counts for one phone and for ten minutes. Show it to nobody whom you don\'t want in here.', { className: 'word' }));
      box.append(scancode(now.url, 'The way in, for the camera of your phone'), side);
      parts.push(box);
    } else parts.push(element('p', now.phones.length ? 'The code has been used. Each phone needs one of its own.' : 'The code is too old now.'));
    if (now.phones.length) {
      const list = element('ul', undefined, { className: 'points' });
      for (const { name, since } of now.phones) list.append(element('li', `${name}, since ${new Date(since).toTimeString().slice(0, 5)}`));
      parts.push(element('h3', 'In here now'), list);
    }
    if (now.others.length) parts.push(element('p', `This is the network "${now.network}".`), ...now.others.map((name) => { const one = element('button', `Use "${name}" instead`, { type: 'button' }); one.addEventListener('click', () => asks({ do: 'open', name }).catch(wrong)); return one; }));
    answers.push(['Shut it', () => asks({ do: 'shut' }).then(() => notice('No phone gets in any more, and those that were in are out.', { long: 6000 })).catch(wrong)],
      ['Another code', () => asks({ do: 'anew' }).then(() => onPhone(back)).catch(wrong), !now.url]);
  }
  show('On my phone', parts, answers);
  seen = $('ask').querySelector('h2'); // as long as this heading stands there, the window is this one
  seen.back = back;
}
$('phone').addEventListener('click', () => { if (!$('ask').open) onPhone(); });
