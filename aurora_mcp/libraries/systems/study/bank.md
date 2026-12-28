<!-- study: feature | 🏦 | A bank for players | Gold and things that are still there after a restart. Interest, loans and a room for things, each in one sentence | bank, make_system | bank_hall.webp -->
# A bank for players

*"A bank in Millbrook that keeps gold and things, with 2 % interest a week."* From then on nobody has to carry all they own into a dragon's cave.

<div align="center">
<img src="../../../../docs/images/bank_hall.webp" alt="A wooden hall. An old banker in a dark blue robe stands behind a table between two chests, and a ranger in green, a dwarf and another traveler stand before it" width="80%">
</div>

A bank looks simple: gold in, gold out. What makes it hard are the players. They find each way to get gold from nothing, and then nothing in your world is worth anything any more. So most of the work in this one went into what must *not* happen.

## Say it like this

| You say | What happens |
|---|---|
| "a bank in Millbrook that keeps gold and things" | A banker, with an account for each character |
| "with 2 % interest a week" | Gold that lies there grows |
| "interest on at most 10,000 gold" | The rich don't get richer for nothing |
| "players can borrow up to 1000 gold, and it grows by 5 % a week" | Loans |
| "another banker in the castle" | One more, who knows the same accounts |
| "Mara is the banker" | Somebody of yours does it, and says all they said before |
| "the bank keeps 40 things for each player" | More room |
| "how is the bank?" | The rules as they are now |
| "take the bank away" | It is gone. What players have there comes back with the next bank |

## A visit to the bank

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_bank_tall.svg">
  <img src="../../../../docs/images/flow_bank.svg" alt="A player asks for their account, and leaves gold or things there. It is kept in the database. Weeks later, at any banker, they get it back with interest" width="100%">
</picture>

- **"I want to see my account."** The banker says how much is there, and what it earns.
- **How much?** 100, 1000, 10000, or all of it. For any other sum the player says the number in the chat. Nobody else hears it, and the banker asks once more before it counts.
- **Things:** a click on each one in the bag, and it is kept. Later the banker reads out what magic is in it, before the player takes it back.

An example with 1000 gold at 2 % a week: 1020 after one week, 1040 after two, 1081 after four. A loan of 1000 at 5 % is 1050 after one week and 1102 after two.

## How players would cheat, and why they can't

- **A new character for each loan.** What is owed counts for the player, with all of their characters together. Whoever deletes the one who owes still owes it, and another character can pay.
- **"Give me all" with a debt.** If one takes the whole account out and it is below nothing, a careless script takes the debt away with it. Here one only takes out what is there. To borrow is another question.
- **Gold that comes just before the interest.** Only the least that lay there all week earns something.
- **A crash at the right moment.** The character is saved in the same moment as the account, so the gold is never in both.
- **The same thing twice.** Once a sword was clicked, it can't be left there again before it is gone from the bag.
- **A number with twelve digits.** It isn't one.

## Ideas for your world

- **A bank that can be robbed**, at least in a story: the banker offers a reward for the masks of the thieves.
- **A banker in the thieves' den** who asks nothing. It is the same bank, and that is the joke.
- **No interest at all.** In a world where gold is rare, a safe place is worth enough.
- **Loans as a beginning:** 200 gold for a first sword, and a debt that brings somebody back to town.

## Step by step

1. **Say where it is.** The answer says who the banker is and what the rules are.
2. **Decide on interest and loans.** Without a word about them there are none, and that is the safe way to begin.
3. **Say yes.**
4. **Try it in the game:** leave 100 gold and a thing, leave the game, come back, and take both.

## In the toolset

- **The rules** are variables of the module, from `AU_BANK_INTEREST` to `AU_BANK_THINGS`. 200 is 2 %.
- **What the banker says** is made in the script `au_bank_if`. Each sentence stands there in plain words and can be changed.
- **What players have** lies in the database `au_bank` of the server, in the folder `database`. Copy it with your server vault: one without the other is worth little.

## When it goes wrong

- **"nobody can say a sum of their own":** another script took the place of this one at *OnPlayerChat*. Say any sentence about the bank again.
- **A player has two accounts:** they have two characters. Each has an account of its own, and only debts count together.
- **Nothing is left of an account after a move to another server:** the folder `database` was not copied.
- **Too much gold in the world:** take the interest away with "no interest". What was earned until then stays.

## For agents

- One tool, `make_system`, and guide `bank` with all that can be said. A place is wanted for the first one: "in AREA".
- "A bank with a vault" is only a building. That players leave gold there has to be said.
- A settlement has a storage with a bank of its own, which belongs to the town. If the user has one, ask which they mean.
