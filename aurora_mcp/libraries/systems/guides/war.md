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

Whoever leads the game finds two more lines at the herald: the weapons rest, and the war goes on.

## What it is made of
- `au_war` at OnHeartbeat of each flag, at OnClientEnter of the module in front of what stood there, and in the talk of the herald. `au_war_if` decides which line is said. `au_war_inc` names all variables.
- The rules are variables of the module: `AU_WAR_SIDE1`, `AU_WAR_SIDE2`, `AU_WAR_TAKE`, `AU_WAR_REST`, `AU_WAR_GOLD`, `AU_WAR_XP`, `AU_WAR_PRIZE`, `AU_WAR_TRUCE` (minutes), `AU_WAR_CHEST`, `AU_WAR_PAYS`, `AU_WAR_EVERY` (minutes), `AU_WAR_DRAW`, and a file name and a name for each territory. The area has its number in `AU_WAR_LAND`.
- Three flags: `au_flag0` black and white for nobody, `au_flag1` red, `au_flag2` blue. One stands in each territory, on the most open floor. Move it in the toolset where another spot is better.
- When the server restarts, all of it stays: the campaign database `au_war` keeps who holds which land, who fights for whom, what lies in the war chests, and how many wars each side has won. Only a cease-fire ends with it. Delete it, and the war begins anew.
- Each territory has *Player vs. Player* on *Full*, for the game knows no smaller place for it. Tell the user: players can hurt each other everywhere in it.

## When it goes wrong
- **"Over which five areas do they fight?"**: there are more areas than that, or fewer. Name them, or make some more.
- **"no area is called ..."**: make it with `new_area`, then say "... is a territory, too".
- **A place gets no flag of its own color**: somebody took the three blueprints out of the module. Say any sentence about the war again, and they are back.
- **Two players of both sides can't hurt each other**: they are in an area where *Player vs. Player* is off, such as the one of the herald.
- **"NOT DONE"** names what was not understood: make that with the other tools.
