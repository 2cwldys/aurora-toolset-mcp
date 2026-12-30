// Words that go into the clipboard. A page that a phone has opened over the home network has no navigator.clipboard, for browsers give it only to this computer and to https. There the words are marked and
// copied, as pages did it before
export async function copied(words) {
  if (navigator.clipboard) return navigator.clipboard.writeText(words);
  const box = Object.assign(document.createElement('textarea'), { value: words, readOnly: true, className: 'copies' });
  (document.querySelector('dialog[open]') ?? document.body).append(box); // beside an open dialog nothing can be marked
  box.focus();
  box.setSelectionRange(0, words.length);
  const done = document.execCommand('copy');
  box.remove();
  if (!done) throw new Error('This browser lets no page copy. Mark the words with your finger instead.');
  return undefined;
}
