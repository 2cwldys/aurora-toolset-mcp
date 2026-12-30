# Items, custom gear and merchants

## Item blueprints
**A rare or legendary one with a name, a story and magic for its level:** `make_finds`, guide `rarities`.
**Quickest:** `edit_blueprint` with kind "item": copies or opens one, fills in name, tag, descriptions ("meDescIdentified", "meDescUnidentified") and cost, adds
and removes effects with their values, and saves. An unknown effect or value changes nothing and lists the right ones. Below: what it all means,
and the steps by hand for looks and the rest.
New: Wizards > Item Wizard (type, name, quality, category), or better, right-click a standard item > Edit Copy.
Blueprint = <resref>.uti. Loose items in an area are `"List"` in the .git.

| Tab | What is there | GFF fields |
|---|---|---|
| General | Name, Tag, Blueprint Name (resref, 16), Category, Charges (0-250), Stack Size, Additional Cost, Plot Item, Stolen. Read-only: Total Cost, damage, AC, Required Level, Required Lore | LocalizedName, Tag, TemplateResRef, Charges, StackSize, AddCost, Plot, Stolen, Cost |
| Appearance | icon or parts and colors; armor: per body part, robe | ModelPart1-3, ArmorPart_*, Cloth1/2Color, Leather1/2Color, Metal1/2Color |
| Properties | Available -> Assigned, Edit Property, Identified, Undroppable | PropertiesList, Identified, Cursed |
| Description | unidentified and identified text, Variables | Description, DescIdentified, VarTable |
| Comments | notes | Comment |

- Base type (BaseItem) is fixed by the source item. It decides slot, damage dice, critical range and needed proficiency.
- Plot items can't be sold. Undroppable (Cursed) items can't be removed, sold or stolen.
- Unidentified items (Identified 0) need Lore or an identify service before use.
- Stack Size only matters for stackable types (ammunition, thrown weapons, potions, gold, etc).

## Colors in words
`edit_blueprint("night_plate", copy_of="Full Plate", values={"Item Name": "Night Plate", "Color": "black", "Metal 2": "gold", "Cloth": "dark red"})`
- **Armor, helmets, cloaks** have two metals, two cloths and two leathers: Metal, Cloth, Leather for both of a kind, "Metal 1" for one, Color for all. A word, "#304050", or a
  number from `color_chart` (0 to 175). From a single color the second of each pair gets a darker shade. Cloth and leather armor keeps its buckles and studs.
- **Weapons** come ready-made in few colors, mostly steel, gold, copper and greenish: {"Color": "gold"}, or Top, Middle, Bottom (blade, guard, grip). If this shape
  doesn't have it, the answer names those that do. For any other look see the next section.
- Everything else only has ready-made pictures: read_choices on the Appearance tab.
- On a creature it goes with wears, in one step: guide creatures.

## Weapons and shields with a look of their own
`make_thing("Doomcleaver: a black battleaxe with gold trim and a purplish red glow")`, or the same words in the `wears` of a creature: `["a flaming black greatsword"]`.
No Blender. The shape is the game's, everything else comes from the words, with an icon that fits. It goes into the hak `my_things`, its blueprint into the module.
- **Which:** all weapons, staffs, wands, shields and ammunition of the game, by their names or as people say it: axe, sword, bow, shield, wizard's staff.
- **Made of:** any material or color of the guide `things`: "black steel", "gold", "bone", "rusty", "blue ice", "oak". A color alone is that color on its metal or wood.
- **Its parts:** "with a red blade", "with gold trim", "with a black leather grip", "with a ruby in the pommel".
- **Runes:** "with runes", "with silver runes", "with glowing blue runes".
- **Light:** glow in any color, flames, lightning, frost or mist, sparks, stars, each also in a color: "green flames", "a purplish red glow". Or holy, evil, acid. "With a glowing
  emerald" only the stone shines, with "glowing runes" only the runes.
- **Its shape:** jagged, ornate, plain, single-bladed, double-bladed, huge, slim chooses among the game's shapes.
- **To change it:** `make_thing("with a green glow", name="Doomcleaver")`, "red instead of black", "no glow", or `edit_blueprint("Doomcleaver", values={"Glow": "green"})`. That works
  for every weapon of the module, also one made by hand: it keeps what it can do. Whoever carries, sells or keeps one has the new look at once. A name somebody gave stays;
  one that came by itself follows the look: "red instead of black" makes a Red Battleaxe of the Black Battleaxe.
- **Several:** "two red longswords and a blue dagger", or one in each line.
- **What it can do** goes into the same sentence: `make_thing("a longsword called Winterbite, +2, 1d6 cold damage, 2d6 damage against undead, regenerates 1")`. All bonuses and protection of the guide `properties` work, also a
  property of the user's own or of their haks by its name ("Bone Splitter", "Elemental Bane fire 1d6"). The answer says what is on it ("Its magic: ..."), and names what the game can't do on such a thing. Cold, fire and the like are
  seen, too, unless another look is said. Later: `make_thing("+3 and haste", name="Winterbite")`, or `edit_blueprint` with effects and remove_effects, which takes something off.
  A rare or legendary one whose magic shall be chosen for a level: guide rarities.
- A new shape needs a model: guide models.

## Armor is made of pieces
Neck, torso, belt, pelvis, right and left shoulder, bicep, forearm and hand, thighs, shins, feet, and a robe over it: each is a model of its own with a
number, and each can be changed alone.
1. `armor_pieces("shoulder")` shows every look with its number, also those of the module's haks. Choose by looking: the style must fit the other pieces.
2. `change_armor("guard_plate", {"shoulders": 14, "torso": 57, "left hand": 5}, copy_of="nw_aarcl004")`. What you don't name stays.
- The torso decides the armor class (0 cloth to 8 full plate), and with it weight and penalties. The others only change the look.
- Left and right may differ: one large shoulder pad looks like a gladiator.
- 1 is bare skin for most pieces. Robe 0 is none; a robe hides much of the rest.
- Colors go for the whole armor, not for a piece.
- A helmet is an item of its own, always closed. An open face is only possible as a choice of head of the creature.
- New pieces: `make_armor` with only those, such as shol and shor, and `over` for the rest. See the guide models.

## Item properties
Each PropertiesList entry: PropertyName (row of itempropdef.2da), Subtype, CostTable, CostValue, Param1, Param1Value.
The numbers are row indexes, not bonus values: verify by looking them up in the 2da files, or read back the dialog.
Common choices: Enhancement Bonus or Attack Bonus, Damage Bonus, AC Bonus, Ability Bonus, Saving Throw Bonus, Damage
Resistance / Immunity / Reduction, Regeneration, On Hit, Cast Spell (uses charges or per-day uses), Light, Keen, and use limits
by class, race or alignment. Which ones are offered depends on the base type.
- A Cast Spell property with a charge cost needs Charges above 0 or it cannot be used.
- AC or attack bonuses of the same kind don't stack in game; the highest applies (unconfirmed).

## Changing an existing item
- An item in the module (palette, Custom): right-click > Edit. A standard item can't be changed: Edit Copy makes the module's own.
- General: `set_field` "eName", "eTag", "eResRef" (the blueprint's file name; only for a new copy).
- Description: `set_field` "meDescUnidentified" and "meDescIdentified". What the effects do is listed there by itself.
- Effects, on the Properties tab: `choose_item` ["Enhancement Bonus"] or ["Damage Bonus", "Cold"], `press_button` "bAdd". It starts at its
  lowest value and is listed under Assigned, such as "Enhancement Bonus [+1]" or "Damage Bonus : Cold [1 Damage]". To set the value:
  `choose_item` that row, `press_button` "Edit Property", `choose_item` the value (["+3"], ["1d6 Damage"]), `press_button` "bCostSelect"
  (or "bParam1Select" for the right-hand list), OK. "bRemove" takes the chosen row away.
- `read_lists` shows all available effects; don't search them with contains, that takes a minute.
- Adding an effect can switch Identified off: look at it before OK. Check the new Total Cost and Required Level on General.
- **Items already placed, carried or in a store are copies.** They keep the old values: change those one by one through their own
  Properties, or place the item again. After saving, `verify_field("NAME.uti", ...)`.
- What a player reads about a property comes from the property itself. Effects no property offers need a script: a "Unique Power" property
  and a script named like the item's tag (see recipes).

## Armor
The TORSO part decides the base armor value, and with it AC, max Dex bonus, armor check penalty, arcane spell failure, weight
and required proficiency (parts_chest.2da ACBONUS, armor.2da). Changing the torso model can silently turn light armor into heavy.
Check the AC shown on the General tab after every appearance change. Clothing is torso value 0. Armor shows on part-based
(player-race) creatures only.

## Cost and level restriction
- Cost = (base cost + 1000 x (positive property weight squared - negative squared) + spell costs) x stack x base multiplier +
  Additional Cost. Properties grow in price with the square of their total, so stacked bonuses get expensive fast.
- Required Level comes from cost via itemvalue.2da. Max single item cost per level: 1:1000, 2:1500, 3:2500, 4:3500, 5:5000,
  6:6500, 7:9000, 8:12000, 9:15000, 10:19500, 11:25000, 12:30000, 13:35000, 14:40000, 15:50000, 16:65000, 17:75000,
  18:90000, 19:110000, 20:130000. Custom content may replace this table.
- It only blocks use when the server or game enforces item level restrictions (ILR), a player/server option.
- Additional Cost changes the price (and so the required level) without changing power.

## Custom weapons and armor for monsters
1. Edit Copy a standard item of the wanted base type; give it a new name, tag and resref.
2. Add properties; check Total Cost and Required Level.
3. Equip it in the creature's Inventory. The creature needs the proficiency feat, and size limits apply (Small creatures can't
   use large weapons; Large ones hold bigger ones).
4. Leave Dropable off unless it is meant as loot. Very expensive gear also raises the creature's CR.
5. Natural attacks: use creature weapon items on the Claw 1 / Claw 2 / bite slots and a creature hide for damage reduction,
   resistances, immunities or regeneration. Edit Copy them too; never change the standard ones.
6. Verify the .uti, then the creature's Equip_ItemList.

## Merchants and stores
**Quickest:** `make_shop` with the user's own words, "a blacksmith who sells weapons and armor": the keeper, goods for the level of the area, the store, and what opens it. Guide `shops`. Below: what it all means, and the steps by hand.
A store is a toolset-only object (`"StoreList"` in the .git, blueprint .utm) that a conversation opens. It is invisible to players.
- In the toolset: Wizards > Merchant Wizard. It asks for the store and shopkeeper and writes the conversation and open script.
- By hand: place a store beside an NPC; in the NPC's dialogue give the "show me your wares" reply an Actions Taken script:
  `void main() { OpenStore(GetNearestObjectByTag("MY_STORE"), GetPCSpeaker()); }`
- Basic tab: Name, Tag, Inventory, Sell Mark Up (MarkUp, player pays this %), Buy Mark Down (MarkDown, store pays this %),
  Identify Price (-1 = won't identify), Buy Stolen Goods + its mark down (BlackMarket, BM_MarkDown), Has Limited Gold /
  Gold Amount (StoreGold, -1 = unlimited), Has Maximum Buy Price (MaxBuyPrice, -1 = none).
- Standard general store values: MarkUp 150, MarkDown 35, identify 100, unlimited gold. Keep MarkDown well under MarkUp.
  The BioWare PDF's wording for these two is swapped; go by the dialog labels.
- Advanced: resref, OnOpenStore, OnStoreClosed, Update instances. Restrictions: "will NOT buy" or "will ONLY buy" item types.
- Inventory: drag items; tick Infinite for goods that never run out. Without the toolset: `edit_blueprint("my_shop", copy_of="nw_storgenral001", values={"Inventory": "Torch (infinite), Longsword x2"})`. StoreList struct ids are the panels: 0 armor, 1 misc,
  2 potions, 3 rings, 4 weapons; items are in each one's ItemList with Infinite.
- Stores keep their stock during a game, including what players sell to them (unconfirmed).

Sources:
- https://nwn.wiki/download/attachments/327727/Bioware_Aurora_Item_Format.pdf?api=v2
- https://nwn.wiki/download/attachments/327727/Bioware_Aurora_Store_Format.pdf?api=v2
- Local game data: nwtoolset.exe dialog definitions, itemvalue.2da, nw_storgenral001.utm, Chapter1.nwm
