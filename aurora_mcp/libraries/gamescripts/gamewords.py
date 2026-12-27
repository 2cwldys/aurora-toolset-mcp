"""What people say about what happens in a game, as ideas: "takes a seat", "is seated" and "sits down" are one. gamesearch.py weighs them, and the notes about the game's scripts are read with the same words.

A line: the idea, a colon, and the words for it. Words in their plain form: "opens", "opened" and "opening" are found by themselves. ".." stands for up to three words between: "put .. out" is also "puts the light out".
"< other" at the end: it is a kind of something else, and whoever asks for that may mean this one, too. A word may stand in several lines: then either of them is meant."""
import difflib
import functools
import re
from typing import NamedTuple

DEEDS = """
sit: sit, sat, seat, seated, take a seat, sit down
light: light, lit, ignite, kindle, glow, shine, light up
putout: put .. out, blow .. out, extinguish, go out, douse, is out, are out, burn down, out by day, out in the morning, off by day, off in the morning, off at sunrise
switch: switch, turn .. on, turn .. off, toggle, on and off, up and down, back and forth, pull, activate, flip, switched on, switched off
open: open, open up, swing open, unbar
close: close, shut, fall shut
lock: lock, barred, bar the, relock
unlock: unlock, unbolt, pick the lock
talk: talk with, talk to, start .. talk, start .. conversation, start .. dialog, begin .. conversation, begin to talk, start to talk, starts talking, speak with, speak to, conversation with, chat with, open .. conversation, address, talks to me, get a dialog, get a conversation, opens a dialog, talking
say: say, speak, tell, read, readable, text, sentence, word, comment, one liner, floating text, message
teleport: teleport, teleporter, transport, port, beam, bring me, bring us, bring .. player, take me to, take us to, take .. player to, take .. party to, take .. to another, lead down, lead into, lead to, lead us, bring down, send to, sent to, carry to, jump to, arrive, transfer, move the player, moved to, get to, get down to, go down to, go down into, gets me to, brought to, another place, bring .. everybody, take everybody, come out at, warp, travel to
search: search, detect, notice, discover, find, spot, perceptive
pray: pray, kneel, kneel down, worship, meditate
appear: appear, spawn, show up, emerge, come out of, crawl out of, creep out of, pop up, come into being, summon, materialize, create
transform: turn into, turn .. into, transform, change into, change .. into, change its shape, change shapes, become a, become an, become the, become alive as, polymorph, shapeshift, change shape, change his shape, change in combat, change in the fight
awake: wake, wake up, awake, awaken, come alive, become alive, come to life, rise, rise from, climb out of, get up, animate, alive, stir, crawl out of, jump out of
walk: walk along, walk between, walk from, patrol, march, walk his, walk their, walk its, make .. round, do .. round, waypoint, route, guard .. route, walk up and down, walks to, on patrol, rounds
gohome: go home, go to bed, homes, at home, into their homes, to their houses, go to sleep in their houses, in their beds
wander: wander, roam, stroll, walk about, walk around, walk randomly, walk aimlessly, random walk, stray, graze, move around, move about, walks here and there, without a goal, aimless, strolling
flee: run away, run from, runs off from, flee, escape, take to flight, run for his life, panic, scared, flight
leave: leave, go away, vanish, disappear, walk off, run out of, walk away, walk out, go off, be gone, is gone, leaves the area, run to the exit, run off, walks to the exit, depart
peaceful: not attack, doesn't attack, don't attack, never attack, never attacks, not fight, doesn't fight, never fight, harmless, peaceful
nextmodule: next module, next chapter, another module, second module, new module, next part, starts the module, start .. module, load .. module
attack: attack, hostile, fight, angry, turn against, assault, get mad, aggressive, start a fight, kill me, kill us, go for me, turn on me, become an enemy, draw .. sword, draw .. weapon, aggro
surrender: surrender, give up, yield, beg for mercy, give himself up, lay down .. weapon, stop fighting, capitulate
follow: follow, come along, come with, accompany, tag along, go with, escort, come along with me, travel with me
join: join, join my party, join the party, join us, hire, recruit, enlist, new companion, new henchman
dismiss: send away, send .. away, dismiss, fire my, fire the, you are fired, are fired, is fired, fire someone, part way, get rid, leave my party, leave the party, leave our, leave my, fire him, no longer needed, no longer follow, no longer travel, not follow, not travel, not come with, stop follow, stay behind
trade: shop, store, buy, sell, trade, ware, goods, open .. shop, open .. store, business, for sale, what you have
price: price, discount, cheaper, cheap, better price, special price, bargain
identify: identify, unidentified, unknown item, tell .. what they are, recognize item
heal: heal, restore, cure, restore .. health, patch up, wounds, full health, healthy again, healthy, hit points back, take care of my wounds, regenerate
raise: raise, resurrect, bring back to life, bring .. back to life, live again, lives again, alive again, revive, raise dead, raise the dead, brought back
give: give, hand, hand over, get, receive, reward, present, grant, gift, award, gain, earn, offer, hands me, pay me, pay us, pay the player, pay the party, pay the hero, pay the group, pay everybody, pay out
take: take, take away, take .. away, remove, lose, collect from, confiscate, away from
pay: pay, cost, fee, charge, spend, toll, hand .. gold to him, want .. from me, demand, want .. gold, takes .. gold from
afford: afford, lot of gold, lots of gold, much gold, plenty of gold, lot of money, is rich, am rich, are rich, rich player, rich people, rich hero, rich man, wealthy, enough gold, enough money, has .. gold, have .. gold, rich enough, can pay, can he pay, has so much gold
cantpay: no money, no gold, not enough gold, not enough money, too little gold, too little money, too poor, is poor, am poor, are poor, poor player, poor people, poor hero, can't pay, cannot pay, can not pay, can't afford, cannot afford, penniless, without money, without gold, not have .. gold, not have .. money, hasn't .. gold, hasn't .. money, haven't .. gold, haven't .. money
rest: rest, sleep, bed, wake up rested, wake up in the morning, wake up healthy, inn room, stay the night, stay for the night, nap, overnight, camp, room for the night, room for a night
respawn: respawn, come back after death, after dying, after death, wake up in the temple, back from the dead, reborn, player dies, player died, dies and
die: die, death, killed, kill, dead, slain, perish, defeated, gets killed
level: level up, gain a level, get a level, a new level, levels up, higher level, gets a level, levelup, level my, level the, leveling
sneak: sneak, stealth, stealthy, creep, hide, hiding, hide in shadows, go into stealth, tiptoe
carry: carry, inventory, equipment, belongings, wear and carry, what .. has with, what is in his bag, backpack, bag, what .. wears, what .. wear, change what .. wear, pockets, pocket
greet: greet, greeting, say hello, call .. hello, shout .. hello, wave hello, hello and, say hi, good day < gesture
farewell: goodbye, farewell, say bye < gesture
split: split, divide, falls apart into
dispel: dispel, breach, strip .. magic, remove .. magic, all magic off, magic off
gesture: gesture, wave, bow, greet, salute, nod, gesticulate, small movement, fidget, seem alive, look alive, more alive, less stiff, lively, move a bit, move a little, move their arms, stiff, body language
cheer: cheer, joy, jubilate, triumph, victory, rejoice, happy
laugh: laugh, giggle, chuckle
taunt: taunt, mock, provoke, tease, insult
dance: dance
shout: shout, yell, cry, scream, voice, call out
shoot: shoot, shot, practice, practise, target practice, fire arrows, archery, launch, fly out, fly out of, come out of the wall
drop: drop, leave behind, fall out, leaves .. behind, yields
descend: fall from, drop from, drop down, let itself down, let themselves down, come down from, ceiling, from above, jump down, from the roof, down from
break: break, smash, destroy, shatter, bash, wreck, smashed, broken
explode: explode, blow up, burst, explosion, detonate, blast
decay: decay, rot, fade away, crumble, dissolve, turns to dust, vanishes after
stink: stink, stench, smell, stinks, stinking
drunk: drunk, beer, ale, wine, alcohol, booze, tipsy, mead, spirits, brandy, whiskey, drunken, drunkard, stumble, stagger
drink: drink, sip, drinks
ride: ride, rider, riders, riding, mount, horseback, mounted, get on .. horse, saddle, horse menu
dismount: dismount, get off .. horse, off their horse, off the horse, off his horse, get down from .. horse, leave .. horse, no horses, horses are not allowed, without horse, horses stay outside, not .. horse
swing: hammer, forge, anvil, work at the anvil, hammers
serve: serve, wait on, waits on, brings drinks, bring .. drink, bring .. ale, bring .. beer, takes orders, take .. order
chase: chase, run after, pursue, come after
playtag: tag you're it, play tag, playing tag, play catch, play with each other, children play, kids play, game of tag, catch each other
clean: clean, wipe, sweep, scrub, tidy
reading: read a book, reads a book, reading a book, study books, reads books, browse
chatter: chatter, gossip, chat, chat with each other, talk to each other, talk with each other, talk among, small talk, talk together, bit and talk, talk a little
shift: alignment, morale, morally, karma, shift, more evil, more good, more lawful, more chaotic, more neutral, point, step towards, step toward, move towards
allow: allow, permit, may become, unlock class, qualify, let .. become, can become, prestige class
cast: cast, spell, magic on, buff, enchant, casts
ambush: ambush, wave of, in wave, surprise, waylay, lie in wait, come upon, fall upon
meet: meet, met, introduce, know me, get to know, first meeting, recognize me, seen before, first time greeting, met before
summonhelp: call for help, reinforcement, calls his friends, alarm, raise the alarm, call for backup
steal: steal, thief takes, theft, stolen, pickpocket, rob, take .. without asking, stealing
fake: pretend, fake, false
knock: knock, knocked
rain: rain, weather, snow, storm, thunderstorm, hail, fog, mist, windy
music: music, song, tune, melody, theme music, play .. music, soundtrack, bard song, soundset
sound: sound, noise, play a sound, creak, sound effect, rings, ring the bell, bell
fade: fade, black screen, screen, cutscene, cut scene, camera, screen goes, fade out
time: midnight, the time, set the time, noon, time of day, change the time, set the clock
clockstrike: chime, clock strikes, strikes the hour, strikes twelve, bell strikes
map: map, explore the map, reveal the map, whole map, minimap
password: password, passphrase, magic word, right word, code word, secret word
riddle: riddle, puzzle, question and answer, check the answer, right answer, quiz, combination, right order
lift: lift, elevator, platform, raise the platform
collapse: collapse, cave in, bridge falls, bridge breaks, breaks down, crash down, falls apart
quake: quake, earthquake, shake, tremble, ground shakes, rumble
kick: kick, ban, boot out, throw out of the game, cheat, cheater, ban list
save: save, export, backup, store in the database, database, persistent, server restart, after a restart, reset of the server, remembered after, permanently, storage
cook: cook, meal, dish, fry, roast, bake, brew, eat, food, hungry, hunger, thirst, thirsty, feed
tree: tree, chop, log, lumber, trees
sail: sail, ship, boat, ferry, voyage, sea, wagon, carriage
fish: fish, fishing, fishing rod
count: count, counter, how many, number of, score, tally, statistics, collected
bank: bank, deposit, account, withdraw, interest, vault for gold
jail: jail, prison, arrest, cell, imprison, lock up the player, arrested
refill: refill, fill .. again, filled again, new loot, restock, respawn the loot, respawning loot, loot respawn, replenish, new treasure, loot that comes back
monsterrespawn: monsters come back, monsters respawn, creatures respawn, respawning monsters, respawn monsters, enemies respawn, new enemies, monsters again
vote: vote, election, poll
timed: after an hour, after a minute, after a while, after some time, again after, after ten, after five, after two, after three, seconds later, minutes later, hours later, later, every hour, every minute, every ten, every day, every few, each day, each hour, daily, hourly, timer, countdown, by itself, by themselves, automatically, auto, on its own, delayed, after 5, after 10, after 30, after 20, after 60, within, seconds
sellhouse: house for sale, buy a house, sell .. house, own house, rent, rent a house, estate, property
craft: craft, crafting, crafting material, material, component, parts, ingredient, for crafting
build: build, construct
enchantitem: enchant my, upgrade, improve my, add a property, repair, make my .. better, sharpen
paint: paint, dye, change .. color, color, colour
namechange: rename, change .. name, random name, new name
tagscript: tag based, item's tag, tag of the item, name of the item, named like the item, script of the item, unique power, item script, own script, tag based item
swim: swim, dive, drown, underwater, water level
fly: fly, flying, wings, wing
climb: climb up, rope, climb over, cliff, climb the
dig: dig, bury, shovel, mine ore, mining, ore, pickaxe
gamble: gamble, gambling, dice, bet, cards, casino, roulette, lottery, race, horse race
stun: stun, paralyze, paralyse, knock down, knockdown, petrify, turn to stone
size: grow, shrink, bigger, larger, smaller, giant size, make .. bigger, make .. smaller
mountobj: push, pull the block, slide, shove, rotate
trapset: set a trap, disarm, disarm trap, defuse
guild: guild, rank, member of, reputation, fame, faction, my standing, his standing, good standing, bad standing
quest: quest, journal, journal entry, mission, task, quest entry
immortal: immortal, plot character, plot npc, plot flag, plot creature, plot figure, can't be killed, cannot be killed, invulnerable, unkillable, invincible, plot person, nobody can kill
dmtool: dm, dungeon master, wand of, dm wand
duel: duel, arena, pvp, tournament, player against player, capture the flag, fight each other
forbid: forbid, forbidden, not allowed, no resting, no rest, no magic, no spells, no fighting, nobody may, prohibit, prevent, can't enter, may not enter, only players of level, only level
sword_talks: talking sword, talking weapon, sword that talks, sword speaks, intelligent weapon, intelligent sword, talking item
petcare: pet, feed my, tame, taming
hear: overhear, eavesdrop
"""

DANGERS = """
burn: burn, fire, flame, scorch, blaze, singe, in flames, campfire, bonfire, hearth, burning
poison: poison, poisonous, venom, toxic, poisoned
gas: gas, fume, vapor, vapour, cloud of
freeze: freeze, frost, cold, ice, icy, frozen, chill
shock: lightning strikes, struck by lightning, electric, electricity, lightning, shock, electrocute, spark, zap
acid: acid, corrosive, corrode, acidic
spike: spike, impale, pierce
holy: holy, sacred, blessed, divine power
negative: negative, negative energy, deathly, unholy
sonic: sonic, sound wave, noise trap
tangle: tangle, entangle, sticky, glue, stuck, web trap
fireball: fireball
lightningbolt: lightning bolt
sleepspell: sleep spell, sleep trap, puts .. to sleep, fall asleep
webspell: web, spider web, cobweb
stinkcloud: stinking cloud
missile: magic missile
holdspell: hold person, held in place
wallfire: wall of fire
"""

THINGS = """
chair: chair, bench, stool, throne, pew, armchair, sofa, couch
candle: candle, candelabra, candlestick < lamp
lamp: lamp, lantern, brazier, light source, lights, streetlight, streetlamp, chandelier, street lamp
torch: torch < lamp
lever: lever, handle, wheel, crank, button
statue: statue, sculpture, golem statue, stone figure
sign: sign, plaque, inscription, notice board, billboard, signpost, tombstone, gravestone, board
trapdoor: trapdoor, hatch, manhole, cellar door, floor hatch < door
door: door, gate, doorway, portcullis, entrance
portal: portal, gateway, magic circle, teleporter, stargate, magic gate
ladder: ladder, stairs, stair, steps down
passage: transition, passage, next area, area transition, zone line, into the next area, border, exit, next map, other map, another area, another map
wall: wall
chest: chest, box, crate, barrel, sack, urn, container, bag, pot, basket, coffer, trunk, cupboard, wardrobe, cabinet, drawer, desk, jar, vase, purse, pouch, treasure chest, strongbox, safe, quiver
shelf: bookshelf, bookcase, book shelf, shelf, library shelf, shelves
rack: rack, weapon rack, armory, weapon stand, armor stand, armour stand
altar: altar, shrine
carpet: carpet, rug
coffin: coffin, sarcophagus, tomb, casket, crypt, grave
bones: bone, skull, pile of bones, bone pile
fountain: fountain, well, pool
table: table, counter
anvil: anvil, smithy
garbage: garbage, rubbish, trash, waste, filth, dirt, rubbish heap
target: target, archery target, bullseye, dummy, training dummy, shooting range, range
loot: loot, treasure, special treasure, contain, contents, full of, filled with, fill .. with, inside, reward inside, valuables, content, lies in, lie in, something in, stash, hoard, lootable, good stuff, goodies, something good
potion: potion, elixir, flask
scroll: scroll, spell scroll
book: book, tome, manual
gold: gold, money, coin, gp, gold piece, cash
gem: gem, jewel, jewelry, jewellery, ring, amulet, necklace, diamond
wand: wand, staff, rod
weapon: weapon, sword, axe, mace, dagger, blade, halberd, spear, club
ranged: bow, crossbow, sling, bullet, ammunition, ammo, throwing, ranged, longbow
arrow: arrow < ranged
bolt: bolt < ranged
dart: dart < ranged
throwingstar: shuriken, throwing star < ranged
armor: plate armor, plate mail, full plate, half plate, armor, armour, shield, helmet, mail, plate mail, breastplate, chainmail
cloth: cloak, robe, boots, gloves, cloth, clothes, clothing, dress, belt, hat, garment, outfit
key: key
letter: letter, note, document, parchment
item: item, object, thing from, artifact, relic, trinket, package
xp: experience, xp, exp, ep, experience point
health: health, hit point, hp, hitpoint, life points, injury
corpse: corpse, dead body, body, cadaver, remains, carcass, dead man, dead woman, dead bodies, fallen soldier, fallen hero
trap: trap, pressure plate, plate, tripwire, trapped, steps on the plate, tile
floor: floor, ground
fireplace: campfire, camp fire, fireplace, bonfire, fire place
mirror: mirror
bridge: bridge
picture: picture, painting
horse: horse, pony, steed, stallion
"""

BEINGS = """
undead: undead < monster
ghost: ghost, wraith, spectre, specter, shadow, allip, spirit < undead
ghoul: ghoul, ghast < undead
wight: wight < undead
lich: lich < undead
bodak: bodak < undead
skeleton: skeleton, skeletal < undead
zombie: zombie < undead
mummy: mummy < undead
vampire: vampire < undead
werewolf: werewolf, lycanthrope, werecat, wererat, werebeast, were < monster
gargoyle: gargoyle < monster
caryatid: caryatid < statue
beetle: beetle, bug < monster
spider: spider < monster
dragon: dragon, wyvern < monster
goblin: goblin, orc, kobold, ogre, troll, giant, bugbear < monster
golem: golem, construct < monster
slaad: slaad, aberration < monster
elemental: elemental < monster
monster: monster, creature, beast, foe, enemy, demon, devil
guard: guard, guardsman, guardsmen, watchman, soldier, sentry, city watch, militia, knight, the watch, warrior
archer: archer, bowman, marksman
merchant: merchant, trader, shopkeeper, vendor, salesman, seller, peddler, storekeeper
priest: priest, healer, monk of the temple, priestess, cleric of, cleric in
commoner: commoner, peasant, villager, townsfolk, townspeople, citizen, farmer, folk, crowd, passerby, inhabitants, resident, bystander
child: child, kid, boy, girl
barmaid: barmaid, waitress, waiter, bartender, wench, serving girl, maid
innkeeper: innkeeper, barkeeper, landlord, host, tavern keeper
smith: smith, blacksmith, weaponsmith
patron: patron, guest, customer, drinker, tavern guest
dog: dog, hound, puppy
rat: rat, mouse, vermin
chicken: chicken, hen, rooster
bat: bat
ooze: ooze, jelly, slime, gelatinous, pudding < monster
animal: animal, deer, cow, sheep, wolf, bear, boar, cat, bird, badger, herbivore, game animal < monster
bandit: bandit, robber, brigand, thug, highwayman, crook, raider, pirate, outlaw, gang
prisoner: prisoner, captive, hostage, slave
henchman: henchman, companion, henchmen, follower, hireling, sidekick, ally, party member, mercenary, associate
familiar: familiar, animal companion
mage: wizard, mage, magician, sorceress, arcane, spellcaster, spell caster, warlock, magic user, caster
boss: boss, chief, chieftain, leader of, end boss, final enemy, king of
faction: gang, whole gang, his friends, his whole faction, his people, everyone of them, whole group of, all of them, the others, his men, comrades, buddies, his mates, his pals, accomplices, all bandits, all of his, everyone in his, whole camp
party: party, group, companions, whole party, all players, everyone in the party, everybody in the party, all of us, my friends, friends, whole group
player: player, hero, heroes, pc, adventurer, i, me, my, us, we, somebody, someone, anybody, whoever, you, anyone, who, everyone, intruder, trespasser, visitor
npc: npc, npcs, speaker, non player
"""

CLASSES = """
barbarian: barbarian
bard: bard, minstrel
cleric: cleric
druid: druid
fighter: fighter, warrior, melee fighter
monk: monk
paladin: paladin
ranger: ranger
rogue: rogue, thief
sorcerer: sorcerer
wizard: wizard, mage
assassin: assassin
blackguard: blackguard, black guard
arcanearcher: arcane archer
harper: harper, harper scout
shadowdancer: shadowdancer, shadow dancer
dragondisciple: dragon disciple, red dragon disciple
palemaster: pale master, palemaster
shifter: shifter
weaponmaster: weapon master, weaponmaster
championtorm: champion of torm, divine champion
dwarvendefender: dwarven defender
elf: elf, elven
dwarf: dwarf, dwarven
human: human, humanity
halfling: halfling, hobbit
gnome: gnome
halforc: half orc, halforc
halfelf: half elf, halfelf
druidic: nature, friend of nature
sinister: shady, scoundrel, underworld
female: woman, female, lady, girl, she
male: man, male, gentleman, guys, boy
"""

QUALITIES = """
hidden: hidden, secret, invisible, concealed, camouflaged, covered, secrt
once: once, one time, only one time, single time, first time, just once, never again, not again, only at the first, never seen before, never met, first meeting
night: night, at night, by night, nighttime, evening, sunset, dusk, nightfall, dark
day: by day, day, daytime, daylight, during the day, in the morning, morning, sunrise, dawn
nearest: nearest, next to, closest, near
near: come near, comes near, walks up to, come close, comes close, approach, gets close, get close, close to, nearby, comes by, passes by, walk by, go past, walk past, is close, draws near
nobody: nobody
rich: rich, valuable, precious, great, best, epic, legendary, high level, powerful, magnificent, much treasure, lots of, a lot of treasure
unique: unique, one of a kind < rich
fair: medium, medium difficulty, average, moderate, middle, ordinary
poor: poor, cheap stuff, junk, low, small treasure, meager, few, low level
easy: easy, simple check, low difficulty, easily, not difficult, weak, harmless, minor, mild, not too strong, not to strong, not so strong, not very strong, not strong, not too hard, not to hard, for beginners, low damage, little damage
hard: hard, difficult, high difficulty, tough, strong, deadly, hurts a lot, hurts much, hurts badly, lot of damage, much damage, high damage, heavy damage, dangerous
weak: weak, minor, light trap
good: good, kind, noble, good hearted, benevolent, virtuous, good aligned
evil: evil, wicked, bad, vile, cruel
lawful: lawful, law abiding, law, honest, orderly
chaotic: chaotic, chaos, anarchic, unruly
neutral: neutral
itsname: player name, his name, her name, my name, their name, your name, the name of, what .. name, by name
mind: intelligence, int
stupid: stupid, dumb, dull, low intelligence, low int, int is below, int below, int under, intelligence below, intelligence under, int less, simple minded, idiot, moron, dim, half wit
clever: clever, smart, intelligent, bright, wise man, genius, educated, high intelligence, high int
wise: wise, wisdom
charming: charming, charisma, charismatic, pretty, attractive, handsome, beautiful
ugly: ugly, repulsive, low charisma, unattractive
strength: strength, strong character, muscle, str
persuade: persuade, persuasion, convince, talk .. into, sweet talk
bluff: bluff, lie to, deceive, trick
intimidate: intimidate, threaten, scare, frighten, intimidation, menace, threat, bully
appraise: appraise, haggle, appraisal
lore: lore, knowledge, know about
hideskill: hide skill, hide check
listenskill: listen, hear, listen check
movesilent: move silently
openlock: open lock, lockpick
disable: disable trap
spotskill: spot check, spot skill
searchskill: search check, search skill
healskill: heal skill, heal check, healing skill
performskill: perform, performance, perform check
spellcraft: spellcraft
disciplin: discipline, concentration, parry
check: check, roll, skill check, dice roll, test, skill
naked: naked, undressed, nude, no clothes, no armor, without clothes, without armor, nothing on, unclothed, wears nothing, no armour
armed: armed, weapon in hand, weapon drawn, drawn weapon, holds a weapon, with a weapon in his hand
uniform: uniform, disguise, disguised, livery
combat: combat, in combat, during the fight, in battle, during a fight, in a fight, during combat, while fighting, fight starts, battle, after the fight
aftertalk: after the talk, conversation is over, after talking, after the conversation, at the end of the talk, at the end of the dialog, end of the conversation, talk is over, when we have talked, after our talk, conversation ends, when the talk ends, dialog ends, after the dialog
start: from the start, at the start, from the moment, the moment he appears, when he spawns, already, from the beginning, always, on spawn, when .. come in, at the beginning, area loads, when the area is loaded
samerace: own race, same race, his own kind, own people, like him, same people
sameclass: same class, own class, his own class, own profession
otherrace: other race, other races, foreigner, different race, stranger, another race
fitlevel: suit, suitable for, suited, fit the level, fits the level, level of, suitable, appropriate, to the level, fitting, matches the level, right for the level, suits the level, depends on the level, scaled, character level, scale with, scales with
fitclass: fits the class, fit the class, class of whoever, for his class, suits the class, matches the class, class can use, useful for the class, right for the class, for the class, usable by, he can use
comeback: come back, return, back again, later back
wound: wounded, hurt, injured, badly hurt, almost dead, half dead, low health, few hit points, lost half, lost .. health, badly wounded, nearly dead, weakened, bleeding
half: half of his, half of my, half of the, half his, lost half, half health
quarter: a quarter, quarter of, one quarter
sick: sick, ill, disease, diseased, illness, plague
blindq: blind, blinded, blindness
little: little, bit, slightly, small, tiny, somewhat, a bit, small step
much: strongly, very much, a lot, strong shift, greatly, massively, very good deed, very evil deed, very bad deed
many: whole area, all lights, all lamps, all doors, everywhere, whole town, whole map
"""

PLACES = """
tavern: tavern, inn, pub, bar
temple: temple, church, chapel
town: town, city, village, street, market, yard, square, harbor, castle, fort, camp
cellar: cellar, basement, dungeon, cave, mine, crypt room, downstairs, underground
corridor: corridor, hall, hallway, room, chamber, house, building, tower, floor above
side: left and right, left or right, left and the right, left side, right side, on the left, on the right, to the left, to the right
forest: forest, field, meadow, road, desert, mountain, woods
"""

# How it begins, or where in a talk it stands. gamesearch.py knows which place of a script each of them is
MOMENTS = """
onuse: use, usable, use it, click, touch, press, clicking, clicked, interact, right click, when used, activate it, when somebody pulls it
onenter: step, steps here, step on, enter, come in, walk in, walk into, comes in, walk over, tread, set foot, stands in, stand in, whoever stands, walk through, enters the area, comes here, arrives here, comes to, walks onto
onexit: when .. leaves, whoever leaves, on exit, when .. go out, on leaving
onopen: when opened, anyone opens, is opened, when i open, opens it, when somebody opens, whoever opens, open the chest, opened, on open
ondeath: when it dies, when he dies, when she dies, is dead, is killed, when killed, on death, he is dead, is destroyed, is smashed, when destroyed, when .. smashed, gets destroyed, dies, they die, after he dies, body stays
onattack: when attacked, is attacked, gets attacked, when hit, on damage, when damaged, when .. attack him, when .. hit, takes damage
onspell: spell is cast at, when a spell, hit by a spell
onsee: when he sees, sees an enemy, sees a player, on perception, notices me, sees me, enemy gets close, spots an enemy
onrest: when they rest, when .. rest, while .. rest, when resting, while it rests, while resting, when the party rests, when a player rests, on rest, player rests, they rest, party rests
intalk: talk, conversation, dialog, in the talk, hear .. line, hear .. text, line, answer, choice, option, reply, npc says, when talking, choose that
ask: only if, only when, true when, true if, line appears when, line appears if, line shows when, line shows if, line comes when, line comes if, only for, only to, if the player, if i have, if he has, if she has, is the player, does he have, does the player, has the player, only a, only an, only the, only says, only talk, another line, another text, different text, special line, special text, condition, depends on, line for, say .. once, tell .. once, only my, only his, only people, only clever, only very, only women, only men, whether, a line for, a line only, line is only, text for, if my, other text, can choose, appears only, visible only, shown only, shows only, get another, gets another, when the player is, if i am, if he is, if she is, that i am, if the, only visible, only lawful, only evil, only good, only elves, only dwarves, just for, just to, checks if, check if, checks whether, when the player wear, if he can, if i can, if the pc
always: all the time, each round, every round, constantly, again and again, permanent, heartbeat, every six seconds, continuously, as long as, now and then, from time to time
onload: when the module starts, module start, when the game starts, module loads, on module load
onjoin: when a player logs in, player joins, logs in, enters the module, enters the game, joins the game, login, new player, connects
onacquire: picks up, pick up, picked up, acquires, when i get the item, gets the item
onactivate: item is used, use the item, uses the item, use of the item, uses his item, activates the item, item's power, item activated, activating the item, use an item, using an item, using the item
onequip: equips, puts on, put on, wears it, wields it, equipped, takes in hand
"""

# These say nothing about what a script does
FILLER = frozenset("""a an the this that these those there here it its he him his she her hers they them their theirs is are was were be been being am do does did done have has had can could will would shall should may might must
to of in on at by for from with without within into onto out off up down over under between through about against along across behind before after during until till while as if when where how what which whose whom why because so than
then and or but nor not no yes too also just only even still yet ever never always very really quite rather more most less least much many few some any each every all both either neither one ones own same such other others another else
please want wants wanted like likes need needs wish wishes make makes made let lets put puts set sets keep keeps try tries go goes going gone went come comes came coming get gets got give i i'd i'm me my mine we us our you your
script scripts game nwn neverwinter nights aurora toolset module mod npc npcs way thing things something anything everything nothing nice cool good-looking kind sort piece bit lot around away back again now soon once-upon
old young big small large little long short tall new red blue green black white brown grey gray golden silver stone wooden wood iron steel metal dark bright ancient mysterious strange magic magical simple own real
two three four five six seven eight nine ten first second third last next few several dozen hundred
somewhere everywhere anywhere there's it's that's what's isn't doesn't don't can't won't didn't who's he's she's gets getting having using used use such whole half part side left right middle front end top bottom
moment short while time times day today tomorrow yesterday always sometimes often usually suddenly quickly slowly immediately at once directly exactly simply maybe perhaps finally actually
able start starts begin begins stop stops happen happens work works look looks looking see sees seen show shows know knows known think say-so called call named name default usual typical special certain
north south east west inside outside left behind shouldn't couldn't wouldn't aren't weren't hasn't haven't hadn't pls plz homemade effect effects stuff object objects tag beside opposite nearby someone's player's players' him himself herself itself themselves myself yourself ourselves shows shown says said does doing did ok okay hey hi hello thanks wen wich ur gonna wanna cuz cause becuz dont doesnt cant wont isnt im ive unless post posts far roof""".split())


class Idea(NamedTuple):
    name: str
    weight: float
    over: str  # what it is a kind of


ODD = {"painting": "picture", "paintings": "picture", "sat": "sit", "ran": "run", "went": "go", "goes": "go", "gone": "go", "came": "come", "gave": "give", "given": "give", "took": "take", "taken": "take", "fell": "fall", "fallen": "fall", "stood": "stand", "woke": "wake",
       "woken": "wake", "broke": "break", "broken": "break", "stole": "steal", "stolen": "steal", "threw": "throw", "drew": "draw", "spoke": "speak", "told": "tell", "said": "say", "says": "say", "got": "get", "paid": "pay", "sold": "sell",
       "bought": "buy", "lay": "lie", "lying": "lie", "dying": "die", "died": "die", "burnt": "burn", "shot": "shoot", "hid": "hide", "rose": "rise", "began": "begin", "left": "leave", "led": "lead", "wore": "wear", "worn": "wear",
       "drank": "drink", "sent": "send", "brought": "bring", "held": "hold", "met": "meet", "thieves": "thief", "wolves": "wolf", "elves": "elf", "dwarves": "dwarf", "women": "woman", "men": "man", "children": "child", "knives": "knife",
       "ridden": "ride", "rode": "ride", "dialogue": "dialog", "colour": "color", "colours": "color", "armour": "armor", "centre": "center", "used": "use", "using": "use", "became": "become", "swung": "swing", "blew": "blow",
       "blown": "blow", "bodies": "body", "enemies": "enemy", "lost": "lose", "found": "find", "heard": "hear", "saw": "see", "seen": "see", "knew": "know", "known": "know", "ate": "eat", "eaten": "eat", "fought": "fight", "slept": "sleep",
       "dead": "dead", "werewolves": "werewolf", "sees": "see", "does": "do", "mice": "mouse", "tied": "tie", "added": "add", "eggs": "egg", "gets": "get", "lets": "let", "puts": "put", "sets": "set", "hits": "hit", "cuts": "cut", "wolf": "wolf", "ashes": "ash", "practise": "practice"}
KEEP = frozenset("goods string spring evening morning ceiling building clothing during king sibling pudding wedding bed red shed seed weed need speed bleed feed greed breed treasured naked wicked sacred hundred undead dungeon stairs always".split())


@functools.lru_cache(40000)
def base(word):
    """The word without its endings: opens, opened, opening -> open. The same is done with the words of the tables, so only what is equal has to be equal"""
    word = word.replace("’", "'").removesuffix("'s").removesuffix("'")
    if word in ODD:
        word = ODD[word]
    elif word not in KEEP:
        for end in ("ing", "ed", "es", "s"):
            if word.endswith(end) and len(word) - len(end) >= 3 and not (end == "s" and word.endswith(("ss", "us", "is"))):
                word = word[:-len(end)]
                if end in ("ing", "ed") and len(word) > 3 and word[-1] == word[-2] and word[-1] not in "ls":
                    word = word[:-1]
                break
    if len(word) > 2 and word[-1] == "y" and word[-2] not in "aeiou":
        return word[:-1] + "i"
    return word[:-1] if len(word) > 3 and word.endswith("e") else word


def _table():
    ideas, single, phrases = {}, {}, {}
    for text, weight in ((MOMENTS, 1.0), (PLACES, 0.6), (QUALITIES, 1.6), (CLASSES, 2.4), (BEINGS, 1.6), (THINGS, 2.0), (DANGERS, 2.0), (DEEDS, 3.0)):
        for line in text.strip().splitlines():
            name, _, words = line.partition(":")
            words, _, above = words.partition(" < ")
            ideas[name] = Idea(name, 0.2 if name == "player" else weight, above.strip())
            for word in (part.strip() for part in words.split(",")):
                parts = [part if part == ".." else base(part) for part in re.findall(r"\.\.|[a-z]+(?:'[a-z]+)?|\d+", word)]
                if len(parts) == 1:
                    if name not in single.setdefault(parts[0], []):
                        single[parts[0]].append(name)
                else:
                    phrases.setdefault(parts[0], {}).setdefault(tuple(parts[1:]), []).append(name)
    return ideas, single, {first: sorted(rest.items(), key=lambda one: (-len(one[0]), one)) for first, rest in phrases.items()}


IDEAS, SINGLE, PHRASES = _table()
IDLE = frozenset(map(base, FILLER)) | {base(word) for word in """turn lie stand wear hold bring run fall throw draw tell ask answer know find meet hang belong contain sort order part point piece shape wait stay live born hear speak call
    although though decoration decorative difficulty character deed toward towards menu people everybody somebody anyone person persons folks figure figures role roles place places area areas region spot location module server world story chapter scene event events moment
    random randomly fill after before once again back away along together alone apart instead later soon early late now then here there away afterwards meanwhile immediately sudden suddenly change choose scale above
    want would like please help could able possible need must allow possible try grandfather grandmother father mother brother sister son daughter uncle aunt friend npc""".split()}
LONG = sorted(word for word in SINGLE if len(word) > 3)
# Words that look like a mistyped one and are none: water is no waiter, a flower no follower, and what crashes is no cash
REAL = frozenset(map(base, """armrest attackers blank beard belly brighter crash clash chasm chart collector common comparison constant context country custom drawn deadlier donor electron element eleven exist fraction family flower forty friendly
    grain granite growl halfway heart hoarse interface internet joints monastery optional overhead plants position preset properly quality ready readme reset stack sculpt shell sharper shiny sickle single swing solid status steep stick stronger thirty
    treat trough thread treasury timber timbered water waist weight const coast previous continue""".split()))
BARE = frozenset("not were stand stands stood".split())  # they sound like "note", "were-creature" and "standing", and say nothing
OF = frozenset("kind part point bit".split())  # some kind of, a part of


TWISTED = frozenset("".join(sorted(word)) for word in FILLER if len(word) > 2)  # agian, wiht, teh: letters in the wrong order


@functools.lru_cache(4000)
def likely(word):
    """A mistyped word -> the one that was meant, or None. One letter more or less is seen in a word of five; another letter instead only in longer ones: "stuff" is no staff"""
    if len(word) < 5 or word in REAL:
        return None
    near = difflib.get_close_matches(word, [one for one in LONG if abs(len(one) - len(word)) < 3 and one[0] == word[0]], 1, 0.84)
    return near[0] if near else None


class Said(NamedTuple):
    """A sentence. One word may mean several ideas: any of them will do"""
    groups: tuple     # ((ideas, only says where), ...)
    numbers: tuple    # those that count something: 100 gold
    lost: tuple       # words nobody here knows


WORDS = re.compile(r"[a-z]+(?:['’][a-z]+)?|\d+")
NAMES = re.compile(r"\b\w*_\w*\b")  # X2_LAST_PROPERTY is a name, and has nothing to do with property
FIGURES = {"hundred": 100, "thousand": 1000, "fifty": 50, "twenty": 20}
WHERE = frozenset("under behind near beside at from above in on inside out below by next around over".split())
GIFTS = frozenset("gold xp item weapon armor cloth key letter potion scroll book gem wand ranged arrow bolt loot health unique".split())
LOOT = GIFTS - {"xp", "key", "letter", "health"}
FOUND = {"find", "finds", "found"}
FREE = {"shift", "ask"}  # "more evil" is a shift, and evil; "only dwarves" a question, and dwarves
ABLE = frozenset("wise clever charming strength stupid ugly mind".split())  # what a talk asks for
ONLY = frozenset("only just reserved solely".split())
STATE = re.compile(r"^\s*(?:(?:only|if|when)\s+)*(?:the |my |this )?(?:player|hero|character|speaker|pc|npc|he|she|i|you)\b(?: is| are| am| has| have| had|'s|'m|'re|'ve) ", re.I)  # "the player is neutral": what a talk asks for, if nothing happens
QUESTION = re.compile(r"^\s*(?:is|has|does|do|have|are|was|did)\b", re.I)


@functools.lru_cache(6000)
def understood(text, strict=False):
    """The ideas in a sentence. strict: for our own notes, where nothing is mistyped"""
    words = WORDS.findall(NAMES.sub(" ", text).lower().replace("-", " ").replace("trap door", "trapdoor"))
    roots = [base(word) for word in words]
    groups, used, lost, numbers, got = {}, set(), [], [], set()

    def has(names, at):
        aside = words[at].endswith(("'s", "’s")) or IDEAS[names[0]].weight == 2.0 and bool(WHERE & set(words[max(0, at - 3):at]))
        key = tuple(sorted(names))
        groups[key] = groups.get(key, True) and aside
    for n, root in enumerate(roots):
        for rest, names in PHRASES.get(root, ()):
            at, places, wide = n, [n], 2
            for part in rest:
                if part == "..":
                    wide = 5
                    continue
                hit = next((k for k in range(at + 1, min(len(roots), at + wide)) if roots[k] == part), None)
                if hit is None:
                    break
                at, wide = hit, 2
                places.append(hit)
            else:
                has(names, n)
                if names[0] not in FREE:
                    used.update(places)
    for n, root in enumerate(roots):
        if root.isdigit():
            numbers.append(int(root))
        elif n in used or words[n] in BARE or words[n] in OF and words[n + 1:n + 2] == ["of"]:
            continue
        elif names := SINGLE.get(root):
            if root == "get" or root == "gain":
                got.add(n)
            else:
                has(names, n)
        elif words[n] in FIGURES:
            numbers.append(FIGURES[words[n]])
        elif words[n] not in FILLER and root not in IDLE and len(root) > 2 and "".join(sorted(words[n])) not in TWISTED:
            if not strict and (meant := likely(root)):
                has(SINGLE[meant], n)
            else:
                lost.append(root)
    if ("search",) in groups and "search" not in words and ("hidden",) not in groups and any(LOOT & set(names) for names in groups) and FOUND & set(words):  # "a shelf where you find scrolls": nobody searches
        del groups[("search",)]
        has(["loot"], 0)
    if ("dismiss",) in groups and {"not", "longer", "stop", "stops"} & set(words):  # "he does not travel with me any more": nobody follows
        groups.pop(("follow",), None)
    if got and any(GIFTS & set(names) for names in groups):  # "he gets a key" is a gift, "you get a talk" is none
        has(["give"], min(got))
    line = {"if", "when"} & set(words) and any("intalk" in names for names in groups)  # "a line if Intelligence is below 9"
    if not strict and (QUESTION.match(text) or (line or ONLY & set(words)) and any(IDEAS[name].weight == 2.4 or name in ABLE for names in groups for name in names)):  # "is he a dwarf", "only dwarves", "only with wisdom above 13"
        has(["ask"], 0)
    elif not strict and STATE.match(text) and not any(IDEAS[name].weight == 3.0 and name != "afford" for names in groups for name in names) and any(IDEAS[name].weight in (1.6, 2.4) or name == "afford" for names in groups for name in names):
        has(["ask"], 0)
    return Said(tuple((names, aside) for names, aside in groups.items()), tuple(numbers), tuple(lost))
