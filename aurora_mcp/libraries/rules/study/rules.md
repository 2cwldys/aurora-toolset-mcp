<!-- study: feature | 👑 | Spells, classes and races of your own | A storm knight with powers for forty levels, a ball of blue fire, lizardfolk players can choose: said in a sentence, shown before it exists | make_rule, rules, spells, races | rules_race.webp -->
# Spells, classes and races of your own

Say what you dream of, and see what it would be before anything is made: every level of a class, the text a player reads, a comparison with the game's own.

<div align="center">
<img src="../../../../docs/images/rules_race.webp" alt="The page of the new race Lizardfolk: a green lizard person with a snout, a crest and a tail, and beside it the abilities, the body and the movements" width="100%">
</div>

*"A race of lizardfolk: green scales, a long tail, a snout, clawed feet, +2 strength."* The page also says what it costs: the body makes the hak about 10 MB larger, and compared with humans it is *a little stronger*.

## Say it like this

| You say | What you get |
|---|---|
| *"Ice Burst: a ball of blue fire, wizard 3, 5d6 cold damage in a small circle, reflex half, leaves frost on the ground"* | A spell with its text, its script and its scroll |
| *"A storm knight: a class like a fighter with lightning powers, d10, only lawful"* | A class planned to level 40 with nine powers |
| *"A race of frost dwarves, +2 constitution, resistant to cold"* | A race that players can choose |
| *"Fire Breath: a feat, once per day, a cone of fire, 4d6 fire damage, needs Toughness"* | A feat that may be taken at a new level |
| *"Every elf has it"* | A feat for a race of the game |

## Step by step

### 1. Ask to see it
```python
preview(what="Ice Burst: a ball of blue fire, wizard 3, 5d6 cold damage in a small circle, reflex half, leaves frost on the ground")
```

<div align="center">
<img src="../../../../docs/images/rules_spell.webp" alt="The page of a new spell: a burst of blue fire and the frost it leaves on a grid at night, and beside them the text that a player reads, with level, school and save" width="100%">
</div>

On the page somebody casts it, again and again. Here the same spell is written down first and then thrown at goblins:

<div align="center">
<img src="../../../../docs/images/spells.gif" alt="The sentence of the spell Ice Burst is typed while an old wizard writes its glowing scroll at a desk. In a laboratory they throw a ball of blue fire: it bursts among goblins, who fall, and frost stays on the ground" width="100%">
</div>

The answer has the text as the player reads it, and what was chosen because nobody said it. Read both, and say what should be different.

### 2. Say yes
*"Yes, make it like that."* Or give the same sentence to `make_rule`. Several things go one in each line. A spell, a feat and a class that belong together go into one call.

### 3. Give it to somebody
```python
make_person(who="a lizardfolk ranger with a longbow", area="Sanctum")
make_person(who="a storm knight, level 8, who knows Ice Burst", area="Sanctum")
```

<div align="center">
<img src="../../../../docs/images/rules_ranger.webp" alt="A lizardfolk ranger in leather armor with a longbow, standing on the page of a new person" width="50%">
</div>

Nobody in the knight's classes casts Ice Burst at that level, so the answer says they can use it twice a day as a special ability.

What a people is known by comes along: say the horns, the tail, the wings or the beard once, with the race, and everybody of it has them.

<div align="center">
<img src="../../../../docs/images/races.webp" alt="Four peoples of one's own side by side before a throne: a green lizardfolk with a snout and a tail, a red emberkin with black ram horns and a forked tail, a pale skyborn with white wings, and a blue frost dwarf with a white braided beard. Below each stands the sentence that made its race" width="100%">
</div>

A player's character gets a tail and wings only from a script. Head and hair they choose themselves.

### 4. Change it later
Say the whole sentence again under the same name. A spell may be told only what is new: `make_rule("8d6 and green", name="Ice Burst")`.

## When it goes wrong

- **STRONGER or STRONG in the answer.** The class or spell is far above what the game gives at that level. The answer says what would even it out: decide.
- **A feat that asks for a race or a character level.** The game cannot ask that, and the answer says so.
- **Players don't have the body yet.** The script gives it when they enter, rest or gain a level. Until then they look like a human.
- **Somebody else in the game lacks the rows.** Everybody who plays needs the hak and its `.tlk`. `make_release` packs both.
- **A new spell is not there in the running game.** It appears when the module is loaded again.

## For agents

- `guide('rules')`, `guide('spells')`, and `guide('races')` for bodies of their own.
- Show it first, ask once. A module has to be open, because scripts are compiled in it.
- The page takes movements, times and lights from the rows and the script of the spell. How far away the target stands is ours, and a beam isn't drawn yet.
- Never claim it works in the game: tell the user to make a new character and try.
