<!-- wiki: 🚩 | A war over territories | Two sides fight over areas with a flag in each, and who holds what stays over a restart | A war between players -->
# A war over territories
**One call:** `make_system` with the user's own words. The areas have to be there, all else is made:
```
make_system(what="a war between the Legion and the Horde over the Old Mill, the Bridge and Millbrook. The herald stands in Castle Hale")
make_system(what="a territory war, Red against Blue, over every area")
```
Players against players. One area is enough to begin with, and more can come later. For guards and monsters that attack: guide `ambushes`.

## What can be said
- **The sides:** "a war between the Legion and the Horde over Millbrook", "the sides are called the Sun and the Moon". Nothing said: Red and Blue. The first has red flags and the second blue ones.
- **The territories:** "over the Old Mill and the Bridge", "every area is a territory", "Millbrook is a territory, too", "the Bridge is no territory any more". A number alone, as in "over five territories", is enough if there are just as many areas beside that of the herald. Twelve at most.
- **The herald:** "Captain Rolf is the herald", "the herald is in Castle Hale". Players tell the herald for whom they fight. Somebody who is there keeps what they had to say. Nothing said: a Herald of the War is made where the players begin.
- **How one takes a territory:** "taking a territory needs two minutes", "a territory is safe for 10 minutes after it was taken". Nothing said: one minute, and five.
- **What it brings:** "whoever takes one gets 200 gold and 50 xp", "they fight for nothing". Nothing said: 100 gold for each who stood there.
- **A cease-fire:** "either side can offer a cease-fire of 20 minutes", "there are no cease-fires". Somebody of one side offers it at the herald, and somebody of the other agrees within five minutes. Nothing said: ten minutes.
- **War chests:** "each side has a shared war chest", "each territory brings 30 gold an hour into the war chest", "everybody may take 200 gold a day out of the war chest", "take the war chest away". Nothing said: no chests. With one, and nothing more said: 50 gold an hour for each territory, and nobody takes any out.
- **Gates:** "with a gate that has to be broken", "the Old Mill has a gate", "no gate at the Bridge", "the gates hold 1,000 damage", "the gate is rebuilt for 1000 gold", "the gate can't be rebuilt". As long as it stands nobody takes that flag. Nothing said: each territory has one then, it withstands 600 damage, and 1,000 gold make a broken one whole.
- **Engines:** "rams and catapults for 500 gold from the war chest", "siege engines cost 400 gold", "rams for 200 gold and catapults for 700 gold". A gate without a word about them brings rams along, for nothing else breaks it. Nothing said: 300 gold for a ram and 600 for a catapult.
- **Guards:** "guards paid from the war chest", "three guards of level 8 for 250 gold", "guards cost 200 gold". Nothing said: two fighters of level 5 for 300 gold.
- **The end:** "the side that wins the war gets 1,000 gold each". Nothing said: only the honor.

Each later sentence changes what it names, and the rest stays. "How is the war?" reads it back. "Take the war away" puts all back as it was, and the herald stays.

## How it goes
1. A player tells the herald for whom they fight. Nobody can join the winning side just because it wins: the team with more players in the game takes nobody until both are alike.
2. Both sides are enemies from then on, even in one party, and again each time somebody comes back into the game.
3. Whoever stands within ten meters of a flag, with nobody of the other side there, takes it bit by bit. They read how far they are.
4. Both sides are there: nothing moves. Nobody is there: it goes back. The other side is there: it goes back twice as fast.
5. The side that holds it reads once a minute at most that it is attacked.
6. It is taken: the flag changes its color, everybody reads it, those who stood there get their reward, and it is safe for a while.
7. One side holds all of them: it has won, and all flags belong to nobody again. With one territory there is no such end.

8. A cease-fire: nobody is an enemy, and no territory can be taken. Everybody reads when it begins, when one minute is left, and when it is over.
9. A war chest: its fighters put 100, 1,000 or 10,000 gold into it at the herald. What the territories bring comes only while one of that side is in the game. Those who win the war share out their own chest among all of them who are in the game, and that of the others stays.

## How a siege goes
1. Gates, engines and guards are all paid from the war chest, so each side has one then. Somebody tells the herald "I want to speak about gates, engines and guards", and hears what each costs and how all of theirs are.
2. An engine comes into the bag, in parts. Used on the ground near a gate it stands there, turned to the gate. Each side has three at most in the field.
3. Every six seconds it strikes, as long as one of its side stands within five meters of it. A ram reaches 6 meters and does 25 damage, a catapult reaches 40 and does 15. Several work at the same time.
4. Its own side uses it, and it is in the bag again: so it is moved, or saved. The others attack it until it breaks: 120 hit points for a ram and 80 for a catapult.
5. Those who hold the place read once a minute at most that their gate is attacked. It breaks: everybody reads it, ruins lie there, and the flag can be taken as before.
6. Whoever holds the place has the gate made whole at the herald, while no enemy is there. Half the damage costs half the price.
7. Guards stand around the flag from the next look on and attack the other side. As long as one of them is there nobody else takes the flag. They are gone when they have fallen or the place is lost, and then new ones can be hired.
8. A cease-fire, or a dungeon master who lets the weapons rest: no engine strikes, none can be harmed, and the guards let everybody be. Gates can be rebuilt then.
9. Somebody has won the war: all gates are whole again.

**Not in it:** walls around a whole place, doors of the tileset as gates, engines that shoot at people, and ladders. Say so.

Whoever leads the game finds two more lines at the herald: the weapons rest, and the war goes on.

## What it is made of
- `au_war` at OnHeartbeat of each flag, at OnClientEnter of the module in front of what stood there, and in the talk of the herald. `au_war_if` decides which line is said. `au_war_inc` names all variables.
- The rules are variables of the module: `AU_WAR_SIDE1`, `AU_WAR_SIDE2`, `AU_WAR_TAKE`, `AU_WAR_REST`, `AU_WAR_GOLD`, `AU_WAR_XP`, `AU_WAR_PRIZE`, `AU_WAR_TRUCE` (minutes), `AU_WAR_CHEST`, `AU_WAR_PAYS`, `AU_WAR_EVERY` (minutes), `AU_WAR_DRAW`, and a file name and a name for each territory. The area has its number in `AU_WAR_LAND`.
- Sieges: `au_siege` and `au_siege_if`, only in a module that has them. `au_siege_inc` names the variables: `AU_WAR_GATE` (what it withstands), `AU_WAR_MEND`, `AU_WAR_RAM`, `AU_WAR_CATAPULT`, `AU_WAR_GUARDS`, `AU_WAR_WATCH` (how many guards), `AU_WAR_GUARD` (the file name of their blueprint), and `AU_WAR_GATED1` for a territory with a gate. `au_siege` also stands at OnActivateItem of the module, in front of what stood there.
- The gate has the tag `AU_GATE`: `au_gate`, or `au_gate_low` where less floor is open, and `au_gate_down` when it is broken. It stands before the flag, its front to those who come, and there is a way around it: it protects the flag by the rule, not by blocking the area. Move it, or give the blueprints another look.
- What stands beside it has the tag `AU_GATE_SIDE`, comes and goes with the gate, and stays when that is broken. Under the open sky a gate of 9 meters stands between two towers (`au_gate_tower`), 15 to 20 meters before the flag. Inside, and where less floor is open and level, it is a low gate with a fence on each side (`au_gate_fence`), 11 meters before the flag or nearer, and in the narrowest places the low gate alone.
- Three flags: `au_flag0` black and white for nobody, `au_flag1` red, `au_flag2` blue. One stands in each territory, on the most open floor. Move it in the toolset where another spot is better.
- When the server restarts, all of it stays: the campaign database `au_war` keeps who holds which land, who fights for whom, what lies in the war chests, and how many wars each side has won, how each gate is, where which engine stands, and how many guards are left. Only a cease-fire ends with it. Delete it, and the war begins anew.
- Each territory has *Player vs. Player* on *Full*, for the game knows no smaller place for it. Tell the user: players can hurt each other everywhere in it.

## When it goes wrong
- **"Over which five areas do they fight?"**: there are more areas than that, or fewer. Name them, or make some more.
- **"no area is called ..."**: make it with `new_area`, then say "... is a territory, too".
- **A place gets no flag of its own color**: somebody took the three blueprints out of the module. Say any sentence about the war again, and they are back.
- **Two players of both sides can't hurt each other**: they are in an area where *Player vs. Player* is off, such as the one of the herald.
- **"before the flag in ... is no room for a gate"**: the smallest one stands 3.5 meters before the flag, with open, level floor below it, room for a ram before it and a way around it. Move the flag in the toolset, and say again that the place has a gate.
- **"The gate is too far away"**: a ram has to stand right before it. Use the ram, and it is in the bag again.
- **"NOT DONE"** names what was not understood: make that with the other tools.
