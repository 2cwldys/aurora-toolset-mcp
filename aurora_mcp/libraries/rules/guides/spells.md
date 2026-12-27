<!-- wiki: ✨ | Spells of your own | From a sentence: light, sound, rules, script and scroll | Rules and magic -->
# Spells of your own

`preview("Ice Burst: a ball of blue fire, wizard 3, 5d6 cold damage in a small circle, reflex half, leaves frost on the ground")`, show it to the user, and after their yes `make_it`.
The page shows how somebody casts it: they gather the magic, it flies, hits whoever stands there, and what stays lies on the ground, again and again. The movements, the times and the lights are those in its rows and its script;
how far away the target stands and how fast a ball flies is ours. Tell the user that this is the page and not the game. A beam between two people is not drawn yet.
Without a preview: `make_rule` with the same sentence. Several spells: one in each line. A module has to be open, because the scripts are compiled in it.

## What a sentence can say
- **Name**: before a colon, or "called ...". To change a spell made here, give its name in `name` and only what is new: `make_rule("8d6 and green", name="Ice Burst")`.
- **Like one of the game**: "like Fireball, but purple and with thunder", "like Slow, but for clerics of level 4". What isn't said stays.
- **Who casts it**: "wizard 3, cleric 4", "for druids of level 2". Sorcerers have the wizard's spells. Without it the level comes from how strong it is, and the answer says STRONG if it is far above the level.
- **How it comes**: ball, bolt or arrow, ray, cone, line, rain or storm, wave around the caster, touch, on oneself, cloud or wall that stays. "in a small / medium / large / huge / colossal circle", "8 m radius"; "long range".
- **What it does**: "5d6 cold damage", "1d6 per level up to 10d6", "heals 2d8+1 per level"; slows, holds, entangles, stuns, dazes, confuses, charms, dominates, frightens, blinds, deafens, silences, knocks down,
  turns to stone, poisons, kills, drains levels or life, curses; +4 strength, +2 attack, armor, saves, speed; haste, invisible, true sight, stone skin, resists fire 20, immune to fear, regenerates 3,
  temporary hit points, light; cures poison, raises the dead, dispels; summons a dire wolf; teleports. "leaves fire on the ground for 3 rounds". "only enemies", "all friends".
- **Save and length**: "reflex half", "will negates", "no save", "no spell resistance", "for a minute", "1 round per level".
- **Look and sound**: a color, a power (fire, ice, lightning, acid, thunder, holy, shadow, mind, thorns, healing), "with green smoke", "with thunder".

The answer has the text as the player reads it, what was chosen because nobody said it, and what wasn't used. Read both and tell the user what matters.

## Who gets it
- Wizards, sorcerers, clerics and the others see it in their list at that level; a wizard learns it from its scroll `sc_...`, which is in the palette: `place` it or put it into a chest or shop.
- `make_person("a frost mage, level 9, who knows Ice Burst and Haste")` learns it if its class and level can cast it, else it can do it twice a day as a special ability. Such as `edit_blueprint(..., values={"Special Abilities": "Ice Burst 2"})`.
- Weapons and items: `edit_blueprint` with Cast Spell, by its name.

## What is written
Rows in spells.2da, iprp_spells.2da and des_crft_scroll.2da behind those of the game, and for own light in visualeffects.2da, vfx_persistent.2da or progfx.2da, icons and colored models, all in the hak; the
texts in a .tlk named like the hak, which the module then uses. If it uses the .tlk of somebody else, ours begins as a copy of all of it. The scripts are in the module: `read_script("sp_...")`,
`change_script` for what a sentence can't say. If the hak goes to another module, take the scripts along (export them as an .erf) and set the .tlk there.

A spell isn't seen in a running game before the module is loaded again. The movements of the caster are those of the game. `check_haks` and the lines with CHECK say what points to nothing.
