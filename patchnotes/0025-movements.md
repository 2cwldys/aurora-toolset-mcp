# Update 25: Movements, understood and made

2026-12-24 · follows [update 24](0024-armor-piece-by-piece.md)

## What changed

- **Placeables that move:** a chest that opens, a mill that never stops, an altar that is switched on. Parts turn, slide, glow or fade.
- **Monsters with movements of their own:** an idle, a walk, an attack. Described in numbers, or keyframed in Blender on the creature's bones.
- **A creature of the game in new colors** or with other pictures, without modeling anything.
- **Sounds of their own** for monsters and placeables: from your files, from other creatures, or voices the agent makes itself.
- The agent studies any movement of the game before it makes a new one: length, the moment of the blow, what turns how far and in which order.

## What it does for you

Say: *Make a frost troll that looks around while it waits, and a chest that creaks when it opens.*

## Good to know

- Everything is checked before it is written: the same bones, the moment of the blow and the steps stay, loops close, nothing jerks.
- A new walk also gets the right speed over the ground, so that the feet don't slide.
- The game times walking, blows and falls itself. Only idle, taunt and spasm can have another length.
- New kinds of flames, smoke and lights on models are not possible yet.
