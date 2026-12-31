<!-- study: feature | 🧛 | Undead that rise again | Zombies and vampires get up again, until holy power, fire or a stake ends them. With a spell that turns only undead, and a shield of ice that wears out | undead, make_system, make_rule | undead_crypt.webp -->
# Undead that rise again

*"The undead rise again after ten seconds, unless holy damage or a stake ends them. Vampires rise in their coffins."* A zombie that was cut down gets up behind the party. From then on a cleric is worth more than another sword, and somebody has to go back to the inn for stakes.

<div align="center">
<img src="../../../../docs/images/undead_crypt.webp" alt="A crypt with old arches and torches. A pale vampire stands before her great dark tomb, and a ranger with a sword waits beside two stone coffins" width="80%">
</div>

Any monster can have more hit points. This one asks the players to do something else: to think of what ends it, and to do it in time.

## Say it like this

| You say | What happens |
|---|---|
| "undead rise again after ten seconds, unless holy damage or a stake ends them" | All undead of the module, also those that an ambush brings |
| "vampires rise in their coffins" | They turn to smoke, and lie in the nearest coffin until they rise |
| "skeletons stay dead" | Only this changes |
| "undead rise only in the Old Crypt" | Everywhere else they stay down |
| "three times at most" | After the third time it is over, whatever killed them |
| "how is it with the undead now?" | The rules as they are |
| "the innkeeper also sells wooden stakes" | Where players buy them |
| "undead stay dead again" | All is as it was before |

A whole evening fits into one wish: *"A dark crypt called the Silent Vault with two sarcophagi, a vampire named Mirela and two zombies. The undead rise again after ten seconds unless holy damage or a stake ends them, and vampires rise in their coffins. At the door stands an innkeeper named Tom who sells wooden stakes."*

## A fight with one of them

1. **It falls.** The body stays where it is.
2. **There are some seconds.** Somebody kneels down with a stake, and it takes a second and a half. The others keep the rest away.
3. **Or it gets up,** with all its hit points, and goes for whoever is nearest. The first time a player sees it they read what would have ended it: "Zombie rises again! Only holy power or a stake will end it."
4. **Holy power needs no stake.** One wound of divine or positive damage is enough, at any time in the fight. A cleric who turns it to dust has ended it, too.
5. **A vampire is not there any more.** It lies in its coffin. Who knows where that stands can wait beside it.

<div align="center">
<img src="../../../../docs/images/undead_zombies.webp" alt="Two zombies with bloody chests stand on the worn stone floor of the crypt. Behind them are an arch, torches and graves in the walls" width="80%">
</div>

## Two spells that go with it

Each comes with its scroll, so a fighter can carry one as well.

- **A rebuke** that only the undead feel: *"a spell Rebuke the Dead: a wave of holy light around the caster, 1d6 divine damage per level up to 10d6 to the undead, will save or they are turned 1 round per level, cleric 4"*. The living in the wave feel nothing.
- **A shield of ice** that wears out: *"a spell Ice Shield: icy skin, damage reduction 25/+5 that absorbs 10 damage per level up to 150, hurts attackers for 1d6 cold damage, 1 turn per level, wizard 4"*. When it has taken that much, it breaks.

## What has been thought of

- **Quests count each of them once.** Whatever hangs at the death of a monster runs the first time only.
- **What a player has called from the grave** stays down when it falls. A necromancer doesn't get a helper who never dies.
- **Own scripts go on.** What stood at the events before runs as well, and comes back alone when you take the undead rule away.
- **A stake is used up only when it did its work.** Whoever tries it on one that still stands reads that it has to lie still.
- **An empty server does nothing.** Only undead near a player are looked at.

## Ideas for your world

- **One coffin too many.** Three stand in the crypt, and only one of them is hers.
- **A village without a cleric,** and a peddler who sells three stakes and no more.
- **A holy place in the middle:** "undead rise, but not in the Chapel". The party can draw them there.
- **One that never stays down,** and a story that explains why.

## Step by step

1. **Say the rule.** The answer reads it back, and names what was not understood.
2. **Give players a way to end them:** somebody who sells stakes, a scroll in a chest, a cleric in the village.
3. **For vampires, put a coffin near them.** After a new one say the sentence about the coffins once more.
4. **Try it in Play:** strike one down, use the stake on it, then do the same without one and wait.
5. **Say yes.**

## In the toolset

- **The rules** are variables of the module that begin with `AU_RISE_`.
- **The stake** is `au_stake` in the palette, under Miscellaneous.
- **A coffin** is any thing with the variable `AU_COFFIN` = 1.
- **One that stays dead** has the variable `AU_RISE` = -1. An area can have it, too.

## When it goes wrong

- **It runs away with your players' time:** a crypt with twenty that rise again and again is no fun. Say "at most once" for the small ones.
- **"nothing ends them for good":** your sentence took both ways away. Name one.
- **"there is no coffin in any area":** the vampires rise where they fell. Make one near them.
- **One of them stays dead at once:** something holy had hurt it before, or it fell in the first six seconds after it came.
- **Players do it for the experience:** "three times at most".

## For agents

- One tool, `make_system`, and guide `undead` with all that can be said. It needs no area.
- Afterwards see whether anybody sells a stake: the answer says so if nobody does. Then `make_shop`.
- The spells are `make_rule`. "To the undead" makes them pass the living by.
- "A crypt full of undead" is no rule. Only words about undead that rise, or stay dead, make one.
- Play it before you say that it is done: "play: attack zombie; use Wooden Stake on zombie; wait 15 seconds".
