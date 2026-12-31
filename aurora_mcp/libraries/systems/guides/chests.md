<!-- wiki: 🧰 | A chest where players find their own things | What a player puts in is there again, also after a restart. Nobody else sees it, or everybody shares it | Chests that keep what players put in -->
# A chest where players find their own things
**One call:** `make_system` with the user's own words. It puts the chest down, too:
```
make_system(what="a chest in the Red Boar, beside the innkeeper, in which each player finds their own things again")
```
A chest that stands there already: `make_system(what="the chest in the Red Boar becomes a personal chest")`.

## What can be said
- **Whose things:** "each player finds their own things" (each character for themselves), "all characters of a player share it", "everybody shares it".
- **How many:** "it holds 60 things". Nothing said: 30. At most 100.
- **Where:** an area by its name, and a spot: "beside the innkeeper", "in the corner", "in the cellar".
- **More than one:** "another personal chest in Millbrook". Personal chests all show the same things, so players find theirs in each inn. "Each chest keeps its own things" changes that. What everybody shares lies in one chest only, unless "all chests show the same things".

Each later sentence changes what it names, and the rest stays. "How is it with the chests?" reads all of them back. "Take the personal chest away" makes a plain chest of it again. What lay in it stays in the database.

## How it goes
1. A player opens it, and their things are there. A line says that only they see them, and how many places are taken.
2. While one looks into it, it is locked for others. Whoever closes it, walks six meters away, dies or leaves the game sets it free.
3. All is written down at once, with each thing that comes or goes, and the character is saved with it. A server that falls loses nothing.
4. Bags, cursed things and those of the plot go back into the player's hands, and a line says why. So does one too many.
5. A thing that the database can't bring any more, for its hak is gone, stays in it. The player reads that something is missing, and it is tried again each time the chest opens.

## What it is made of
- `au_chest` at OnOpen, OnClosed and OnInvDisturbed of the chest. What stood there before, such as a treasure that comes anew each time, waits until it is a plain chest again.
- The variables `AU_CHEST`, `AU_CHEST_FOR`, `AU_CHEST_MOST` and `AU_CHEST_NAME` of the chest. They are explained at the top of the script.
- The campaign database `au_chest`. Whoever moves the server to another computer takes it along.

## Which one is right
- **This chest** needs nobody who stands beside it, and players see their things as they are used to.
- **A bank** (guide `bank`) also keeps gold, pays interest and lends.
- **A settlement** (guide `towns`) has a storage of its own.
- **A module with storage chests of its own:** `use_ready_part` puts down one of those.
- **A chest with a treasure in it** is `grade`, and one as furniture is `furnish`.

## When it goes wrong
- **"In which area shall it stand?"**: name one of those that the answer lists.
- **"STILL OPEN: 3 things lie in it from before"**: whoever opens it first gets them. Take them out if they are not meant for that.
- **"NOTE for a server that runs already"**: another way of sharing looks at another place in the database. The old things are there again when the sentence is taken back.
- **"NOT DONE"** names what was not understood: make that with the other tools.
