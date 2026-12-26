# Update 284: The guard greets your dwarf, and the baker remembers you

2026-12-25 · follows [update 283](0283-a-preview-can-t-become-ugly-any-more-without-someb.md)

## What changed

People stood, sat and swept, but nobody took notice of a player. Now one plain sentence is enough, for somebody new and for somebody who stands there already.

- **They greet whom you name:** "The guard greets dwarves with 'Well met, cousin!', and women with 'My lady.'" Race, class, level, good or evil, a red cloak, a letter or a guild count, too.
- **They remember:** "the second time she says 'You again!'", also after a fight or a theft. Until the game is closed, or for ever if you say so.
- **They warn, then act:** "If somebody draws a weapon in the hall, the guards say 'Put that away!', and after ten seconds they attack."
- **They run and call for help** when they are attacked or robbed. The guards nearby come.
- **They follow and lead:** the dog whoever feeds it, the squire the knight, the old man the player to the crypt, and he waits when you fall behind.
- **They know rain and hours:** inside when it rains, all at the long table at noon, the shop open from eight to six.

## What it does for you

A room is alive without a line of script. The preview shows on each person's card how they react, and the count of your wish says which of these sentences are in the module.

## Good to know

- Your own scripts stay. They run first, and "the guard no longer reacts to anything" puts everything back.
- What wasn't understood is named, such as "greets tall plumbers", and so is what is missing, such as a store beside the trader.
- Stealing is what a player takes out of somebody's pockets. Nobody notices an opened chest.
- Whether it feels right, only the game shows: try it with a character of your own.
- **Local agents** pass on your sentence as it is and need no other words. The call for each one stands in the list of what is still missing.
- **Pitfalls** six of them, from two guards too many to a well that was only a greeting, stand in [the list](../docs/PITFALLS.md) now.

## Commits in it

- Engine: a library can tell on the card of somebody what one doesn't see, and keep words that only it shall read
- The script au_react lets people greet, remember, warn, flee, follow and keep a shop's hours, and au_life knows rain and hours
- Engine: what a card tells of somebody stands in the kept results, too, and a sentence that makes nobody is not shown as a person
- Engine: a library can hear a whole part of a wish, and nobody else hears anything inside of it
- People greet, remember, warn, flee, follow and keep shop hours when a sentence for make_person says so
- What the user asks people to react to is counted, and found again in the module
- make_person says itself that people can react, so a small model finds it without a guide
- The shop's hours go to the innkeeper Marta, and not to the guard who only watches the merchant
- Guards who attack anyone who draws a weapon leave everybody else alone
- The shop's hours go to the trader, also when the line before is about everybody
