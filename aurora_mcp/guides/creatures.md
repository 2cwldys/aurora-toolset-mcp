# Creature Properties
**Quickest for somebody new:** `make_person` with the user's own words, see the next part. It shows them first, and `make_it` makes them after the user's yes. `preview` with one of them in each line shows versions side by side.
**For single settings:** `edit_blueprint` copies or changes any creature, with settings, colors, clothes and levels in one call. By its file name or the name people see:
`edit_blueprint("Zariel", values={"Hair": "white", "Classes": "Fighter 6, Blackguard 4", "Intimidate": 9}, wears=["black full plate with gold trim", "a black battleaxe with a purplish red glow"])`
`set_properties` does the same to one that is placed. {"Template": "Vampire"} applies a template, {"Special Abilities": "Darkness 2, Fear"} adds abilities.
**Spells:** {"Spells": "Fireball 2, Empowered Magic Missile, no Haste"} for a class that casts. "only ..." takes all others away, "none" all of them, "as Cleric" names one of two classes. All places are taken as a rule: the answer says what went for the new one. What the class can't cast is refused, and "Special Abilities" is the way for it.
Open: right-click a placed creature or a palette blueprint > Properties. Standard blueprints are read-only: right-click > Edit Copy
(Custom palette) and change the copy. Only one creature editor can be open. Set a short unique Tag and Blueprint ResRef (16 max).
Placed = `"Creature List"` in <area>.git; blueprint = <resref>.utc. Buttons: Inventory, OK, Cancel.

| Tab | What is there | GFF fields |
|---|---|---|
| Basic | names, Tag, Race, Appearance, Phenotype, Gender, Description, Portrait, Conversation, No Interrupt, palette Category | FirstName, LastName, Tag, Race, Appearance_Type, Phenotype, Gender, PortraitId, Conversation, Interruptable |
| Statistics | 6 abilities (base, min 3), Natural AC, save Bonus (may be negative), Base Hit Points, Movement Rate | Str Dex Con Int Wis Cha, NaturalAC, fortbonus, refbonus, willbonus, HitPoints, CurrentHitPoints, MaxHitPoints, WalkRate |
| Appearance | body parts, head, colors, wings, tail (part-based models only) | Appearance_Head, BodyPart_*, Color_*, Wings_New, Tail_New (older files: Wings, Tail) |
| Classes | Alignment, up to 8 classes (levels 1-60), Package, Levelup Wizard | ClassList[Class, ClassLevel], StartingPackage, GoodEvil, LawfulChaotic |
| Skills | ranks | SkillList (one entry per skills.2da row, field Rank) |
| Feats | filter, tick feats | FeatList[Feat] |
| Spells | pick class, spell level, metamagic; Save/Load/Clear class spell list | in ClassList: MemorizedList0-9, KnownList0-9 |
| Special Abilities | spell-like abilities with caster level | SpecAbilityList[Spell, SpellCasterLevel, SpellFlags] |
| Scripts | 13 events; Load/Save Script Set | Script* below |
| Advanced | see below | |
| Comments | builder notes | Comment |

## People and monsters from a sentence
`make_person("a red skinned tiefling blackguard in black armor with a purplish red glowing axe", area="goblinmeadow", x=30, y=30)`
One call: the blueprint, its clothes, weapons with a look of their own, and it stands there. Look at the picture in the answer.
- **Who:** human, elf, dwarf, gnome, halfling, half-elf, half-orc. Drow, wood elf, duergar, deep gnome, tiefling, aasimar, genasi, half-dragon, vampire and more. Man, woman, child; old, young, fat. A child has a small body of its own, a child's face of its people (an elf girl has pointed ears) and clothes closed up to the neck, which needs the hak of the module; "the game's own girl" or "boy" is the game's whole model, without any hak.
- **What:** a trade (guard, smith, innkeeper, priest, pirate, witch, beggar, king ...) or classes ("a level 5 wizard", "fighter 6, blackguard 4"). It brings clothes, weapons, faction,
  portrait and voice that fit. What the sentence says counts before that.
- **Or a creature of the game:** "a wolf", "an orc shaman", "a red dragon", also with other weapons. Its skin has no colors: `make_monster` repaints it.
- **Portrait:** one of the game's that fits, or "with a portrait of his own": painted from how he really looks, see `guide("portraits")`.
- **Looks:** hair in any color, long, short, ponytail, braids, bald; beard, moustache, eyepatch, scar, horns, hood, hat. Skin, tattoos, wings and tail by color or kind.
- **Clothes and weapons:** "in chainmail and a red cloak with gold trim, with a flaming sword and a wooden shield". More about that in the next part.
- **On a horse:** "on a black horse", "who rides a gray horse with leather barding", "four mounted guards", "on a nightmare", "on a horse with a red and black cloth". "On foot" with their name takes it away. Only for peoples a player can be.
- **Also:** "hostile" or "who attacks everybody", "lawful good", "a priest of Torm", "called Old Marta".
- **Where:** area with x and y or next_to, or in the sentence: "next to the well", "at 30, 31", "facing the gate", "around the campfire".
- **What they do:** "who sits on the throne", "at the door", "dances", "sweeps the hall, at night sleeps in the inn". See guide life.
- **Several:** in one sentence, as the user says it: "the king and his four servants", "a bandit chief and five of his men", "an old couple", "a family of four", "a choir of four", "a patrol of six", "six guards, two of them with crossbows". Or one in each
  line, which is much quicker than one by one. "Two dwarf guards" are two copies of one blueprint, each with a head of its own. "Servants" without a number are three.
  Whole stories, too: "The king sits on his throne. Two guards stand at the door. The guards wear red cloaks." "A merchant with her daughter" stand side by side.
- **Those who stand there:** "the guards in red cloaks" and "the king is old" change them, and "a guard" is one more. The answer says so if "the guard" may be one of several.
- **A crowd:** "twelve people live there", "eight villagers", "six wedding guests". One blueprint, and its copies are men and women, young and old, each with a face, a voice and clothes of
  their own. What you say holds for all: "six women", "six guests in red robes". So never make them one by one for that.
- **To change somebody:** the name and only what changes: `make_person("long red hair, a blue dress", name="Old Marta")`. The placed copies change, too.
- **Another one of somebody:** only the name, and a place.
- The answer names the words it had no use for, such as "tall" or the color of the eyes.

## Colors, clothes and classes in words
- **Colors:** Skin, Hair, Tattoo 1 and 2: a word ("red", "pale", "drow", "dark green", "blond"), "#304050", or a number from `color_chart` (0 to 175).
- They only show on a look made of parts: Human, Elf, Dwarf, Gnome, Halfling, Half-Elf, Half-Orc. So do clothes. People with a ready-made look ("Human, Male 03") get that
  of their race by themselves, and the answer says so. Monsters have none: `make_monster` without model repaints them.
- **Wings and Tail** by name, "Demon", "Devil", or by the row of wingmodel.2da and tailmodel.2da. Head by its number. The race stays: a tiefling is a Human with a Subrace.
- **wears:** an item of the palette, with colors before it or after "with": "dark red leather armor with black trim", "Longsword", "Torch". Trim is the second of the two
  metals, cloths and leathers. Colored ones become the module's own items. "armor: dark red" dyes what it wears, "left hand: Torch" names the place, "no helmet"
  empties it. What it had there is gone, not in its backpack.
- **Plain clothes** from pieces of the game, without a hak: "a brown vest over a cream shirt and dark green trousers", "a long gray coat over a white shirt", "a leather apron", "a burgundy doublet
  with gold sleeves", "rags", "a green dress with a white apron". A woman gets a dress unless trousers, a shirt, a vest, a coat or an apron are named.
- **One person, told in two parts:** "Tilda, a human woman, a knight in silver plate" is one. With "and" before the second part they are two.
- **Weapons and shields in any look:** "a flaming black greatsword", "a longsword with glowing blue runes", "a dark red tower shield with gold trim". What the game doesn't have
  is made on the way (guide items). For that the module is closed and opened once: put all of it into one call.
- **Cloaks** without magic in any color: "a red hooded cloak", "a black cloak with a dragon on it", "a blue cloak with gold trim". `make_thing("dark green", name="Watch Cloak")` colors one that is there, cut and magic stay. The toolset never draws a cloak on people: a picture without one is right. In the window's preview, a drag with the right button turns the figure, the left one moves it.
- A weapon for both hands leaves none for a shield: the tool knows which, also for small creatures.
- **Classes:** "Fighter 6, Blackguard 4", "Wizard 5", or "8" for its own class. The levels bring hit points, feats, skills, spells and ability points. A prestige class gets what it
  needs: skills, feats, alignment, and if you name no other class the levels before it. Another first class or fewer levels: it starts again at level 1.
- **Own races, classes and spells** from `make_rule`: "a frost dwarf storm knight, level 8, who knows Ice Burst" (guides rules and spells).
- **Skills and feats** by name: {"Hide": 8, "Cleave": true}. What you set yourself, such as {"Strength": 18}, counts last.

## Changing skills, feats, spells and special abilities by hand
The calls above do all of it. In the window: open the tab, then `read_table(contains)` and `choose_cell(row, column, value)`:
`choose_cell("Hide", "Rank", "8")`, `choose_cell("Power Attack", "Assigned", "true")`, `choose_cell("Fireball", "Known", "1")`,
`choose_cell("Animate Dead | Spells", "Uses", "2")` (two rows have that name). Portrait: `press_button("Portrait")`, then
`choose_cell("GobChiefA_")` and OK. OK may warn about too many spells for the class: many standard creatures have that; Yes keeps them.

## Creature Wizard
`choose_menu` "creature wizard" (all object wizards exist only while an area is open). Next stays grey until the page is
complete: the palette category must be the deepest one, and a portrait must be chosen. Going Back forgets the portrait.
The last page before Finish is "Review Statistics". The result is a blueprint in the Custom palette, not a placed creature.

## Stats
- Saved abilities are BASE values: racial modifiers, feats and gear are added in game. The dialog shows the total.
- HitPoints is the rolled base without Constitution; MaxHitPoints includes it (Con bonus x level, at least 1 per level). The toolset
  keeps CurrentHitPoints = HitPoints, so a new creature spawns at full health.
- Base saves are not stored (they come from class levels); only the three bonus fields are.
- Spellcasting needs the casting ability high enough for the spell level (usually 10 + spell level, unconfirmed). NPC wizards have no spellbook: only memorized
  spells are cast. Bards and sorcerers use the Known lists. NPC clerics have no domain choice (add domain feats by hand).
- Special abilities: one entry per daily use (unlimited is SpellFlags bit 4). Caster level in game is capped at 15.

## Levelling by hand: the Levelup Wizard
`"Classes": "Fighter 6"` does all of this, and abilities, skills and feats that `edit_blueprint` gets along with it are what somebody has in the end. By hand: Classes > choose Package (decides the feats, skills, spells and raised ability) > Levelup Wizard > set classes and levels.
It adds hit points (average die), an ability point every 4th level, skills, feats and spells. A level typed straight into the Classes boxes adds none of them.
The wizard only adds levels, shifts alignment to fit a class, and refuses a prestige class until its skills and feats are there. Otherwise the toolset
allows illegal feats, HP and abilities.

## Advanced tab
- Faction (FactionID) and Edit Factions. Monsters: Hostile (1). Townsfolk: Commoner (2). Guards: Defender (4).
- Challenge Rating: Calculated, Adjustment (CRAdjust), Challenge Rating (ChallengeRating). In base-game files ChallengeRating
  already INCLUDES the adjustment (BioWare's doc says to add them: don't add twice). Adjustment changes XP and encounter picks, not power.
- Lootable corpse (Lootable), Corpse Decay Time (DecayTime), Treasure Model (BodyBag), Disarmable, Plot (Plot),
  Immortal (IsImmortal: stays at 1 HP), No Permanent Death (NoPermDeath), Perception Range (PerceptionRange 9-13; 11 = default),
  Sound Set (SoundSetFile), Subrace, Deity, Apply Template (vampire, half-dragon ...), Variables (VarTable).

## Scripts
Fields: ScriptHeartbeat, ScriptOnNotice, ScriptSpellAt, ScriptAttacked, ScriptDamaged, ScriptDisturbed, ScriptEndRound,
ScriptDialogue, ScriptSpawn, ScriptRested, ScriptDeath, ScriptUserDefine, ScriptOnBlocked.
Standard set: nw_c2_default1-7, 9, a, b, d, e (newer set: x2_def_*). Never leave them empty: the AI stops working.
The default OnSpawn (nw_c2_default9) walks waypoints AND gives the creature random treasure. Turn treasure off with local int
X2_L_NOTREASURE = 1 on the creature or module. Behaviour switches, local int = 1 on the creature: X2_L_SPAWN_USE_STEALTH,
X2_L_SPAWN_USE_SEARCH, X2_L_SPAWN_USE_AMBIENT, X2_L_SPAWN_USE_AMBIENT_IMMOBILE, X2_L_IS_INCORPOREAL.
Other flags (day/night posts, combat style) need an edited copy of the spawn script under a NEW name.

## Inventory
Tabs: Standard Equipment, Natural Equipment (Claw 1, Claw 2, Special Attack = bite, Hide); backpack below.
Per selected item: Dropable, Pickpocketable (only Dropable items end up as loot).
Equip_ItemList: struct id = slot: head 1, chest 2, boots 4, arms 8, right 16, left 32, cloak 64, rings 128/256, neck 512, belt 1024,
arrows 2048, bullets 4096, bolts 8192, claw left 16384, claw right 32768, bite 65536, hide 131072. Blueprint entries hold
EquippedRes; placed creatures hold the whole item. Backpack: ItemList (InventoryRes in blueprints).
Creature weapons and hides are items (palette creature items: nw_it_crew*, nw_it_creitem*). Damage and natural resistances live
there, so keep them when re-equipping a monster.

## Placed copies
A placed creature is a copy. `edit_blueprint` and `make_person` change the copies in all areas with it. What somebody gave one of them by hand, a tag, other hair, a
variable, stays, and the answer names it. By hand it takes a right-click on the custom blueprint > Update Instances, which takes all of that from EVERY copy: its own
tag, name, scripts and variables. Only where it stands, its size and where it looks stay. Right-click a placed creature > Add to Palette makes a blueprint from it.

## Making a monster stronger or weaker
Change one lever, read CR, then play test. From gentle to large:
1. Count: more or fewer creatures.
2. HitPoints and NaturalAC (quick, predictable).
3. Weapon/hide properties, armor, potions.
4. Abilities (Str = hit and damage, Dex = AC, Con = HP, casting stat = DC and spell access).
5. Class levels through the wizard (BAB, saves, feats, spells).
Weaker: the reverse, plus remove special abilities, spells and on-hit properties (poison, paralysis, level drain), which CR
undervalues. A low-level party cannot hurt damage reduction without magic weapons.

Sources:
- https://nwn.wiki/download/attachments/327727/Bioware_Aurora_Creature_Format.pdf?api=v2
- https://nwn.wiki/x/bYBGAg
- Local game data: nwtoolset.exe dialog definitions, base .utc files, nw_c2_default9, x2_inc_switches
