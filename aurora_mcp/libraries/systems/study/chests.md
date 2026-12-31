<!-- study: feature | 🧰 | A chest where players find their own things | What a player puts in waits there, also after the server was started anew. Each finds only their own things, or everybody shares it | chests, make_system | chest_personal.webp -->
# A chest where players find their own things

*"A chest in which each player finds their own things again. It holds 50 things."* Anna puts her second sword in and logs off. Bert opens the same chest and finds his own rope, and nothing of hers. Next week, after three starts of the server, Anna's sword is still there.

<div align="center">
<img src="../../../../docs/images/chest_personal.webp" alt="The wall of a tavern with two red doors and lanterns. Between them stands an old wooden chest with green iron bands, and a guest sits at a round table before it" width="80%">
</div>

Players of a world that goes on for months collect things. Without a place for them they carry all of it around, or lay it on the floor, where it is gone after the next start.

## Say it like this

| You say | What happens |
|---|---|
| "a chest in which each player finds their own things again" | Each character has their own things in it |
| "all characters of a player share it" | A wizard can leave a sword for the fighter of the same player |
| "a chest that everybody shares" | For a guild or a village: who puts something in gives it to all |
| "it holds 50 things" | 30 if you say nothing, 100 at most |
| "another personal chest in Millbrook" | Players find the same things in both |
| "each chest keeps its own things" | What lies in Millbrook is only in Millbrook |
| "the chest in the Red Boar becomes a personal chest" | One that stands there already |
| "how is it with the chests?" | Where they stand, and their rules |
| "take the personal chest away" | It is a plain chest again |

It also fits into a whole wish: *"A tavern called the Red Boar with an innkeeper named Tom and four guests who drink. Beside Tom stands a chest in which each player finds their own things again. It holds 50 things."* And a guild gets its own: *"A guild hall with a long table, banners and four guards. In the hall stands a chest that everybody shares. It holds 80 things."*

<div align="center">
<img src="../../../../docs/images/chest_shared.webp" alt="A stone hall with banners that show a dragon and a tower. Under a torch, between two statues, stands a big red chest with a lock" width="80%">
</div>

## An evening with it

1. **Anna opens the chest.** Her things are there, and she reads: "Only you see what lies here. 2 of 50 places are taken."
2. **Bert comes too early.** While Anna looks into it, it is locked for him.
3. **Anna walks away** and forgets to close it. After six meters it closes by itself, and Bert can open it.
4. **She puts in a bag full of potions.** The bag comes back to her hands, and a line says why: things in bags can't be kept, but each potion alone can.
5. **The power goes out.** All that she put in was written down at once, and her character was saved with it.

## What has been thought of

- **Chest and character belong together.** Half a second after a thing went in, the character is saved, too. So a server that falls doesn't leave it in both.
- **Nothing falls under the table.** One thing too many goes back into the player's hands, and so do cursed things and those of the plot.
- **A hak that is gone** makes some things impossible to bring. They stay written down, the player reads that something is missing, and each time the chest opens it tries again.
- **The same things in two open chests** can't be. Where everybody shares, only one of them opens at a time.
- **A chest that had a treasure** keeps its script. It waits, and comes back when you take the rule away.

## Ideas for your world

- **One in each inn,** and all show the same: travelers find their things wherever they sleep.
- **"Each chest keeps its own things",** and a player has to remember in which town the good shield lies.
- **A shared chest in a village** where new players find what older ones no longer need.
- **A chest of the thieves' guild** behind a door that opens only for members.

## Step by step

1. **Say it, with the area.** If the innkeeper stands behind a bar, the chest is put at a wall of the room, so that players reach it.
2. **Read the answer:** whose things it keeps, how many, and what was not understood.
3. **Try it in Play:** put something in, close it, walk around, and open it once more.
4. **Say yes.**

## In the toolset

- **The rules** are variables of the chest: `AU_CHEST`, `AU_CHEST_FOR`, `AU_CHEST_MOST` and `AU_CHEST_NAME`.
- **The script** `au_chest` stands at OnOpen, OnClosed and OnInvDisturbed.
- **Its name and its look** are yours to change. Leave "Has inventory" on.
- **The things** lie in the campaign database `au_chest`, in the folder `database` of the game or the server.

## When it goes wrong

- **"In which area shall it stand?":** say "a personal chest in the Red Boar".
- **"things lie in it from before":** whoever opens it first gets them. Take them out in the toolset.
- **Players don't see their old things:** you changed who shares it, and that is another place in the database. Said the other way round once more, they are there again.
- **Everything is gone after a move to another computer:** the file `au_chest` in the folder `database` stayed behind.
- **Gold doesn't go in:** for gold there is the [bank](../../systems/study/bank.md).

## For agents

- One tool, `make_system`, and guide `chests` with all that can be said.
- "A chest with 50 gold" or "a chest for the bandits" is none of these. That is `furnish` and `grade`.
- If a bank or a settlement fits better, say so: a bank keeps gold and lends it, a settlement has a storage for all who live there.
- Play it before you say that it is done: "play: put Torch into Personal Chest; close Personal Chest; wait 5 seconds; open Personal Chest".
