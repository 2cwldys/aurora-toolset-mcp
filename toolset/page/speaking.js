// The microphone of the preview page (view/speak.js) beside the boxes of our own toolset in which somebody says what they want: the wish in the palette, the line for the agent, and each question that is answered in words. Never beside code, a
// path or a name of the game's own kind: nobody says those, and the key of Hex writes there, too. The engine has no part in it, so one can speak while it is at work
import * as speak from '../view/speak.js';
import { $, notice } from './small.js';

const WORDS = 200; // letters. A box with less room asks for a name or a number
const inWords = (box) => !box.disabled && box.getAttribute('spellcheck') !== 'false' && (box.matches('textarea') || (box.type === 'text' && box.maxLength >= WORDS));

speak.start({ tell: (words, bad) => notice(words, { bad, long: bad ? 9000 : 5000 }), back: 'The options bring it back: voice input.' });
speak.beside($('wish'));
speak.beside($('tell'));

const question = $('ask');
new MutationObserver(() => { for (const box of question.querySelectorAll('textarea, input')) if (inWords(box)) speak.beside(box); }).observe(question, { childList: true, subtree: true });
question.addEventListener('close', () => speak.fresh()); // the options are such a window, too
