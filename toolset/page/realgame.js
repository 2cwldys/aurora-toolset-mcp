// The module in the real game, as Test Module in the other toolsets. The game comes up in a window of its own, and only a button that somebody pressed starts it
import { $, answerOf, call, during, element, notice, read } from './small.js';
import { show } from './handover.js';

const WRONG = /^WRONG: /;

/** The game goes through a copy of it by itself. What is wrong stands first, and below all of it the pictures that it took, on one sheet */
async function goesThrough(name, back) {
  const { text, pictures = [] } = await during(`The game goes through ${name}. It closes again by itself`, answerOf('show_in_game', { how: 'check' }, { hand: `Neverwinter Nights goes through ${name}` }));
  const [head, ...rest] = text.split('\n').filter(Boolean), wrong = rest.filter((one) => WRONG.test(one));
  const list = (those, className) => { const out = element('ul', undefined, { className }); for (const one of those) out.append(element('li', one.replace(WRONG, ''))); return those.length ? out : null; };
  show(wrong.length ? 'The game found something' : 'All of it is there', [
    element('p', head.replace(/^[A-Z ]+: /, '')), list(wrong, 'wrong'), list(rest.filter((one) => !WRONG.test(one)), 'well'),
    ...pictures.map((src) => element('img', undefined, { src, alt: 'What the game showed at each place', className: 'walked' })),
  ], [['Back', () => inTheGame(back)], ['Good', null, true]]);
  $('ask').classList.add('walk');
}

/** back: what leads to where they came from, if they came from somewhere */
export async function inTheGame(back) {
  const { name, game } = await during('Looking for the game', read('handover'));
  const answers = [back ? ['Back', back] : ['Not now', null]], parts = [];
  if (!game.there) parts.push(element('p', 'The game itself was not found on this computer. setup looks for it once more, or its folder stands in settings.txt.'));
  else if (game.runs) parts.push(element('p', `Neverwinter Nights is open already. There: New Game > Other Modules > ${name}. Whoever is in ${name} goes back to the main menu first, and then sees it as it is now.`));
  else {
    const start = (how) => during('Starting the game', call('show_in_game', { how }, { hand: `Neverwinter Nights with ${name}` })).then((said) => notice(said.split('\n')[0], { long: 12000 })).catch((err) => notice(err.message, { bad: true, long: 12000 }));
    parts.push(element('p', `Neverwinter Nights starts in a window of its own, with ${name} as it is now. You can go on here meanwhile. What you change is seen there once the module is loaded anew.`),
      element('p', 'It takes the first one of your characters, unless you choose one.', { className: 'word' }),
      element('p', `Or let it test ${name} for you: it goes through a copy by itself, looks whether all of it is there, takes pictures and closes again. No sound, a minute or two, and this window waits for it.`, { className: 'word' }));
    answers.push(['Test it for me', () => goesThrough(name, back).catch((err) => notice(err.message, { bad: true, long: 12000 }))], ['Choose a character', () => start('choose')], ['Play it', () => start('play'), true]);
  }
  show('Play it in the game', parts, answers);
}
