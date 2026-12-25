# Update 85: Whatever is worn can be dyed

2026-12-25 · follows [update 84](0084-tilesets-are-a-library.md)

## What changed

- **New things to wear follow the toolset's color menu.** Metal 1 and 2, cloth 1 and 2, leather 1 and 2: each part of a new model belongs to one of the six, by the name of its material or by its look.
- Whoever opens the item in the toolset later turns a color, and only that part changes. No new files are needed.
- Parts that are clear, such as glass, stay clear.
- Armor may also come as ready pieces: a helmet, a left shoulder, a belt.

## What it does for you

One model serves for every color. A black knight becomes a golden one with a number in the toolset.

## Good to know

- In Blender, call a material "metal 2" or "leather 1" and it is that layer. Without such a name the look decides.
- **Local agents** use it through the same tools for armor and weapons.

## Commits in it

- Engine: whatever is worn can be dyed in the toolset, by the name or the look of its materials, clear parts stay clear, and armor may come as ready pieces
