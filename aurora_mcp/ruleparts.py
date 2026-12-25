"""What classes, feats and races are made of, in lists: which class or race of the game a word means, sets of powers, words for scores. callings.py and ancestry.py work with it.
A new set of powers or a new word is one more entry.
Library "races and classes"."""

# ---- classes
DONORS = [("Paladin", r"paladins?|holy (?:knights?|warriors?|fighters?)|crusaders?|templars?"), ("Blackguard", r"blackguards?"), ("Barbarian", r"barbarians?|berserkers?|savages?"), ("Monk", r"monks?|martial artists?"), ("Bard", r"bards?|minstrels?|singers?"),
          ("Ranger", r"rangers?|hunters?|archers?"), ("Rogue", r"rogues?|thie(?:f|ves)|scouts?|spy|spies|assassins?|swashbucklers?|duelists?"), ("Druid", r"druids?|shamans?"), ("Cleric", r"clerics?|priests?|healers?"),
          ("Sorcerer", r"sorcerers?|warlocks?|sorceress(?:es)?"), ("Wizard", r"wizards?|mages?|casters?|witch(?:es)?"), ("Fighter", r"fighters?|warriors?|knights?|soldiers?|guards?|samurais?|gladiators?")]
# what a class gets that is only said to have powers of a kind: (level, uses a day or 0 for all the time, the name behind its power, the sentence). {x}: the kind of damage, {p}: the power
SETS = {
    "harm": [(1, 3, "Touch", "a bolt of {p}, 1d6 {x} damage per level up to 5d6"), (3, 0, "Skin", "resists {x} 10"), (6, 0, "Weapon", "+2 {x} damage"), (9, 1, "Burst", "a wave of {p} around the caster, 1d6 {x} damage per level up to 10d6, reflex half, only enemies"),
             (12, 2, "Shield", "self only, burns those who hit it, +2 armor, 1 minute"), (15, 1, "Stride", "self only, hastes, 1 minute"), (18, 1, "Storm", "rain of {p}, 1d6 {x} damage per level up to 20d6, huge circle, reflex half, only enemies"),
             (23, 0, "Heart", "resists {x} 30"), (28, 0, "Fury", "+4 {x} damage")],
    "heal": [(1, 3, "Touch", "a touch that heals 1d8+1 per level up to 10"), (3, 0, "Mercy", "+1 saves"), (6, 1, "Cleansing", "a touch that cures poison, disease and blindness"), (9, 1, "Circle", "heals 3d8+1 per level up to 20, all friends in a large circle"),
             (12, 0, "Life", "regenerates 1"), (15, 1, "Shelter", "all friends in a large circle, +4 armor, +2 saves, 1 minute"), (18, 1, "Return", "a touch that raises the dead"), (23, 0, "Grace", "regenerates 2")],
    "mind": [(1, 3, "Gaze", "dazes one, will negates, 3 rounds"), (3, 0, "Calm", "immune to fear"), (6, 1, "Friend", "charms one, will negates, 1 minute"), (9, 1, "Blur", "self only, 20% concealment, 1 minute"),
             (12, 1, "Blast", "a cone, stuns, will negates, 2 rounds"), (15, 0, "Wall", "+3 saves"), (18, 1, "Command", "dominates one, will negates, 1 minute"), (23, 0, "Truth", "true sight")],
    "nature": [(1, 3, "Grasp", "entangles all in a medium circle, reflex negates, 4 rounds"), (3, 0, "Bark", "+2 armor"), (6, 1, "Sting", "poisons one, fortitude negates"), (9, 0, "Root", "+2 constitution"),
               (12, 1, "Hide", "self only, stone skin, 5 minutes"), (15, 0, "Sap", "regenerates 1"), (18, 1, "Wrath", "a rain of thorns, 1d6 piercing damage per level up to 15d6, huge circle, reflex half, only enemies"), (23, 0, "Heartwood", "+4 armor")],
}
EPITHET = {"fire": "Flame", "cold": "Frost", "electricity": "Storm", "acid": "Acid", "sonic": "Thunder", "divine": "Radiant", "negative": "Shadow", "mind": "Mind", "nature": "Wild", "positive": "Healing", "magic": "Arcane"}
# ---- names of feats that people say otherwise
ALSO = {"sneak attack": "sneak attack (+1d6)", "heavy armor": "armor proficiency (heavy)", "medium armor": "armor proficiency (medium)", "light armor": "armor proficiency (light)", "shields": "shield proficiency", "low light vision": "low-light vision",
        "uncanny dodge": "uncanny dodge i", "rage": "barbarian rage (1x per day)", "martial weapons": "weapon proficiency (martial)", "simple weapons": "weapon proficiency (simple)", "exotic weapons": "weapon proficiency (exotic)",
        **{f"{how} {word}": f"resist {name} energy" for how in ("resistant to", "resistance to", "resists", "resistance against", "used to") for word, name in
           (("cold", "cold"), ("frost", "cold"), ("ice", "cold"), ("fire", "fire"), ("heat", "fire"), ("acid", "acid"), ("electricity", "electrical"), ("lightning", "electrical"), ("sound", "sonic"), ("thunder", "sonic"))}}
NOT_FEATS = {"sleep", "darkness", "invisibility", "haste", "poison", "artist", "lucky", "expertise", "thug", "sap"}  # words that mean something else in a sentence, unless "feat" stands before them
# ---- races
LIKE = [("Dwarf", r"dwar(?:f|ves|ven)|duergars?"), ("HalfElf", r"half[- ]?el(?:f|ves|ven)"), ("Elf", r"el(?:f|ves|ven)|drows?|fey|fairy|fairies"), ("Gnome", r"gnomes?|gnomish"), ("Halfling", r"halflings?|small folk|hobbits?|kobolds?|goblins?"),
        ("HalfOrc", r"half[- ]?orcs?|half[- ]?orcish|orcs?|orcish|ogres?|half[- ]?giants?|giants?|trolls?"), ("Human", r"humans?|men|people|folk|tieflings?|aasimars?|genasis?")]
NATURE = {"strong": ("Str", 2), "mighty": ("Str", 2), "nimble": ("Dex", 2), "agile": ("Dex", 2), "quick": ("Dex", 2), "tough": ("Con", 2), "hardy": ("Con", 2), "clever": ("Int", 2), "smart": ("Int", 2), "wise": ("Wis", 2), "charming": ("Cha", 2), "beautiful": ("Cha", 2),
          "weak": ("Str", -2), "clumsy": ("Dex", -2), "frail": ("Con", -2), "fragile": ("Con", -2), "stupid": ("Int", -2), "dull": ("Int", -2), "foolish": ("Wis", -2), "naive": ("Wis", -2), "ugly": ("Cha", -2), "gruff": ("Cha", -2)}
ADJECTIVE = {"Dwarf": ("Dwarven", "dwarf"), "Elf": ("Elven", "elf"), "HalfElf": ("Half-Elven", "half-elf"), "Gnome": ("Gnomish", "gnome"), "Halfling": ("Halfling", "halfling"), "HalfOrc": ("Half-Orcish", "half-orc"), "Human": ("Human", "human")}
SIZES = {"tiny": 1, "small": 2, "medium": 3, "large": 4, "huge": 5}  # rows of creaturesize.2da
