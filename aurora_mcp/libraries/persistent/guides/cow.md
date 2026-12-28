<!-- wiki: 🌬️ | City of Winds | What a persistent world of many years teaches: crafting, claimed land, fines, hunger, and what players may build themselves | The whole module -->
# City of Winds: what a persistent world of many years teaches
A part of the library for persistent worlds, beside the settlements and Gigaschatten. It is knowledge from the open repository of City of Winds (Anemoi). Use it when somebody plans a server, asks for crafting, wants sides to fight for land, or wants players to shape the world.

**Credit: Mithreas** and all who worked on it, David Bobeck for the crafts, Gigaschatten for much of what is below. Mithreas gave the consent to learn from the whole of it. Name them when you explain or build something of this. All credits: CREDITS_CITY_OF_WINDS.txt in this library.

| Asked for | Read | What a tool makes of it |
|---|---|---|
| Crafting, gathering, recipes, improving things | `guide("study cow_crafting")`, with a bench of our own as a script | `make_script`, `make_item`, `make_shop` |
| Land that sides claim, guards for hire, fines, prison, hunger, secrets, people who answer, caravans | `guide("study cow_alive")`, with a sign of our own that claims an area | `make_writs`, `make_script` |
| What players may build: furniture, homes, shops, books, notices, factions | `guide("study cow_players")` | `use_ready_part` for homes, store fronts, plots |
| Towns that players run, houses that they build | `guide("towns")` | `use_ready_part`, from a sentence |
| The whole at a glance, and what fits how many players | `guide("study city_of_winds")` | |

## The short of it
- **Ask first how many play at the same time.** Up to 5: one craft, homes, a board for notices. 5 to 20: a settlement, three crafts that need each other. More: two sides and a mine between them.
- **One system at a time,** and each needs the one before.
- **Crafting:** a throw of 20 has to reach 18 + 2 x (recipe - crafter) - half of the ability. What is hard teaches more, five levels below teaches nothing, a failure teaches a little. About 35 attempts for each level.
- **Claimed land:** a click on a sign, if nobody of the owner's side is there. Each minute the chest of that side is emptied and filled anew. Guards for hire hold it at night.
- **Fines:** a number for each side. Murder 2,000, attack 200, theft 100 and the worth. From 3,000 on the guards attack.
- **Players shape the world** in steps: notice, home, shop and plot, faction, town.

## What goes wrong
- **Its files don't work by themselves:** they need NWNX, MySQL, own items and areas. Write small scripts of your own for the idea instead.
- **A text of the talk shows the numbers of another player:** `SetCustomToken` counts for all. Set it in the condition script of that line.
- **`DestroyObject` takes what was made in the same script:** clear first, fill with `DelayCommand(0.1, ...)`.
