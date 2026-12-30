// The module in the real game, as Test Module in the other toolsets. The game comes up in a window of its own, and only a button that somebody pressed starts it
import { call, during, element, notice, read } from './small.js';
import { show } from './handover.js';

/** back: what leads to where they came from, if they came from somewhere */
export async function inTheGame(back) {
  const { name, game } = await during('Looking for the game', read('handover'));
  const answers = [back ? ['Back', back] : ['Not now', null]], parts = [];
  if (!game.there) parts.push(element('p', 'The game itself was not found on this computer. setup looks for it once more, or its folder stands in settings.txt.'));
  else if (game.runs) parts.push(element('p', `Neverwinter Nights is open already. There: New Game > Other Modules > ${name}. Whoever is in ${name} goes back to the main menu first, and then sees it as it is now.`));
  else {
    const start = (how) => during('Starting the game', call('show_in_game', { how }, { hand: `Neverwinter Nights with ${name}` })).then((said) => notice(said.split('\n')[0], { long: 12000 })).catch((err) => notice(err.message, { bad: true, long: 12000 }));
    parts.push(element('p', `Neverwinter Nights starts in a window of its own, with ${name} as it is now. You can go on here meanwhile. What you change is seen there once the module is loaded anew.`),
      element('p', 'It takes the first one of your characters, unless you choose one.', { className: 'word' }));
    answers.push(['Choose a character', () => start('choose')], ['Play it', () => start('play'), true]);
  }
  show('Play it in the game', parts, answers);
}
