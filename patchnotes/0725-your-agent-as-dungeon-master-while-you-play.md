# Update 725: Your agent as Dungeon Master, while you play

2026-12-31 · follows [update 724](0724-a-cease-fire-and-war-chests-for-a-war-over-territo.md)

## What changed

- **Your agent can lead your module while you and your friends play it.** It hears what you say, answers in the voice of anybody who stands there, and decides what happens next.
- **It can do what a Dungeon Master does:** bring in creatures and take them away, let somebody go, follow or attack, stop a fight, give and take things and gold, heal, freeze, open and lock doors, and let it rain.
- **No login, no password, nothing to install besides.** The module writes down what happens in a file on your computer, and your agent writes its orders there.
- **Your friends know it.** Whoever comes in reads that a computer program leads the game and reads what they say, except private tells. No more than 500 things are kept, none longer than a day, and "take the Dungeon Master away" deletes them.
- **It was tried on a real server of the game:** an innkeeper spoke, and others heard her. A goblin appeared and fought, somebody was healed in the middle of the fight, doors and chests were locked, and it rained on one road only.
- **Your stop key ends it,** and orders that nobody has begun are taken back.

## What it does for you

Say *"An agent can be the Dungeon Master of this module"*, save, and start the module in the game or as a server on the same computer. Then say *"Lead the game for us tonight"*.

## Good to know

- The agent needs a few seconds for an answer, as a person does who types.
- What players say goes to the model that your agent runs on. With a model on your own computer it stays there.
- A hidden server of the game still tells the game's master server that it is there, and asks not to be listed.
- **Local agents** `make_system("an agent can be the Dungeon Master of this module")` once, then `lead_server("listen")` again and again, and guide('nwnx')
- **Pitfalls** [Letters beyond ASCII that came out wrong, and an order of yesterday that is carried out today](../docs/PITFALLS.md)
- **Wiki** feature: [Your agent as Dungeon Master](../aurora_mcp/libraries/nwnx/study/dungeon_master.md)

## Commits in it

- An agent can lead a module as Dungeon Master while it runs, without a login
- An agent as Dungeon Master: the guide, the page of the wiki and a kept result
- The page about the Dungeon Master has its place, and its kept result its row
- A question about a server opens no tools for rules of the module
- The Dungeon Master knows the weather, ends a fight and speaks in the letters of the game
- "Let three goblins attack her" takes those who stand there already
- A stopped fight stays stopped, and the Dungeon Master hears who of the module dies
