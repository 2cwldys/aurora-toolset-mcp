# Status

Last updated 2026-12-22. "Proven" means done on the real toolset and then confirmed in the saved module file.
**Nothing has been played in the game yet.** The checks show that the data is right, not how it plays.

## Proven
| Area | What was done |
|---|---|
| Running beside the user | Own cursor, menus at that cursor, no focus taken, also with the game open (slower) |
| Areas | New interior through the wizard; terrain painted; house and home interior placed on the intended tiles |
| Views | `fit_view` outdoors and indoors, camera moves |
| Doors | One in a house and one in its interior, both in the computed slots, linked both ways |
| Transitions | Trigger to trigger both ways, with arrival waypoints |
| Creatures | Stats, tag, equipment, backpack, conversation |
| Encounters | Drawn, with a spawn point |
| Loot | Locked chest with items and random treasure |
| Items | Custom weapon with an extra property |
| Merchants | Store placed, tag and prices changed |
| Conversations | Lines, replies, condition ("Text Appears When"), action ("Actions Taken"), order |
| Journal, factions | One category with an entry; one faction |
| Scripts | Written, compiled, errors explained; attached to a module, area and placeable event and to dialogue |
| Closing | With unsaved changes, both keeping and dropping them |
| Previews | Pictures and videos, and their cleanup |

## Built, not tried on the real toolset
- Pressing Ctrl+Alt+End for real. The code behind it is tested with a simulated press.
- Real-mouse mode.
- Haks and the CEP.

## Not done yet
- Choosing monsters by level for a party, start to finish.
- Sounds, traps, patrol waypoints, item and store wizards.
- Starting the game to preview a module.
- A small local model with a terminal prompt (second stage).
