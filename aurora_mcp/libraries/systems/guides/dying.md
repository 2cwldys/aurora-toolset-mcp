<!-- wiki: 🕯️ | When a player dies | Where they wake up, what it costs, and a body that friends carry to a priest | The whole module -->
# When a player dies
**One call:** `make_system` with the user's own words. It counts in the whole module, for each player, until it is taken off:
```
make_system(what="when players die, they wake up in the temple, for 10 % of their gold")
make_system(what="players who die leave a body that others can carry to the priest, who raises them for 200 gold")
```
Without it the game's own scripts do what they always do. `make_system(what="how is it when a player dies?")` says how it is now, and changes nothing. What is new is shown first, as with all else.
Areas and people first: the temple, the priest or the altar have to be there. In a wish for a whole new place it may stand in the same sentence.

## What can be said
- **Where they wake up:** "in the temple", "at the altar in the chapel", "beside Brother Anselm", "in Millbrook". A free spot is chosen there, and the waypoint `AU_WAKE` stands on it: move it in the toolset if another one is better. Nothing said: at the waypoint `NW_DEATH_TEMPLE` if the module has one, else where players begin.
- **How long they wait:** "after 30 seconds", "after two minutes", "at once". Until then the window after death has no button for it.
- **What it costs them:** "10 % of their gold", "half of their gold", "100 gold", "50 xp per level", "5 % of their xp". Nobody loses a level by it, unless "they can lose a level". Nothing said: nothing.
- **A body:** "they leave a body". It lies where they died. Whoever uses it carries it, 50 pounds. Whoever drops it, or leaves the game with it, leaves it there.
- **Who raises them:** "the priest", "Brother Anselm", "any priest", "the altar in the crypt", "for 200 gold". With the body in the bag one talks to them, or uses the altar. That costs the dead nothing.
- **Only with help:** "nobody can respawn by themselves", "permadeath". Then only a priest, an altar or a spell brings them back. Tell the user what that means for somebody who plays alone: they are dead for good.

## Change it
Each sentence changes what it names, and the rest stays: "and it costs 50 xp for each level", "raising costs 500 gold", "they wake up at the inn", "they respawn at once", "no body any more", "it costs nothing".
"Take the death system off" puts back what stood at the events of the module before.

## What it is made of
- One script, `au_death`, at OnPlayerDeath, OnPlayerRespawn and OnClientEnter, with bodies also at OnClientLeave, OnUnAcquireItem and OnActivateItem, at OnUsed of an altar and at OnConversation of a priest. What stood there before runs first. Only the script for Respawn doesn't: it would take a price of its own. It is kept, and comes back.
- The rules are variables of the module, `AU_DEATH_GOLD`, `AU_DEATH_WAIT` and so on. The top of the script names all of them. Whoever changes one in the toolset has changed the rule.
- Who raises the dead has the variable `AU_RAISES` 1: `set_properties` can give it to somebody more, together with the script.
- `au_body` is the body, once as a placeable and once as an item. Another look: `edit_blueprint`.

## When it goes wrong
- **"Nobody and nothing is called ..."**: make the priest or the altar first, then say it again.
- **"NOT DONE"** names the part of the sentence that was not understood. A rule for one area alone, or a ghost that walks, is not among what can be said: that is a script of its own, guide `scripts`.
- **A server that starts again** has forgotten who was dead, and no body lies there any more.
- **A script of the module's own** does something at death, too: it still runs, before this one. If both take gold, take that part out of it.
