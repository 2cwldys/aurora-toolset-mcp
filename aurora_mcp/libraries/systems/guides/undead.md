<!-- wiki: 🧛 | Undead that rise again | Zombies, vampires and all the others get up again, until holy power, fire or a stake ends them. Vampires lie in their coffins until then | Undead that do not stay dead -->
# Undead that rise again
**One call:** `make_system` with the user's own words. It works for all undead of the module, also for those that an encounter or an ambush brings:
```
make_system(what="undead rise again after ten seconds, unless holy damage or a stake ends them")
make_system(what="vampires rise again in their coffins after a minute. Only a stake or fire ends them")
```
Then somebody has to sell the stake: `make_shop(area="The Inn", what="the innkeeper also sells wooden stakes")`.

## What can be said
- **What ends them:** "unless holy damage or fire killed them", "only a stake through the heart ends them", "fire ends them, too", "a stake doesn't help". Nothing said: holy damage and a stake.
- **After how long:** "after ten seconds", "they lie there for a minute". Nothing said: six seconds.
- **How often:** "three times at most", "at most once", "again and again". Nothing said: again and again.
- **Who:** "vampires and ghouls rise again", "skeletons stay dead". Nothing said: all undead. The word has to be in the name of the creature or in its subrace. Whoever looks like a vampire is one.
- **In a coffin:** "vampires rise in their coffins". They turn to smoke when they fall, and lie in the nearest coffin of the area until they rise.
- **Where:** "undead rise only in the Old Crypt", "undead rise, but not in the Old Crypt". Nothing said: everywhere.

Each later sentence changes what it names, and the rest stays. "How is it with the undead now?" reads it back. "Undead stay dead again" puts all back as it was.

## How it goes
1. One of them falls. Its body stays there, and after some seconds it gets up with all its hit points and goes for whoever is near.
2. Divine and positive damage count as holy: a cleric's spells, a blessed weapon that deals divine damage, healing cast on them. So does a cleric who turns them to dust. One such wound is enough, at any time in the fight.
3. A stake is used on one that lies there, from close by. It takes a second and a half, so somebody should watch the others meanwhile. It is used up only if it did its work.
4. The first time a player sees one of them rise, a line says what would end it. After that nothing more is said.
5. What a player has called from the grave doesn't rise again. Neither does anybody with the variable `AU_RISE` = -1, and nobody in an area with it.

## Holy spells that go with it
`make_rule` makes them, each with its scroll: "a spell Rebuke the Dead: a wave of holy light around the caster, 1d6 divine damage per level up to 10d6 to the undead, will save or they are turned 1 round per level, cleric 4".

## What it is made of
- `au_rise` at OnHeartbeat and OnActivateItem of the module. While the game runs it hangs itself in front of OnDeath, OnDamaged and OnSpellCastAt of each of the undead near a player. What stood there before runs as well, OnDeath only for the first time: it would count once more for a quest each time.
- The rules are variables of the module that begin with `AU_RISE_`. They are explained at the top of the script.
- The item `au_stake`, and the variable `AU_COFFIN` = 1 on each coffin and sarcophagus.

## When it goes wrong
- **"nothing ends them for good"**: say what does, or the players run in the end.
- **Players let them rise on purpose, for the experience:** say "three times at most".
- **"there is no coffin in any area"**: make one, then say the sentence once more, so that it is marked.
- **One of them stays dead at once:** it was hurt by something holy before, or it fell in the first six seconds after it came.
- **"NOT DONE"** names what was not understood: make that with the other tools.
