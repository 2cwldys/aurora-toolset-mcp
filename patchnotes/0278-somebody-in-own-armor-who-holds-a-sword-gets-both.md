# Update 278: Somebody in own armor who holds a sword gets both

2026-12-25 · follows [update 277](0277-how-well-a-hard-wish-came-true-is-counted-more-str.md)

## What changed

- **The sword goes into the hand.** "A knight in spiked black plate with a sword" was heard as plate with a sword painted on it. That was refused, and the knight wore the plain plate of the game. "With a ragged cloak and a sword" painted the sword onto the cloak and left the hand empty, and "with blue eyes" put an eye on the chest. Now he wears the spiked plate and the ragged cloak, and holds the sword.
- **A sword on the chest is an emblem.** "Steel plate with a golden sword on the chest" was made by nobody. What counts now is whether your words say that it is on what they wear: on the chest, on the back, painted, embroidered.
- **The names that we give are understood when you say them.** A suit with runes is called Runed Steel Plate, yet "a knight in runed steel plate" got the plate of the game in another color. "A jeweled longsword" was a plain one, though ours are called that. Runed, runic, jeweled and gold trimmed are known everywhere now: for armor, cloaks, weapons and pictures.
- **Own armor and cloaks are played before each push.** A suit of an own shape, a knight in runed plate with a ragged cloak and a sword, a king in robes, and both the suit and the cloak changed afterwards. Armor was the last library without such a kept result, so from now on whatever a library adds needs one.

## What it does for you

*"Bran is a knight in runed steel plate with a ragged black cloak and a longsword."* He wears both and holds it.

## Good to know

- Without a word such as "on the chest" a sword, a hammer or an axe is always one to hold. Other signs, such as a lion or a sun, are emblems as before.
- "With a wolf" beside own armor is still an emblem on the chest, not an animal at his side. Ask for the wolf in a sentence of its own.
- Tried on paper. Not tried in the real toolset again.
- **Local agents** get the same: the words are read by the tools, not by the model. For who works on the server, `kept.py new` and `accept` now stop at the first answer that differs. Own armor took more than ten minutes before, and five now.
- **Pitfalls** three are written down in [the list](../docs/PITFALLS.md), with their tests: the sword that was painted on, the words of our own names, and the check that made everything to its end.

<!-- together: armor, cloaks and weapons read the same words, "with a sword" and "runed", so they had to learn them at once -->

## Commits in it

- Somebody in own armor or an own cloak who holds a sword gets both, and a sword on the chest is an emblem
- Runed, jeweled, gold trimmed: the words in the names that we give are understood when you say them
- Keeping the result of a wish takes half the time: the first answer that differs is enough
- Own armor and cloaks are played on GitHub, too, and no library is left out any more
