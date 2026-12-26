# Update 320: A sword that you see first keeps its name, its price and its magic

2026-12-26 · follows [update 319](0319-armor-and-clothes-are-one-library-and-one-table-kn.md)

## What changed

- **What was shown is what you get, all of it.** *"A longsword called Frostbite, with 1d6 cold damage and a blue glow"*: you saw it, said yes, and got a sword with the glow, but with its old name, its old price and no magic. The answer called it *Made as shown*. Now everything comes in that you asked for.
- **You are told what no picture can show.** A price, a bonus or a number of charges has no look. The answer names them before your yes: *No picture shows this, it is set after the yes: Damage Bonus > Cold*.
- **It stays one item.** Another color before your yes made a second sword beside the first. Now the same one changes, as often as you like and whatever it is called: the *frost* in *King's Frost* is a name, and no wish for ice.
- **A name with a space or an apostrophe works.** *King's Blade* was written as a file with that very name, which the toolset can't open. The file is called `kings_blade` now, and people see *King's Blade*.
- **A new monster in fast mode without an open module** ended with an error after it had been written. It ends with its answer now.

## What it does for you

You can order gear by one sentence, look at it, change your mind twice and say yes once. It is all there.

## Good to know

- Did you make an item with magic of its own before this update, and say yes to a preview of it? Look at it once in the toolset: its name, price or magic may be missing.
- What no picture shows is set in the item's own window of the toolset after your yes. That takes a few seconds more.
- **Local agents** need nothing new for it.
- **Pitfalls** three new entries in [the list](../docs/PITFALLS.md), with their tests.
- **Wiki** feature: [Gear with a name and magic](../aurora_mcp/study/items.md)

## Commits in it

- An item that is shown first keeps its name, its price and its magic, and there is only one of it
- The wiki says what of an item is shown before the yes, and what is set after it
- A sword that is only shown so far gets another glow, whatever it is called
