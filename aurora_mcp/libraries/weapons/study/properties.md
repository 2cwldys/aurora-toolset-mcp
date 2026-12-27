<!-- study: feature | 🗡️ | Properties of your own | Soulbiting, Thornmail, Emberstorm: what a sword, a ring or an armor does, under a name of its own | properties | items_sword.webp -->
# Properties of your own

The game knows about eighty things that a sword or a ring can do. Say what yours does, and it gets a name that players read on it and that builders find in the toolset.

<div align="center">
<img src="../../../../docs/images/items_sword.webp" alt="A golden longsword standing on a grid, shown on its own page" width="60%">
</div>

*"A weapon property called Soulbiting: +1d6 damage against elves, and it heals the wielder 3."*

## Say it like this

| You say | What you get |
|---|---|
| *"A weapon property called Soulbiting: +1d6 damage against elves, and it heals the wielder 3"* | Two things that the game can do, under one name |
| *"Elemental Bane: a weapon property with a choice of fire, cold or acid, 1d6/2d6 damage"* | One property with three choices and two strengths |
| *"Emberstorm: a weapon property, on a hit a chance of 25% to do 2d6 fire damage to all around, reflex half"* | Something the game has no effect for: a script does it with a hit |
| *"Thornmail: an armor property, whoever strikes the wearer takes 1d6 piercing damage"* | The same for armor and shields: it happens to the one who strikes |
| *"Mossheart: a ring property, +4 herbalism, +2/+4 wisdom, regenerates 1"* | A skill of your own works, too |

It can be for melee weapons, staves, bows and slings, throwing weapons, ammunition, gloves, armor and shields, helmets, or all that is worn besides. The game knows no finer kinds: *"for swords"* is for all melee weapons.

## Step by step

### 1. Look first
```python
preview("a weapon property called Soulbiting: +1d6 damage against elves, and it heals the wielder 3")
```

The answer says in the words of the game what it will be: *Damage Bonus vs. Racial Type : Elf [1d6 Damage]; Regeneration: Vampiric [+3]*. It also names what was left open, such as the kind of damage. Nothing is made until your yes.

### 2. Make it
```python
make_rule("a weapon property called Soulbiting: +1d6 damage against elves, and it heals the wielder 3")
```

Several at once: one in each line. A skill, a feat and a property that belong together can stand in the same call.

### 3. Give it to a thing
```python
edit_blueprint(kind="item", name="Elfbane", copy_of="nw_wswls001", values={"Item Name": "Elfbane"}, effects=[{"effect": "Soulbiting"}])
edit_blueprint(kind="item", name="Firebrand", copy_of="nw_wswls001", effects=[{"effect": "Elemental Bane > Fire", "value": "2d6"}])
```

What the game doesn't allow on a thing is refused: a weapon property doesn't go on a ring.

<div align="center">
<img src="../../../../docs/images/items_knight.webp" alt="A knight in black and gold plate with a sword, standing in a ring of light before a door" width="70%">
</div>

*"A knight in black plate with the Elfbane"*: things of your own are known by their names.

In the toolset it stands among the properties of the game. This sword was made with *"a longsword called Winterbite with a red glow, +2, 1d6 cold damage, Bone Splitter"*. Bone Splitter was made here, and it brought the healing along:

<div align="center">
<img src="../../../../docs/images/properties_window.webp" alt="The window of an item in the toolset: a sword that glows red, at the left all properties there are, with Bone Splitter among them, at the right those it has: Bone Splitter, cold damage 1d6, Enhancement Bonus +2, Regeneration Vampiric +3 and the red glow" width="80%">
</div>

### 4. Change it
Things that have it keep what they got. Take it off them (`remove_effects=["Soulbiting"]`), say the whole sentence again under the same name, and give it to them again.

## How it works

The game does nothing for a property that it doesn't know. It only shows its name. So each of yours brings along what the game does know:

- **What the game can do** stands on the thing beside your property. A table of your hak, `prop_parts.2da`, says which of the game's effects belong to it.
- **What only a script can do** comes with a hit, the way the game's own spells on weapons do. The script is written for you, and you can read it.
- **By hand in the toolset** your property is in the list of an item like all others. The thing then only has the name. The script `prop_put_on` gives it the rest when a player puts it on.

## When it goes wrong

- **"The game has no effect of a thing that does this."** The words are of something that a person can do, not a thing. Make a [feat](../../rules/study/rules.md) of it.
- **"Not for bows and slings."** The game has no extra damage on bows. Give it to the arrows: *"for ammunition"*.
- **A creature has the thing, and nothing happens.** You gave it by hand in the toolset, and creatures don't start the script. Give it with `edit_blueprint`.
- **Another module doesn't know it.** It needs the hak and the .tlk with the texts. `make_release` packs both.
- **Not tried yet:** the running game. In the toolset it was. Put the thing on and strike once before your players do.

## For agents

1. `guide("properties")` has all words that work.
2. One thing with one effect needs no property of its own: `edit_blueprint` with the game's effect.
3. Use the line of `effects=` from the answer as it stands: the names of choices and strengths are in it.
4. An own skill or feat that it speaks of goes into the same call, in a line before it.
