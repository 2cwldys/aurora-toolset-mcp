<!-- wiki: 🏦 | A bank for players | Gold and things that are still there after a restart, with interest and loans, from one sentence | bank -->
# A bank for players

Call `make_system` with the words of the user. It needs no variables and no database program: what players leave there is kept by the game.

## One call
`make_system(what="a bank in Millbrook that keeps gold and things, with 2 % interest a week")` places a banker, or takes one who stands there. Players say "I want to see my account."

## What can be said
Each works in the first sentence and later by itself. Then only this changes.
- **Where:** "a bank in Millbrook", "another banker in Old Mill". All bankers know the same accounts.
- **Who:** "Mara is the banker", "a bank in Millbrook run by a dwarf in a black robe".
- **What gold earns:** "2 % interest a week", "half a percent interest a day", "no interest", "interest on at most 10,000 gold", "all gold earns interest".
- **Loans:** "players can borrow up to 1000 gold, and it grows by 5 % a week", "loans are free", "nobody can borrow".
- **Things:** "the bank keeps 30 things for each player", "only gold, no things".

`make_system(what="how is the bank?")` reads it back. `make_system(what="take the bank away")` ends it: the banker stays, and with a new bank all accounts are there again.

## How it goes
- Sums: 100, 1000, 10000 or all of it. Any other sum players say in the chat, and nobody else hears it.
- Interest counts real days, also while the server is off. Only what lay there all the time earns: gold that came a minute before earns nothing yet.
- A loan counts for the player and not for the character. Whoever makes a new character gets no second one, and can pay what the old one owes.
- Things: players click on them in their bag. Not taken: bags, what is cursed, and what belongs to the plot.
- Each time the character is saved at once, so a crash neither doubles gold nor loses it.

## What it is made of
- Variables of the module: AU_BANK_INTEREST and AU_BANK_COSTS (200 is 2 %), AU_BANK_DAYS, AU_BANK_MOST, AU_BANK_LEND, AU_BANK_THINGS.
- The script `au_bank` at OnPlayerChat and OnPlayerTarget of the module, the talk `au_bank`, and AU_BANK = 1 on each banker.
- All of it is kept in the campaign database `au_bank`.
- A settlement has a storage with a bank of its own: guide `towns`. Both work beside each other, with accounts of their own.
