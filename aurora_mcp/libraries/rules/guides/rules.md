<!-- wiki: 👑 | Own races, classes and feats | Every level planned, compared with the game's own | Rules and magic -->
# Races, classes and feats of your own

`preview("a storm knight: a class like a fighter with lightning powers, d10, only lawful")` shows every level from 1 to 40, all powers in words, the text that players read, and a comparison with the
game's own class. Show it to the user, change the sentence until it is right, and after their yes `make_it`, or `make_rule` with the same sentence. Several things: one in each line. A spell, a feat and a
class that belong together go into one call, for the module is closed and opened only once then. Spells: `guide("spells")`.

## What can be given
Words that work for a race, for a class and for a feat alike. The game's own feats go by their names. All else becomes a feat with a script, and the answer says which way it went.
- **Numbers:** "+2 strength", "+4 hide and spot", "+1 all skills", "+2 will saves", "+2 saves against poison", "+3 natural armor", "+2 dodge", "+1 attack", "+2 fire damage", "one extra attack per round", "+20% speed", "10% slower",
  "10 extra hit points", "spell resistance 14". With - before the number they are weaknesses: "-2 will", "-2 spot", "vulnerable to fire".
- **Protection:** "resists cold 10", "50% immune to fire", "immune to fear", "damage reduction 5/+1", "regenerates 1", "20% concealment".
- **Senses and skills:** "darkvision", "low light vision", "true sight", "martial weapons", "heavy armor", and every other feat of the game.
- **Used some times a day:** "twice a day a cone of acid, 2d6 acid damage", "once a day invisible for 1 minute", "at will": all that a spell can do. A spell of the game goes by its name: "once a day Darkness".

## A race
"a race of frost dwarves, +2 constitution, -2 charisma, resistant to cold, bluish skin", "Moon Kin: a race like elves, clever but frail, once a day invisible for 1 minute, favored class wizard, 1 extra feat".
- It has the bodies, voices and faces of the race of the game that it is like: dwarves, elves, gnomes, halflings, half-elves, half-orcs or humans. "a race of lizardfolk, with a snout and a long tail" gets a body of its own from the library `bodies`, see its guide races. One that its row in appearance.2da names already stays when the race is changed.
- It keeps what that race can do ("without the gifts of elves" drops it), and gets feats of the game by name, own gifts in words as below, abilities, extra feats and skill points.
- **Body and age:** "small" or "large" is the size for the rules, "20% smaller" how it is drawn. "age 60", "32 points to buy abilities", "a feat every 2 levels", "2 extra skill points".
- Rangers can choose it as their favored enemy. Players find it when they make a character. They choose the color of their skin themselves.
- `make_person("a frost dwarf smith")` makes one, with the skin that was said.
- **Horns, tail, wings, beard, hair:** "a race of emberkin: dark red skin, black ram horns, a forked tail". Everybody whom `make_person` makes of it has them, unless their own sentence says otherwise. A player's character gets tail and wings only from a script (`SetCreatureTailType`, `SetCreatureWingType`).

## A class
- **Name first**, then the class of the game it is like. What isn't said stays as there: "Hexer: a class like a sorcerer, d6, 4 skill points, skills lore and hide, middle attack, good fortitude and will saves".
- **Who may be one:** "only lawful", "never evil", "lawful good".
- **Powers of a kind:** "with lightning powers" (fire, ice, acid, thunder, holy, shadow, healing, mind, nature ...) gives a whole set over the levels, which needs no more words.
- **Each power by itself:** "at level 1 a black ray, 3d6 negative damage, 3 times a day, at level 3 darkvision, at level 5 immune to fear, at level 10 Big Wave: a wave of fire, 10d6, once a day". All that a spell can do (guide spells) and all
  feats of the game by name.
- **Spells:** "casts druid spells", or a list of its own: "spells: Magic Missile 1, Slow 3, Ice Burst 3". "no spells".
- **More:** "bonus feats every 3 levels", "+1 strength every 4 levels".
- **Prestige class:** "Shadow Priest: a prestige class like a cleric, needs base attack 4, Iron Will and spells of level 2, 10 levels". Like a class that casts, it lets the spells of the class before go on.
- The last line compares it with the game's class. STRONGER: tell the user, with what would even it out.
- `make_person("a storm knight, level 20")` makes somebody of it through the toolset's Levelup Wizard. With two classes: "storm knight 5 and cleric 5".

## A feat
"Fire Breath: a feat, once per day, a cone of fire, 4d6 fire damage, reflex half, needs Toughness and 5 ranks in Concentration", "Iron Hide: a feat, +2 armor, only for wizards". Everybody can choose it at a new level who has what it needs.
- **Needs:** abilities, feats, ranks of skills, an attack bonus, spells of a level, "needs fighter 4", "epic". The game can't ask for a race or for the level of a character as a whole: the answer says so.
- **In steps:** "Iron Hide: a feat, +1/+2/+4 natural armor", "2d6 fire damage, in 3 steps". Each step asks for the one before and takes its place.
- **A choice:** "Drake Breath: a feat, 3/day a cone of a choice of fire, cold or acid, 4d6 damage" makes one feat of each kind behind one name, as with Weapon Focus.
- **For the races and classes of the game:** "every elf has it", "fighters get it at level 3".

## Change it
Say the whole sentence again with the change, under the same name: the row stays, so characters who have it keep it. Take none out again that somebody has.

## What is written
All in the hak, behind the rows of the game: classes, racialtypes, feat, spells, packages, portraits, and the cls_ and race_feat_ tables of its own, icons; the names in the .tlk of the hak, which the module then uses.
What works all the time has no words in the game's tables, so the script `rule_passive` gives it: to players when they enter, rest, gain a level or come back to life. The scripts that these events of the module had before are
still called. Creatures from `make_person` get it by the OnSpawn `rule_on_spawn`. For the hak in another module, export these scripts, too, with `make_hak("rules.erf", files=["rule_passive", "rule_on_enter", ...])`.

Try it in the game before players do: a new character shows whether it can be chosen, and what it reads like. Everybody who plays needs the hak and the .tlk; `make_release` packs both.
