<!-- wiki: ⚖️ | Areas for a level | Fights, chests and traps that fit who plays | The world -->
# Areas that fit a level
grade(area, "how hard is it?") reads the saved area and measures it. With a level it says what doesn't fit: grade("Old Mine", "does it fit a party of four of level 5?").
- One character: "for one player of level 3". Without a number of people it is a party of four. Without a level it takes the one that the area's own monsters are for, and says so. If nobody there
  fights, name a level.
- Fights: a creature with a challenge as high as the level is fair for four. 4 more is a boss.
- Finds: itemvalue.2da names the dearest single thing for each level: 5,000 gold at level 5, 19,500 at level 10.
- Traps: the harm comes from the trap's own script. The weakest people of that level shall survive two of them, and a rogue who learned it can find and undo them. "Minor" says little: a
  minor electrical trap does 28 on average, a strong frost trap 13.
- Locks: what a rogue of that level opens if they take their time.
All of it counts with your own haks: another itemvalue.2da, other traps, other classes. These numbers say what is likely, not how it plays: ask the user to try the fight.
