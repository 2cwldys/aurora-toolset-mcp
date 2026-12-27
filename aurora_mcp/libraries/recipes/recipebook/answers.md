# How large a creature looks
example: ogres look a little larger | goblins are half as large | make dragons bigger
say: look* ... (larger|bigger|smaller|taller|shorter), (larger|bigger|smaller|taller|shorter|huge|tiny|small|large) ... look*, larger, bigger, smaller, taller, half as large, twice as large, twice as big, half the size, size
weak: look*, as, bit, little, much, drawn, appear*
of: creature

## Answer
No table says how large a creature is drawn: that is in its model. A single one can be made larger, and a new kind can be made in another size.

## Then
- One that stands in the module: set_properties("AREA > ITS_TAG", {"Scale": 1.2}), 1.0 is as large as now.
- A new kind for all to come: make_monster(hak="my_things", code="big_one", name="Big One", moves_like="Ogre", size=1.2), and then place it.

# Which class can use an item
example: wizards can use longbows | druids can wield scimitars | longbows are allowed for wizards
say: can (use|wield|wear|equip), allow*, usable, able to (use|wield|wear)
not: monk weapon*, weapon* (for|of) monk*
of: class, item

## Answer
No table joins classes and items. An item asks for a feat, and a class has that feat or not.

## Then
- See which feat it is, and give it to the class: make_rule("wizards get weapon proficiency (martial) at level 1"), or make_rule("longbows can be used by everybody").

# How much a spell does
example: fireball does more damage | cure light wounds heals twice as much | haste lasts longer | magic missile hurts less
say: damage, heal*, lasts, lasting, last ... (longer|shorter|round|minute|turn|hour|second)*, duration, longer, shorter, hurt*, stronger, weaker, dc, save*
not: from level, level, circle*
weak: damage, much, as, more, less, long, longer, shorter, second*, round*, minute*, turn*, hour*, cost*
of: spell

## Answer
How much a spell does, how long it lasts and what a save against it helps stands in its script, not in a table.

## Then
- A spell of your own like it: make_rule("Greater Fireball: a ball of fire, wizard 5, 12d6 fire damage, reflex half").
- The game's own changed for all: look_up("SPELL NAME script") names its script. Then change_script(that name, [{"old": "...", "new": "..."}]) puts the changed one into the module, and it counts there.

# How hard the fights are
example: make my game harder | the whole module is too easy | the monsters are too strong for my players
say: (game|module|world|server|campaign|everything|fight*|monster*|enem*|battle*) ... (harder|easier|easy|hard|difficult|tough|tougher|stronger|weaker|strong|weak), (harder|easier|tougher) ... (game|module|world|fight*|monster*|enem*|battle*)
not: trap*, poison*, disease*, lock*, find, disarm, resist, damage, crit*, weapon*
weak: too, much, for, whole, bit, little, far, way

## Answer
No table makes a whole game harder: that is in who stands where, and in their levels.

## Then
- grade("AREA", "make this fit for a level 8 party of four") makes the fights of an area as hard as that, and grade("AREA", "how hard is it?") measures them.

# Where nobody can rest
example: players can't rest in my dungeon | no resting | nobody can rest there
say: (not|no|nobody|never|forbid*|disallow*|prevent*) ... rest*
not: enem*, near*, monster*, take*, second*, minute*, round*
weak: can, anymore, anywhere, area*, dungeon*, cave*, crypt*, town*, city, wilderness, allow*, there, inside, outside

## Answer
Each area says by itself whether one can rest in it.

## Then
- set_properties("AREA", {"No Rest": true}) forbids it there, false allows it again.

# How long a day is
example: the days are longer | an hour lasts 10 minutes | the night is shorter | the sun shines longer
say: day* ... (longer|shorter|last*), hour* ... (longer|shorter|last*), night* ... (longer|shorter|last*), sun ... (longer|shorter|shin*), length of ... (day|night|hour)
weak: last*, minute*, second*, hour*, day*, night*, long, real, time

## Answer
That is a setting of the module and no table.

## Then
- set_properties("module", {"Minutes/Hour": 10}): so many minutes of real time last one hour of the game. The hours of dawn and dusk stand on the same page.

# What dying costs
example: dying costs no experience | players lose 10% xp when they die | no penalty for respawning
say: dying, die, dies, death, respawn*, killed
weak: cost*, experience, gold, lose*, losing, penalty, level*, percent, when, after
not: disease*, save*, hit die, dice, trap*

## Answer
What dying costs is done by the script that runs when somebody respawns, not by a table.

## Then
- make_system("players lose 10 % of their xp when they die") does it from a sentence: also where they wake up, how long they wait, and who raises them. Guide dying.
- read_script("nw_o0_respawn") shows the game's own. change_script("nw_o0_respawn", [{"old": "...", "new": "..."}], save_as="my_respawn") makes yours, and set_properties("module", {"OnPlayerRespawn": "my_respawn"}) lets the module use it.

# Prices in a shop
example: my shop is cheaper | the merchant sells for half the price | shops buy for more
say: shop*, store*, merchant*, trader*, seller*
not: page*, tab*, item*
weak: sell*, buy*, price*, cheap*, expensive, cost*, charge*, pay*, more, less, half, gold

## Answer
Each shop has its own mark-up. The table only holds what a plain item is worth.

## Then
- edit_blueprint(name="THE SHOP", kind="merchant", values={"Sell Mark Up": 120, "Buy Mark Down": 40}): it sells for 120 percent of the worth and buys for 40.

# A new value for a property of magic items
example: a new item property value | I want another value for an item property
say: item propert*, propert* value*
weak: value*, item*, new, another, more, own, magic

## Answer
Each kind of property has its values in a table of its own, so it depends on which one is meant. A new value is a new row there.

## Then
- Which table: itempropdef has a row for each property, its CostTableResRef is a row of iprp_costtable, and that one holds the name of the table. study_2da explains all of them.
- Damage of 3d6, for example: change_2da("iprp_damagecost", [{"row": "new", "copy_of": 10, "set": {"Label": "3d6", "NumDice": 3, "Die": 6}}], "my_things"). The toolset lists it under the name of the row it was copied from, for that name is a number for a text of the game.

# A picture, a sound, music or a model of one's own
example: a new portrait for players from this picture | my own loading screen in the list | a new piece of ambient music from song.bmu | a new sound set | a new appearance from the model c_mything
say: new ... portrait*, own ... portrait*, new ... loading screen*, own loading screen*, new ... music, own ... music, ambient music, new ... sound set*, new ... soundset*, own sound set*, new appearance*, own appearance*, new ... from ... model, new ... look* from
weak: picture*, image*, list, piece*, song*, tune*, file*, model*, appearance*, portrait*, loading, screen*, ambient, music, sound*, set, look*, called, named

## Answer
Those bring a file along, and there is a tool for each that writes the row into its table by itself.

## Then
- A portrait: portrait(of="NAME", picture="C:/pictures/face.png").
- A loading screen: loading_screen(area="AREA", picture="C:/pictures/inn.png").
- Music: make_music("C:/music/song.mp3", area="AREA").
- A creature with a model of its own: make_monster(hak="my_things", code="mything", name="My Thing", moves_like="Troll", model="C:/models/mything.glb").
- Files that are there already, such as c_mything.mdl or a sound set: make_hak("my_things", files=[...]), then a row that names it: change_2da("appearance", [{"row": "new", "copy_of": 102, "set": {"LABEL": "My_Thing", "RACE": "c_mything"}}], "my_things"). For a sound set it is the table soundset with RESREF, for music ambientmusic with Resource.
