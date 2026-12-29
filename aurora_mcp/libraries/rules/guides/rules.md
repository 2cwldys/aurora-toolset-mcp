<!-- wiki: 👑 | Own races, classes, feats and skills | Every level planned, compared with the game's own | Rules and magic -->
# Races, classes, feats and skills of your own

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
- **A voice of its own:** `give_voice("the race of frost dwarves: deep, slow")`, once the race is made. See `guide("speech")`.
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
- **Needs:** abilities, two feats, ranks in two skills, "needs Dodge or Mobility" (one of up to five is enough), an attack bonus, "a fortitude save of +8", spells of a level, "needs fighter 4", "epic", "only at first level".
  What the game's table has no room for is named in the answer before anything is made: a third needed feat or skill, a second "this or that", the level of two classes, a race, the level of a character as a whole. Read those lines to the user.
- **Once each:** one takes a feat one time. What the running game does with one of yours that is taken several times isn't known here, so it isn't offered.
- **Weapon Focus** and the like belong to a kind of weapon (baseitems.2da). A new kind of weapon isn't made here, so no such feat is, either.
- **In steps:** "Iron Hide: a feat, +1/+2/+4 natural armor", "2d6 fire damage, in 3 steps". Each step asks for the one before and takes its place.
- **A choice:** "Drake Breath: a feat, 3/day a cone of a choice of fire, cold or acid, 4d6 damage" makes one feat of each kind behind one name, as with Weapon Focus.
- **For the races and classes of the game:** "every elf has it", "fighters get it at level 3".
- **A person has it:** `make_person("a level 4 fighter with the feats Iron Hide, Dodge and Weapon Focus in longsword")`, with the word "feat". Feats of the game and of the user's haks, too. Nobody asks whether they could have chosen it.

## A skill
"a skill called Herbalism that druids and rangers can learn, based on wisdom, it lets one find healing herbs", "a new skill Sailing", "Cooking: a skill for everybody, two points for wizards". It gets its row, its text, a small picture
and its line in the skill table of each class.
- **Who learns it:** "for druids and rangers" means nobody else. "druids and rangers, two points for all others", "for all but wizards". Classes that are made in the same call can be named, too. Nobody said it: all, for one point a rank.
- **Ability and training:** "based on wisdom", "only with training" (without a rank nobody can try it), "armor hinders it".
- **What it does** isn't in the game: a skill is a number, and something has to ask for it. So make at least one thing that does:
  - **A person has it:** `make_person("a level 6 druid with 8 ranks in Herbalism")`, "skilled in Lore". `edit_blueprint(values={"Herbalism": 9})`. Works for the game's skills, too.
  - **A feat needs it or raises it:** "Herb Lore: a feat, +3 to Herbalism, needs 4 ranks in Herbalism" is its Skill Focus.
  - **An item gives it:** `edit_blueprint(kind="item", ..., effects=[{"effect": "Skill Bonus > Herbalism", "value": "+4"}])`.
  - **A talk asks for it:** the script `skill_check` with `{"skill": "Herbalism", "dc": 15}`. Put it on an answer of the NPC, with an answer for failure behind it. On a line of the player it rolls each time that line is shown.
  - **A thing asks for it:** the script `skill_use` as OnUsed: `set_properties(what="Fenbrook > HERBS", values={"OnUsed": "skill_use", "Useable": True, "Static": False, "Variables": "SKILL = Herbalism, DC = 15, GIVES = nw_it_medkit001"})`.
    GIVES is the file name of an item. More: SAYS and FAILS (what they read, in quotes), AGAIN (minutes until the next try, 10 if nothing is said).
  - **An own script asks for it:** `GetIsSkillSuccessful(oPC, 28, 15)` rolls d20 + ranks + ability. SKILL_HERBALISM is no word of the game: use the number that the answer gave.
- `make_rule` brings both scripts along; they find every skill by its name.
- Not tried in the running game: what characters that exist already see of a new skill. Say so, and test it with one before players do.

## Change it
Say the whole sentence again with the change, under the same name: the row stays, so characters who have it keep it. Take none out again that somebody has.

## What is written
All in the hak, behind the rows of the game: classes, racialtypes, feat, skills with the cls_skill_ tables, spells, packages, portraits, and the cls_ and race_feat_ tables of its own, icons; the names in the .tlk of the hak, which the module then uses.
What works all the time has no words in the game's tables, so the script `rule_passive` gives it: to players when they enter, rest, gain a level or come back to life. The scripts that these events of the module had before are
still called. Creatures from `make_person` get it by the OnSpawn `rule_on_spawn`. For the hak in another module, export these scripts, too, with `make_hak("rules.erf", files=["rule_passive", "rule_on_enter", ...])`.

Try it in the game before players do: a new character shows whether it can be chosen, and what it reads like. Everybody who plays needs the hak and the .tlk; `make_release` packs both.
