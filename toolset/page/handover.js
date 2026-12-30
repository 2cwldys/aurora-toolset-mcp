// Where the module lies, what opens it, and how all that was made here comes into the user's own one: only after a yes that names the file, and the one of before stays beside it
import { $, FAR, call, during, element, notice, read } from './small.js';
import { inTheGame } from './realgame.js';

const OPENS = { aurora: (name) => `Aurora toolset: File > Open > ${name}`, moonglow: (name) => `Moonglow: File > Open Module > ${name}` };

/** The dialog with these parts, and a button for each answer: [words, what it does, is it the first one]. Esc shuts it */
export function show(title, parts, answers) {
  const box = $('ask');
  const row = element('div', undefined, { className: 'answers' });
  for (const [words, does, first] of answers) {
    const button = element('button', words, { type: 'button', className: first ? 'first' : '' });
    button.addEventListener('click', () => { box.close(); does?.(); });
    row.append(button);
  }
  box.className = 'hand';
  box.oncancel = null;
  box.replaceChildren(element('h2', title), ...parts.filter(Boolean), row);
  if (!box.open) box.showModal();
}

function opened(about, name) {
  const list = element('ul');
  for (const words of [`The game: New Game > Other Modules > ${name}`, ...Object.keys(about.others).filter((one) => OPENS[one]).map((one) => OPENS[one](name))]) list.append(element('li', words));
  return list;
}

export async function handOver() {
  const about = await during('Looking at both modules', read('handover'));
  const own = about.own.replace(/\.mod$/, '');
  const lies = element('p', `All that you did is saved in ${about.name}.mod already. It lies in ${about.folder}, where these find it:`);
  const plays = about.game.there && !FAR ? [['Play it in the game', () => inTheGame(handOver).catch((err) => notice(err.message, { bad: true, long: 12000 }))]] : [];
  if (!about.copy) return show('Your module is ready', [lies, opened(about, about.name)], [...plays, ['Good', null, true]]);
  const mine = element('p', undefined, { className: 'word' });
  const answers = [['Not now', null], ...plays];
  if (!about.new) mine.textContent = `${about.own} has all of it, too.`;
  else if (about.changed) mine.textContent = `${about.own} was changed after it was opened here, by you or by another program. So nothing is written over it. What you made here is whole in ${about.copy}.`;
  else {
    mine.textContent = `That is a copy to work in. Your ${about.own} is still as it was before.`;
    answers.push([`Put it into ${about.own}`, () => put(about, own).catch((err) => notice(err.message, { bad: true, long: 12000 })), true]);
  }
  show('Hand over', [lies, opened(about, about.name), mine], answers.some(([, , first]) => first) ? answers : [...plays, ['Good', null, true]]);
}

/** The engine remembers how both files are now. It only does it after the yes if they are still the same then */
async function put(about, own) {
  await call('update_original', { module: own }, { hand: `Asked about ${about.own}` });
  const words = `Shall ${about.own} get all that you made here? The one of now stays beside it as ${own}_before_...BackupMod, with the day and the time in its name.`;
  show(`Into your own ${about.own}`, [element('p', words), about.changed === null ? element('p', `Nobody knows whether it was changed after the copy was made. If it was, that is lost in the new one.`, { className: 'word' }) : null], [
    ['No', null],
    [`Yes, put it into ${about.own}`, async () => {
      try {
        const said = await during(`Putting it into ${about.own}`, call('update_original', { module: own, user_said: `Yes, put it into ${about.own}` }, { hand: `${about.own} gets all of it` }));
        const kept = /[^\s\\/]+\.BackupMod/.exec(said)?.[0];
        if (!kept) { notice(`Nothing was changed: one of the two files is another one than a moment ago. Look at both once more, then press "Hand over" again.`, { bad: true, long: 12000 }); return; }
        show(`${about.own} has it`, [element('p', `The version before is ${kept}, beside it. Give it the ending .mod, and it opens like any other.`), element('p', 'What comes next:'), opened(about, own)], [['Good', null, true]]);
      } catch (err) { notice(err.message, { bad: true, long: 12000 }); }
    }, true]]);
}
