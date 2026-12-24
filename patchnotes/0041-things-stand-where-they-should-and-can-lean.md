# Update 41: Things stand where they should, and can lean

2026-12-24 · follows [update 40](0040-fewer-tokens.md)

## What changed

- **Things can lean and lie.** "A toppled statue", "two barrels on their side", "turn the chair over". They lie on the ground, not halfway in it. Leaning things work with `place` and
  with "Tilt" in `set_properties`. "Upright again" works, too.
- **Everything stands on its spot.** A click in the toolset can be off by up to half a meter in a large area. The agent now reads where the thing really stands and sets it right.
- **Nothing hangs in a tree.** Where leaves are in front of the spot, the toolset puts a thing onto them. It now comes down to the ground.
- **Height follows the real ground**, also on a bridge, a ramp or a doorstep. Something that is moved over a hill keeps its height above the ground.
- **Two things at the same spot** are no longer mixed up when one of them is changed.
- **Zero counts.** The toolset ignores "0.00" in some boxes without a word. The agent notices, and writes it so that it is taken.
- **Weapons in other metals** get the nearest color for each part, and keep their shape.

## What it does for you

Tables with candles on them, camps with toppled crates and crooked gravestones look as you described them, without setting things right by hand.

## Good to know

- The game can't tilt or enlarge scenery that is set to static. The agent turns that off for the thing you want to lean, and says so.
- Leaning was tried with barrels, chairs, tables, pillars and statues, not yet with people and doors.
