# Encounters and balance

**Quickest:** `make_encounter` with the user's own words, "four goblins ambush the party at the bridge": it finds the spot, who comes, from where, and how hard it is, also waves, nests and "only at night" (guide `ambushes`).

**One of the palette:** `place("Old Road", [{"kind": "encounter", "what": "Goblins", "corners": [[20, 10], [30, 10], [30, 16], [20, 16]], "spawns": [[40, 30], [12, 32]]}])`. Or `size` around x and y.
Without spawns they appear in the middle of it. Later: `set_properties("Old Road > E_GOBLINS", {"Spawns": "40, 30; 12, 32"})`, `{"Corners": "20, 10; 30, 10; 30, 16"}`, `{"Creatures": "Goblin, Goblin"}`.

## Make one by hand
Choose an encounter in the palette (or Wizards > Encounter Wizard), then `click_world` with mode "meters" and outline=true. Draw it across the
path, so players are inside it before they see the spawn points. The first corner is the object's location.
Then right-click > Add Spawn Point and click walkable ground; repeat. Spawn points show only while the encounter is selected.
- The spawn point farthest from the triggering creature is used. Put them out of sight.
- Without any, or with them off walkable ground, creatures appear out of view, often right behind the player.

## Properties (saved in `"Encounter List"` in the .git, blueprint .ute)
| Tab | Setting | GFF |
|---|---|---|
| Basic | Name, Tag, Category | LocalizedName, Tag |
| Basic | Difficulty: Very Easy, Easy, Normal, Hard, Impossible | DifficultyIndex 0-4 |
| Basic | Maximum / Minimum Creatures (1-8) | MaxCreatures / RecCreatures |
| Basic | Spawn Option: Single Shot or Continuous | SpawnOption 1 / 0 |
| Creature List | move creatures from the Standard/Custom palettes; "Unique" per entry | CreatureList[ResRef, CR, Appearance, SingleSpawn] |
| Events | OnEnter, OnExit, OnHeartbeat, OnUserDefined, OnExhausted | OnEntered, OnExit, ... |
| Advanced | Faction | Faction |
| Advanced | Active | Active |
| Advanced | Player Triggered Only | PlayerOnly |
| Advanced | Encounter Resets (respawns), Reset Time (seconds), Number of times to respawn, Infinite | Reset, ResetTime, Respawns (-1 = infinite) |
| Advanced | Variables | VarTable |
Also saved: Geometry (X, Y, Z relative to the encounter), SpawnPointList (X, Y, Z, Orientation).
- It fires when a creature HOSTILE to the encounter's faction enters. Keep Faction = Hostile so players trigger it.
  Spawned creatures use their own blueprint faction.
- Respawn needs Continuous spawn option in the dialog (nwn.wiki); base-game files also have single-shot ones that reset. Verify.
- Set the respawn time to 300 s or more on a server (unconfirmed advice); the default 60 is relentless.
- The list stores a copy of each creature's CR: after editing a blueprint, remove it from the list and add it again, or run
  Build Module, then check CR in the saved file.
- Each blueprint can be listed once.

## How creatures are chosen
The game estimates the party's level (party members, henchmen, summons), adds the difficulty value and picks from the list by CR.
Difficulty values (encdifficulty.2da): Very Easy 0, Easy 1, Normal 2, Hard 5, Impossible 9. The stored `Difficulty` field is
obsolete and can disagree: trust DifficultyIndex. The exact selection formula is not published (unconfirmed).
- Minimum is a target, not a promise: fewer spawn if nothing fits.
- Give a spread of CRs, for example party level -3 to +1. A list of only strong creatures spawns very few or ignores balance.
- Standard palette encounters use Normal.

## Challenge rating
CR is computed from hit dice, natural AC, HP against average for those dice, walk rate, ability total, spells, special
abilities, save bonuses, feat CR values and inventory value, then multiplied by a racial modifier. Below about 1.5 it is
shaved and becomes a fraction (1/8, 1/6, 1/4, 1/3, 1/2). Above that it is rounded. The Adjustment is added last.
It ignores synergy, tactics, on-hit effects, immunities and most of what makes a fight hard. Treat it as a first guess.

## Balance rules of thumb (all unconfirmed guidance; play test)
- Fair fight for 4 players of level L: one creature of CR about L, or several of CR L-3 to L-1.
- Solo player: CR L-3 to L-2 per fight; more with henchmen. Fighters handle more than low-level wizards.
- Boss: CR L+2 to L+4, with room to fight and a rest point before it.
- Watch for: paralysis, poison, disease, ability or level drain, stun, damage reduction, spell casters, many attackers.
  These are far deadlier than their CR at levels 1-5.
- Vary groups: a brute, ranged attackers, a caster. Leave a resting chance between hard fights (rest is on by default).

## XP and loot
- Kill XP comes from xptable.2da: row = player level, column = creature CR; then module XP Scale, multiclass penalty and party
  size. Creatures far below the party give little; the table levels off far above.
- CR Adjustment therefore changes rewards: don't inflate it to farm XP or deflate it just to spawn a monster.
- Monsters using the default spawn script drop random treasure; see the creatures guide to turn it off.

## Fixed creature or encounter
Placed creatures: exact positions, patrols, conversations, no respawn. Encounters: scale with the party, can respawn, don't
exist until triggered (better for performance). Bosses and named NPCs should be placed.

Sources:
- https://nwn.wiki/download/attachments/327727/Bioware_Aurora_Encounter_Format.pdf?api=v2
- https://nwn.wiki/download/attachments/327727/Bioware_Aurora_Creature_Format.pdf?api=v2 (CR procedure)
- https://nwn.wiki/x/UIBGAg
- Local game data: encdifficulty.2da, fractionalcr.2da, xptable.2da, Chapter1.nwm, nwtoolset.exe dialog definitions
