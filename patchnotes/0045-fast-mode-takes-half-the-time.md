# Update 45: Fast mode takes half the time

2026-12-24 · follows [update 44](0044-ready-for-others-and-changes-in-the-running-game.md)

## What changed

- **Fast mode needs half the time or less.** The run in the README, eight jobs from an empty area to people on the road, took 90 seconds. Now it takes 43.

  | In fast mode, in seconds | Before | Now |
  |---|---|---|
  | A hill, a pond, woods and a road up the hill | 10 | 3 |
  | Two cave rooms and a corridor between them | 13 | 3 |
  | A sword with a name, a description and three effects | 8 | 4 |
  | A conversation with a condition and an action | 9 | 4 |

- **How:** the toolset waited for the screen after every single thing it did. In fast mode it does so only now and then. And nothing waits for a fixed time any more: each step goes on as soon as the
  window, the row or the brush is really there.
- **Each script has a tab of its own.** One that didn't compile stays open beside the next one. Before, the next script was written over it. `change_script` now opens the script by itself.
- **Names that begin alike stay apart.** The toolset completes a name from earlier ones: after a script `goblin_death2`, a new one called `goblin_death` was saved as `goblin_death2`. Not any more.
- **The compiler's answer comes at once,** also when many areas are open.
- **Several of the same thing in one go:** with a brush that stays active, all of them are placed now, and not only the first.
- **It knows the names you use:** "Name" and "Description" work for items, too, and an object is found again when the toolset has shortened its tag ("Chest - 1" becomes "Chest1").

## What it does for you

You ask, look away for a moment, and it stands there: a small village with its people in under twenty seconds, a weapon or a talk in four.

## Good to know

- Saving, checks and questions before something is overwritten are the same as before.
- The normal pace is unchanged, so you can still watch and speak up.
- The faster pace ends by itself three seconds after the last step. If your PC doesn't allow it, fast mode works as it did before.
- Close the toolset and start a new Claude session to get it.
