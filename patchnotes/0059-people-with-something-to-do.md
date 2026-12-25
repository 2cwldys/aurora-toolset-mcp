# Update 59: People with something to do

2026-12-25 · follows [update 58](0058-mobile-mode.md)

## What changed

- **People get the place that belongs to them.** The king sits on the throne, guests on their chairs, guards stand on both sides of the door, the innkeeper behind the bar. Nobody stands in a doorway or in a table.
- **And they do something there.** "A jester who dances", "a maid who sweeps the hall", "a servant who patrols the hall", "guests who talk with each other". They speak in turn, with lines that fit their trade.
- **Day and night.** "Stands at the forge by day, at night sleeps in the inn." The inn can be another area.
- **Who is there already can be told, too:** "the king sits on the throne". It moves nobody else and makes no second king.
- **Doors that lead nowhere are locked** in new areas and say "Barred from the other side." As soon as something is built behind them or they are linked, they open.
- **The preview shows it:** who sits is seen sitting on the chair, who sleeps lies down.

## What it does for you

One call fills a hall: one line for each person, with looks, words and what they do. You no longer drag people onto chairs or write scripts for them.

## Good to know

- What they can do: sit, stand guard, patrol, dance, talk, drink, work, sweep, pray, worship, read, play music, beg, cheer, laugh, rest on the floor, sleep, stand.
- Everything is in the variables of the creature, under Advanced: AU_DO is what it does. Change the word, and it does something else.
- Who sits stays seated when you speak to them.
- Add the line "players can sit on the chairs", and they can.
- Guards and patrols walk by the game's own waypoints, WP_TAG_01 and so on, which you can move in the toolset.
- The toolset moves nobody. How well somebody sits or dances is only seen in the game: please look there.
- **Local agents** have all of it, too: it is in `make_person`, with a guide called `life`.
