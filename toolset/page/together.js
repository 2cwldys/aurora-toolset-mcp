// Playing a module with others: friends whose game gets the haks by itself (NWSync), or by a program (DeltaPatcher), and a server of one's own on Linux with NWNX. The folder for it is written by the libraries
// "sharing" and "nwnx" with the tools that an agent has. Here is what they answer, in steps, with a button beside each line that is typed elsewhere
import { $, call, during, element, notice } from './small.js';
import { show } from './handover.js';
import { copied } from '../view/copied.js';

const LINE = /^(.*?)((?:nwserver -module|deltapatcher (?:project|--project)|scp -r|ssh |cd |bash server\.sh start$).*?)(?: {2,}\((.+)\))?$/; // what is typed elsewhere, at the end of a line

/** The answer of such a tool as something to go through: its steps by number, what is typed elsewhere with "Copy", and what is missing on top */
export function told(said) {
  const box = element('div', undefined, { className: 'told' }), last = [];
  let steps = null;
  const filled = (one, words) => {
    const [, before, code, more] = LINE.exec(words) ?? [null, words, ''];
    for (const part of before.split(/(https:\/\/github\.com\/[\w/.-]*\w)/)) one.append(part.startsWith('https://') ? element('a', part, { href: part, target: '_blank', rel: 'noopener' }) : part);
    if (!code) return one;
    const line = element('div', undefined, { className: 'line' }), copy = element('button', 'Copy', { type: 'button' });
    copy.addEventListener('click', async () => { await copied(code); copy.textContent = 'Copied'; });
    line.append(element('pre', code), copy);
    one.append(line, more ? element('p', `${more[0].toUpperCase()}${more.slice(1)}.`, { className: 'note' }) : '');
    return one;
  };
  for (const words of said.split('\n').map((one) => one.trim()).filter(Boolean)) {
    const [, number, step] = /^(\d)\. (.+)$/.exec(words) ?? [], [, head, rest] = /^([A-Z][A-Z ]{8,})(?:[:,] ?(.*))?$/.exec(words) ?? [];
    if (number) {
      if (!steps) box.append(steps = element('ol', undefined, { start: Number(number) }));
      steps.append(filled(element('li'), step));
      continue;
    }
    steps = null;
    if (/^MISSING OR BROKEN|^LOOK|^Note/.test(words)) last.push(element('p', words.replace(/^(?:LOOK|Note): (.)/, (_, letter) => letter.toUpperCase()).replace(/^MISSING OR BROKEN/, 'Missing or broken')));
    else if (head) box.append(element('h3', `${head[0]}${head.slice(1).toLowerCase()}`), ...(rest ? [filled(element('p'), `${rest[0].toUpperCase()}${rest.slice(1)}`)] : []));
    else box.append(filled(element('p'), words));
  }
  if (last.length) box.prepend(element('h3', 'Look at this first'), ...last, element('h3', 'What was made'));
  return box;
}

/** back(): what was there before. pack(): a folder and a .zip for players */
export function together(back, pack) {
  const wrong = (err) => notice(err.message, { bad: true, long: 12000 });
  const home = () => together(back, pack);
  const field = (label, more) => { const line = element('label', label, { className: 'named' }), input = element('input', undefined, { autocomplete: 'off', spellcheck: false, ...more }); line.append(input); return [line, input]; };

  /** parts: what is filled in. does: [[name of a button, the sentence that the tool gets, or "" for nothing]]. Its answer stands below them */
  const asks = (title, parts, tool, does) => {
    const answer = element('div', undefined, { className: 'answer' }), row = element('div', undefined, { className: 'acts' });
    for (const [n, [name, words]] of does.entries()) {
      const button = element('button', name, { type: 'button', className: n ? '' : 'first' });
      button.addEventListener('click', () => { const what = words(); if (what) during('Getting it ready', call(tool, { what })).then((said) => answer.replaceChildren(told(said))).catch(wrong); });
      row.append(button);
    }
    show(title, [...parts, row, answer], [['Back', home], ['Close', null]]);
    $('ask').classList.add('broad');
  };

  const friends = (by) => {
    const [line, address] = field('The address of your web space', { type: 'url', maxLength: 200, placeholder: 'https://files.example.org/village' });
    const where = () => (address.value.trim() ? `, my address is ${address.value.trim()}` : '');
    asks(by === 'nwsync' ? 'Friends get your haks by themselves' : 'Friends get your haks with DeltaPatcher',
      [element('p', by === 'nwsync' ? 'NWSync is a part of the game: your server tells each friend where the files are, and their game gets what it lacks. They install nothing.'
        : 'DeltaPatcher is a program of its own. It puts the files of your haks into the folder development of your friends, and each change is small.', { className: 'word' }), line],
      'play_with_friends', [['Get it ready', () => `${by === 'nwsync' ? 'let my friends play this' : 'with DeltaPatcher'}${where()}`], ...(by === 'nwsync' ? [['It doesn\'t work', () => `my friend can't join${where()}`], ['Clean it up', () => 'clean it up']] : [])]);
  };
  const server = () => {
    const [called, name] = field('What the server is called', { maxLength: 60 }), [many, players] = field('How many players', { type: 'number', min: 1, max: 255, value: 20 }), [at, port] = field('Its port', { type: 'number', min: 1024, max: 65535, value: 5121 });
    const log = element('textarea', undefined, { rows: 3, spellcheck: false, placeholder: 'Something is wrong? Put the lines of its log in here' }), below = element('label', 'Its log', { className: 'named', hidden: true }), all = element('div', undefined, { className: 'three' });
    below.append(log);
    all.append(called, many, at);
    asks('A server of your own on Linux', [element('p', 'A folder with your module, its haks and all settings. NWNX is in it, which gives scripts more functions and events. Passwords are written into its file passwords.env.', { className: 'word' }), all, below],
      'nwnx_server', [['Get it ready', () => `run my module for ${Number(players.value) || 20} players, port ${Number(port.value) || 5121}${name.value.trim() ? `, called "${name.value.trim().replaceAll('"', '')}"` : ''}`],
      ['Get the includes', () => 'get the includes'], ['What is wrong?', () => { below.hidden = false; log.focus(); return log.value.trim() && `what went wrong:\n\n\n${log.value.trim()}`; }]]);
  };

  const list = element('div', undefined, { className: 'ways' });
  for (const [title, words, does] of [['With NWSync', 'Friends join your server, and their game gets your haks by itself. The best way', () => friends('nwsync')],
    ['With DeltaPatcher', 'If NWSync is too much, or doesn\'t work for you', () => friends('patcher')],
    ['A server of your own on Linux', 'With NWNX, for a world that is always open', server],
    ['Each plays alone', 'A folder and a .zip with all that the module needs', pack]]) {
    const one = element('button', undefined, { type: 'button' });
    one.append(element('b', title), element('span', words));
    one.addEventListener('click', () => Promise.resolve(does()).catch(wrong));
    list.append(one);
  }
  show('Play it with others', [list], [['Back', back], ['Close', null]]);
}
