// What an agent shows: the very same page as in a browser, over the area. It comes to the front by itself, and the area is there again as soon as something is chosen in the tree
import { $, notice, quieten } from './small.js';

export class Preview {
  constructor() {
    this.url = '';
    $('agent').addEventListener('click', () => { this.front($('shown').hidden); if (this.seen) $('shown').focus(); });
  }

  get seen() {
    return !$('shown').hidden;
  }

  /** shown: the address of the page, '' when the agent's program has ended. own: it came from words said here. look: it shows something right now */
  at({ shown, own = false, look }) {
    $('agent').hidden = !shown;
    if (this.url !== shown) $('shown').src = shown ? `${shown}${own ? '?alone' : ''}#whole` : 'about:blank'; // alone: it doesn't speak of an agent
    this.url = shown;
    if (!shown) this.front(false);
    else if (look && !this.seen) {
      if (!document.activeElement?.matches('#right input:not([type=checkbox]), #right textarea') && !$('ask').open) return this.front(true);
      $('agent').classList.add('new'); // nobody loses the word that they are just writing
      notice(`${own ? 'What you asked for is there' : 'Your agent shows you something'}. "Preview" above has it.`, { long: 8000 });
    }
  }

  front(yes) {
    $('shown').hidden = !yes;
    $('agent').setAttribute('aria-pressed', yes);
    if (yes) { $('agent').classList.remove('new'); quieten(); } // a line about what was before would lie on its buttons
  }
}
