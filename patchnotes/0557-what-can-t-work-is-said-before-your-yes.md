# Update 557: What can't work is said before your yes

2026-12-28 · follows [update 556](0556-a-sentence-is-taken-as-you-mean-it.md)

## What changed

- **A misspelled setting is refused at once,** with the names that there are: "Strenght" for somebody who is only shown so far. Before, the work stopped after your yes, with all that was to come behind it.
- **A quest that gets another tag** takes the lines of its conversations along. The journal stayed empty before.
- **An area whose tileset is missing** can still be changed: things are moved, copied and get variables, and the answer says that nobody knows how high the ground is.
- **An encounter names each of its creatures.** Of several with the same name, all but the first stood there with the name of their file.

## What it does for you

After your yes the work goes through. What couldn't have worked is told while nothing has been touched yet.

## Good to know

- Scripts that say the old tag of a quest are named, and not changed.
- New things still need the tileset, for they need a spot on the floor.
- **Local agents** `set_properties` and `edit_blueprint` name the settings that there are, also for what is only shown.
- **Pitfalls** four new ones, one for each.
- **Wiki** none: mended faults, and nothing is used in another way

## Commits in it

- A wrong name of a setting is refused before the yes
- A wrong setting of a door's blueprint is refused before the yes, too
- The lines of a quest go along when it gets another tag
- An area without its tileset can still be changed
- The list of an encounter calls its creatures by name
