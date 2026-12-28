<!-- wiki: 🏘️ | Persistent worlds | Homes for rent, shops of players and chests that keep what is in them, from the ready parts of your own module | The whole module -->
# Persistent worlds
A module for a server often brings along parts that are ready: a door that can be rented, a chest that keeps what is in it, a vein of ore. Each is a blueprint with scripts and with variables that somebody has to set. `use_ready_part` reads from the scripts of the open module what each of them is good for, and sets it up from a sentence. It knows no world by heart: what it says comes from the user's own module. For one that is built with Gigaschatten there is more, see the guide `gigaschatten`. Towns that players run, with votes and taxes: `use_ready_part` makes them, guide `towns`.

**Look first:** `use_ready_part(what="what does this module have?")` lists the parts by what they are good for. `use_ready_part(what="how do I make a home that players can rent?")` tells how one of them works, and each setting with what it is for.

## What can be said
| The user says | What happens |
|---|---|
| the door of the mill becomes a home for rent, 500 gold, 7 days | The door gets the scripts, the lock and a number of its own. Its look, its name and where it leads stay. The sign for the rent is put beside it, with the same number |
| put a shop for players beside the well, 1000 gold, 14 real days | The shop and its sign, both with the next free number |
| put a storage chest beside the innkeeper, for up to 40 things | A chest with a tag of its own, for it keeps its things under that tag |
| an ore vein beside the pond that gives iron ore, 40 % | The part whose name fits best, with the item and the chance. The item is found by its name |
| a passage beside the altar that leads to the well in Millbrook | The way, and a waypoint beside the well where one comes out |
| make the area Old Crypt ready | The scripts that most other areas have at their events |
| look over what is set up | What is wrong, see below |

- **Time** is counted as the scripts of the part count it. Some take real time: then "7 days" are real days, and the answer says so. For all others it is that of the game's calendar. The answer says how long that is for a player: at two minutes for an hour a week is 5.6 hours. "7 real days" is turned into the calendar.
- **A setting by its name:** `Coins = 700` sets the variable that is called so, exactly as the scripts write it.
- **Several:** "three veins of tin". **A name:** `called "Harbor Row"`. **A place:** "beside the well", "at 30, 40", and the area with "in Millbrook".
- **Once more** for the same door changes what is said and keeps its number, its sign and all else.

## Tell the user
- Each line that begins with "STILL OPEN" or "NOT SET", and each with "As its blueprint has it": that value was chosen by nobody.
- That nobody has tried it in the game yet. Rent the home once as a player before others do.

## What goes wrong
`use_ready_part(what="look over what is set up")` finds it, and so does `review_area` for one area:
- a way that leads to a tag that nothing has, or that several things have
- a part that gives an item that doesn't exist
- a home without its sign, or a sign without its home: nobody can rent it
- two homes with the same number, or two chests with the same tag: they have the same things in them
- an area without the scripts that the others have

## When it can't be done
- **"No ready part":** the module has none for this. Our own tools make much of it: `make_system` for what happens after death, `make_writs` for jobs, `make_shop` for shops of the game, `make_door` for doors, `make_encounter` for enemies that come again.
- **"Already runs the script":** a part needs an event where another script stands. Ask the user which of them shall run.
- **"Nothing in its scripts says what for":** the variable is asked for nowhere, or only by a script without its source.
- Triggers are put around something with `place`, and people are put down with `place` as well. The answer says how.
