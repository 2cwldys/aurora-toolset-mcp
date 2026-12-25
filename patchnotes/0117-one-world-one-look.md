# Update 117: One world, one look

2026-12-25 · follows [update 116](0116-flames-and-mirrors-stay-lit-in-the-preview.md)

## What changed

- **Your world has a palette.** Say once what counts for all of it, such as *"a cold northern kingdom, guards wear black and silver, no elves"*. It is kept for that module.
- **New areas** take their country, size and light from it: a village in a northern kingdom lies in the snow.
- **Furniture, things and people** do as well: dark oak and black iron, guards in the colors of the king, halflings in the villages.
- **Each answer says what was taken from it**, and warns when a wish has something that never belongs there.
- **A new sentence about the same thing takes the place of the old one.** *"Forget the guards"* takes it away.
- **A place can have rules of its own:** *"in the harbor, guards wear blue"*.

## What it does for you

You say it once, not in each sentence. The tenth house still belongs to the first, also next week.

What you say in a wish always counts more: *"a guard in red"* is red.

## Good to know

- It is a text file that you may change by hand: `workspace\worlds\NAME.txt`. It never leaves your computer.
- What is built already stays as it is.
- Names, talk and stories can't be taken from it by a tool. The agent reads the lines and stays with them.
- **For libraries:** `worlds.now(area)` tells what is known, see docs/ENGINE.md.
- **Local agents** have the new tool `world` too, take it out when you speak of your world, and see what is known when a module is opened.

## Commits in it

- The user's world has a palette: what they said about all of it is kept for each module, and what a wish leaves open comes from there
- The tests of the palette are in both lists, and its guide has a page in the wiki
