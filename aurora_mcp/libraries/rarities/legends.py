"""A remarkable name for a find, and its story: what one sees before it is identified, and what is known of it after that. All of it is put together from what stands here, and all of it was written for this library: nothing is taken
from a book, a game or a site. No two finds of one wish share a name. Stories, people and places are not without end: those that the module has had already come last, and only then a second time. Library "rarities"."""
import collections
import functools
import re
from typing import NamedTuple

METAL, SEWN, SMALL, ANY = "metal", "sewn", "small", ""  # what a story needs its thing to be
HARD, ARM = "hard", "arm"  # what can be notched and does not hang down, and what one fights with
# Words before a "|", and those of Tale.of: what a thing has to be ("metal", "-small", "head"), and what is claimed of it ("warm"). Two claims that deny each other or say the same twice never stand in one text
CLASHES = {frozenset(pair.split()) for pair in ("warm cold", "warm damp", "tepid warm", "tepid cold", "dirt clean", "light heavy", "sound silent", "cut whole", "found hidden", "fresh salt", "smell", "signs", "hum", "count", "lie", "snow", "summer")}


class Tale(NamedTuple):
    key: str
    of: str        # what its thing has to be, and what it claims of it
    names: tuple   # what such a thing is called
    seen: str      # what somebody sees who doesn't know it
    told: str      # what is known of it


# {thing}: "sword", {it} {its} {is} {was} {has} and {s} follow how many it is: "boots warm", "a ring warms". {maker}, {owner}: a whole name, {maker_} {owner_}: the first part of it, {place}, {town}: two places
TALES = tuple(Tale(*row) for row in (
    ("bell", "metal sound", ("The Last Bell", "arm|Vesperstroke", "Toll of {town}", "Evensong"),
     "Tapped with a fingernail, {it} ring{s} far longer than {it} should.",
     "When the great bell of {town} cracked, nobody could pay for a new one, and the bronze was sold by the pound. {maker} put some of it into {this} {thing} and swore that not an ounce was wasted. Since then {it} {has} rung by {itself} three times, each time an hour before a fire. The people of {town} still ask for {obj} back every spring."),
    ("wager", "count signs", ("Double or Nothing", "The Third Throw", "Fool's Wager", "The Laughing Stake"),
     "Somebody has kept a tally on {obj}: eleven times lost, once won.",
     "{owner} won {this} {thing} at dice from a stranger who laughed all the way to the door. Within a year {owner_} had won a ship, a vineyard and a title, and had lost all three again. The stranger came back once, asked for one more throw, and left without an answer. The dice are gone. The luck, people say, stayed where it was."),
    ("debt", "metal signs cut", ("The Unpaid Debt", "{maker_}'s Patience", "Nine Winters Owed", "The Waiting Hand"),
     "Where nobody would look, a small mark is stamped into {obj}: a hand, held open.",
     "{maker} made {this} {thing} for a lord of {place} and was never paid. There were no letters and no threats. {maker_} only stood at the gate every morning, for nine years. On the day the lord died, the heirs brought {obj} back with twice the money, and asked for forgiveness. {It} {is} said to serve badly whoever owes anything to anybody."),
    ("ferry", "smell fresh", ("The Ferryman's Fare", "The Dry Passage", "Last Crossing", "The Far Bank"),
     "{It} smell{s} of river water, however long one airs {obj}.",
     "The ferry at {place} was never late, not for floods and not for soldiers. When old {owner_} no longer came down to the landing, {this} {thing} lay on the bench of the boat, dry, in the middle of a storm. Three ferrymen have had {obj} since. None of them has drowned, and none of them has liked to talk about it."),
    ("apprentice", ANY, ("The Refused Masterpiece", "Journeyman's Pride", "Better Than Yours", "The Quiet Answer"),
     "The work is so fine that the maker's mark must be missing on purpose.",
     "{maker} was still an apprentice when {this} {thing} lay on the table of the guild of {town}. The masters looked at {obj} for a whole evening, found no fault, and refused {obj} for that very reason. {maker_} went out by the back door and never made anything again. The guild has been offering a reward for {obj} for forty years, and will not say what it wants to do with {obj}."),
    ("siege", "hard -small cut", ("The Hundredth Day", "metal|Bread and Iron", "Until Relieved", "The Onion Watch"),
     "A row of small notches runs all along {obj}, a hundred in all.",
     "{town} held out for a hundred days. {owner}, who had come only to sell onions, stood on the wall every day with {this} {thing}, and cut a notch at each sunset. When the gates were opened at last, {owner_} asked what the onions would bring now. There is an Onion Street in {town}, and a feast at which everybody eats soup."),
    ("winter", "sewn cut", ("Second Winter", "The Kindly Cold", "Hearthward", "Everybody's Mending"),
     "{It} {is} mended in many places, each time with another thread, and by another hand.",
     "In the year with two winters everybody in {place} gave a piece of their own clothes, so that somebody could walk over the pass for help. {owner} went, with {this} {thing} on, and came back with eleven sledges of grain. After that {it} {was} lent to whoever had the hardest way to go. Nobody ever kept {obj}. Until somebody did."),
    ("judge", "signs", ("The Even Hand", "Fair Hearing", "The Judge's Doubt", "Mercy at Noon"),
     "Somebody has written on {obj}: \"perhaps\". And a little below that: \"perhaps not\".",
     "{owner} was judge in {town} for thirty years and never sentenced anybody before noon. In the mornings, so it is said, the judge sat alone with {this} {thing} and asked {obj} what to do. After the last trial {owner_} hung {obj} on the door of the court and went fishing. The next judge had {obj} thrown into the well. In the morning {it} hung on the door again."),
    ("lighthouse", "found", ("Lampkeeper", "The Ninth Lantern", "Seen From Afar", "The Keeper's Hours"),
     "However dark it is, one finds {obj} at the first try.",
     "The light on the rocks off {place} burned without oil for one winter, when no boat could bring any. {owner} kept it, and never told how. Long after that somebody found {this} {thing} under the floor, wrapped in sailcloth, with a list of all the ships that came home that winter. The list has forty names. Behind the last one is written: enough."),
    ("twin", "small tepid cut", ("The Other Half", "Sister's Promise", "Two Roads", "The Elder Twin"),
     "One side of {obj} is worn quite smooth, as if something had always lain against {obj}.",
     "{maker} made {this} {thing} twice, for two sisters of {town} who would not see each other again. As long as one of them wore hers, the other knew that she was well. One night both grew cold at the same hour, a hundred leagues apart. The other one was buried. {This} one {is} still a little warm on some evenings, as if somebody had just taken {obj} off."),
    ("thief", "cut", ("Thrice Stolen", "Nobody's Property", "The Honest Thief", "Finders"),
     "One can still see where three different names were taken off {obj}, with great care each time.",
     "{owner} stole {this} {thing} from a duke, read in a letter beside {obj} whose {it} {was} before that, and brought {obj} home the same night. A week later the duke's people came, and {owner_} had to do it all over again. After the third time all sides grew tired, and {it} {was} left on a milestone on the road to {town}, with a note: please."),
    ("garden", ANY, ("The Gardener's Quarrel", "head|Nettlecrown", "The Bean Row", "Rootbound", "Green Year"),
     "A thin root has grown around {obj}, and no knife will cut it.",
     "{owner} dug {this} {thing} out of a bed of beans in {place}, cursed, and hung {obj} on the scarecrow. That year no crow came, no hail and no tax collector. The neighbors asked for {obj} next, and the village after that. In the end there was so much quarrel over {obj} that {owner_} buried {obj} again, deeper, and planted an oak on top. The oak is still there. The hole beside it is newer."),
    ("map", "signs", ("The Mapmaker's Regret", "The Wrong Turning", "North of Nowhere", "The Unwritten Road"),
     "A few fine lines run across {obj}. They might be a coast.",
     "{owner} drew the best maps between {town} and {place}, and trusted none of them. The only true one, {owner_} used to say, was on {this} {thing}, and that was a map of a place where one should not go. Two parties went. One came back and would not say a word against it, which worried people more than anything."),
    ("ghost", ANY, ("The Late Guest", "Paid in Full", "Whispering Hour", "The Kept Room"),
     "Whoever holds {obj} for a while has the feeling that somebody has just left the room.",
     "At the inn of {place} one room was always kept free. Its guest had paid for a hundred years, and had left {this} {thing} as a pledge. When the hundred years were over, the innkeeper, {owner}, found the bed slept in, the breakfast eaten and the bill settled to the penny. Only the {thing} {was} still there. Perhaps as a tip."),
    ("bridge", "metal -small cut", ("The Bridge at Dawn", "No Further", "One Stood Here", "The Narrow Way"),
     "Old dents cover {obj}, all of them on the side that faces the enemy.",
     "Four companies wanted to cross the bridge at {place}, and one person did not want them to. {owner} had {this} {thing}, a cold breakfast and a great deal to say. By the evening three companies had gone home and the fourth had stayed to listen. The stone there has {its} shape in it, and children lay flowers into it without knowing for whom."),
    ("song", "sound hum", ("The Seventh Verse", "Hush Now", "The Unsung", "Refrain"),
     "Close to the ear {it} make{s} a sound, like a tune that one almost knows.",
     "There is a song in {town} about {this} {thing}. It has six verses, and everybody knows them. {owner} wrote a seventh, sang it once, at a wedding, and the bridegroom left by the window. Since then the song stops after the sixth. {It} hum{s} the last one at times, very softly, when {it} think{s} that nobody is listening."),
    ("pilgrim", "-small signs dirt", ("Pilgrim's Rest", "The Thousandth Step", "Dust of the Road", "-feet|Barefoot Saint"),
     "Names are written all over {obj}, so small that one takes them for dirt.",
     "It is a thousand steps up to the shrine above {place}. {owner} went up every day for somebody else who could not, and wrote the name on {this} {thing}. After nine years there was no room left on {obj}, and nobody in the valley who still needed it. The shrine fell down long ago. People go up there all the same."),
    ("clock", "metal sound", ("The Stopped Hour", "Five to Midnight", "Borrowed Time", "The Clockmaker's Sleep"),
     "{It} tick{s}. One has to wait for it, but {it} do{es}.",
     "{maker} built the clock of {town}, and its last wheel was left over. A clock that runs without one of its wheels has time to give away, thought {maker_}, and made {this} {thing} from the wheel. The clock has been five minutes slow since then. Nobody minds. More than one person in {town} has needed just those five minutes."),
    ("dragon", "hard", ("Scalebreaker's Doubt", "The Missing Piece", "What the Wyrm Forgot", "Hoardbane"),
     "One spot on {obj} is darker than the rest, and no polish ever takes there.",
     "{owner} went up the mountain behind {place} to kill the dragon, and came down again with {this} {thing} and without a scratch. Asked about the fight, {owner_} said that there had been none: the old beast was tired of counting, and glad to be rid of one piece. The only condition was that somebody should use {obj}. The dragon still counts, by the way, and always comes out one short."),
    ("mirror", "small", ("The Second Glance", "Vanity's Cure", "The True Likeness", "The Kinder Eye"),
     "A face that is mirrored in {obj} looks a little friendlier than the real one.",
     "{maker} was asked for something that would make {owner} beautiful, and was honest enough to refuse. {This} {thing} came a year later, with a letter: it will not change how you look, only how you look at others. {owner_} wore {obj} to a single feast in {town}, and was never again seen without company."),
    ("soldier", "signs", ("The Old Campaigner", "Last to Leave", "Rearguard", "The Sergeant's Word"),
     "Where it does not show, somebody has put a number on {obj}: the third of the seventh.",
     "The seventh company marched out of {town} with ninety people and {this} {thing}. {owner} went in front with {obj} on the way there, and behind on the way home, and counted. Ninety came back. No general has ever found out how it was done, and {owner_} always gave the same answer to that: one waits for the slowest."),
    ("star", "metal light cold whole", ("Fallen Bright", "The Star in the Pond", "The Uninvited Star", "What the Night Let Go"),
     "{It} {is} far too light for {its} size, and always a little colder than the air.",
     "On a clear night something fell into the duck pond of {place} and boiled it dry. {maker} gave a cow for what lay there, worked at it for seven years with borrowed tools, and got {this} {thing} out of it. {It} {has} no rust and no scratch. On the shortest night of the year, people say, {it} {is} hard to hold: {it} want{s} to go back up."),
    ("liar", "signs light lie", ("The Honest Lie", "Straight Face", "Word of {owner_}", "Believe Me"),
     "The writing on {obj} says that {it} {is} worthless. It is very fine writing.",
     "{owner} told so many lies about {this} {thing} that in the end nobody knew what was true: that {it} had belonged to a queen, that the queen had belonged to {obj}, that {it} could swim. When {owner_} died, the heirs tried all of it out. {It} can swim. About the rest the heirs have not made up their minds."),
    ("widow", "sewn", ("The Patient Stitch", "Every Evening", "A Stitch Short", "Homecoming"),
     "The seams are sewn so close that no needle would fit between two stitches.",
     "{maker} sewed one stitch into {this} {thing} each evening that {owner} was at sea, and said that the work would be finished when the ship came home. It took twenty-six years. {It} {was} still a stitch short when somebody knocked. That last one was never made, and as long as it is missing, so they say in {place}, nobody who sets out with {obj} is lost for good."),
    ("king", "cut", ("The King's Excuse", "-head|Crownless", "A Smaller Kingdom", "The Reluctant Heir"),
     "A crest was worked into {obj} once. Somebody has turned it into a daisy.",
     "{owner} wore the crown of {place} for one afternoon. It was a mistake about a birthmark, and it was cleared up by supper, but {this} {thing} had been handed over with great ceremony and nobody dared to ask for {obj} back. {owner_} ran a bakery after that, and kept {obj} next to the flour. Two real kings have come by since to buy {obj}. Both left with bread."),
    ("well", "damp", ("The Wishing Price", "The Polite Wish", "Granted Once", "small|Coin of the Well"),
     "{It} {is} always damp, however long {it} lie{s} in the sun.",
     "The well of {town} gave everybody one wish and took something for it. {owner} wished for nothing and threw {this} {thing} in all the same, out of politeness. In the morning {it} lay on the rim. {owner_} threw {obj} in again, and so it went on for a month, until one of the two gave in. The well has granted nothing since then. It is thought to be waiting."),
    ("smith", "metal", ("Coldforged", "The Blind Smith's Last", "-blunt|Hammerless", "Seven Hundred Strokes"),
     "There is no mark of a hammer anywhere on {obj}, nor of a mold.",
     "{maker} was blind and worked at night, so as not to be disturbed by people who wanted to help. {This} {thing} took seven hundred strokes. The neighbors counted, and nobody has found the trace of a single one. {maker_} stopped each night before the end and said that something was still missing. One morning the forge was swept and empty, and {it} lay on the anvil. In {place} they say that {it} {was} not finished, only needed."),
    ("river", "fresh", ("High Water", "Sent Back", "Downstream", "Flood's Apology"),
     "Water runs off {obj} at once, as if it were in a hurry.",
     "The flood took {town} in one night, and brought one thing back: {this} {thing}, in the fork of a tree, at the height of a church tower. {It} had belonged to {owner}, who had been laughed at for building a boat. The new town stands on the hill. Once a year {it} {is} carried down to the river and shown to the water, and so far the water has looked away."),
))

# ---- people and places --------------------------------------------------------------------------------
FIRST = ("Maravel", "Odrun", "Ysmere", "Halvic", "Tesmond", "Berrin", "Corvane", "Ildra", "Pell", "Sorrel", "Jorrit", "Wenna", "Aldwin", "Brannoch", "Cindrel", "Dorthe", "Ebbe", "Fenna", "Gisbert", "Hedda", "Ivo", "Jessamy",
         "Kestrin", "Lorcan", "Mechtild", "Notker", "Orla", "Pascoe", "Quilla", "Rosmund", "Sanna", "Tobin", "Ursel", "Veit", "Wilmot", "Yestin", "Zenobie", "Anselm", "Bettrys", "Crispin", "Dietlind", "Emeric", "Frauke", "Godwin",
         "Hylda", "Isbrand", "Jutta", "Konrad", "Lisbet", "Marten", "Nella", "Oswin", "Petra", "Rainald", "Sunniva", "Thibaut", "Ulla", "Volker", "Winifred", "Yolande")
LAST = ("Wainwright", "Thistlewood", "Fernley", "Oakenshaw", "Vane", "Fairweather", "Lowmarsh", "Penhallow", "Quickstep", "Ravensworth", "Saltpan", "Tarrow", "Haycroft", "Whitlock", "Ashgrove", "Belfield", "Coldwell", "Dunmore",
        "Eastlake", "Fallowfield", "Greenhand", "Hartwick", "Inglewood", "Kettleby", "Larkspur", "Mossop", "Nuttall", "Orchard", "Pepperell", "Redfern", "Sedgewick", "Tanglewood", "the Patient", "the Younger", "One-Ear",
        "of the Mill", "the Tall", "of the Seven Sheep", "the Unhurried", "Twice-Married", "the Quiet", "of the Upper Road", "the Lefthanded", "Longacre")
PLACES = ("Harrowmoor", "Ninewells", "Tarn Lowe", "Upper Wicken", "Oldbridge", "Dunbrook", "Marrowdale", "Sallowfen", "Greystile", "Wickersea", "Cobbinsford", "Larch Hollow", "Stonebarrow", "Merrowmouth", "Quillhaven", "Low Ferry",
          "Bittern Cross", "Wetherby Fold", "Cormorant Point", "Thornmere", "Ambleton", "Copper Hythe", "Eldergate", "Foxholt", "Gallowsend", "Hazelwick", "Ironmarket", "Queensfold", "Lanternby", "Mothmarsh", "Nether Vale", "Otterbank",
          "Pilgrim's Stair", "Rookery Hill", "Saint Odo", "Tallowgate", "Umberfield", "Vinegar Hill", "Wolfsleep", "Yarrowdown", "Barley Cross", "Cuckoo Green", "Drovers End", "Eelmouth", "Fiddler's Rise", "Gorsey Bank", "Heron Weir",
          "Little Amber", "Oxlip", "Plover Sands", "Ryecombe", "Sedgeley", "Turnstone Quay", "Wren's Landing", "Pedlar's Oak", "Nine Stiles")

# ---- what it is about: names that grow from two parts, what one feels of it, and what it does in its story ------------
ROOTS = {
    "ember": ("Ember", "Cinder", "Ash", "Hearth", "Kindle"), "frost": ("Frost", "Rime", "Snow", "Winter", "Sleet"), "storm": ("Storm", "Thunder", "Squall", "Spark", "Gale"), "venom": ("Adder", "Bane", "Nettle", "Wasp", "Thorn"),
    "dawn": ("Dawn", "Morrow", "Lark", "Gleam", "Candle"), "grave": ("Grave", "Dusk", "Shroud", "Mourn", "Hollow"), "blood": ("Blood", "Heart", "Crimson", "Garnet", "Scarlet"), "stone": ("Stone", "Granite", "Cairn", "Flint", "Slate"),
    "wind": ("Wind", "Swift", "Feather", "Zephyr", "Drift"), "silence": ("Hush", "Whisper", "Moth", "Night", "Still"), "tongue": ("Silver", "Honey", "Song", "Velvet", "Lark"), "mind": ("Riddle", "Rune", "Candle", "Quill", "Lore"),
    "wild": ("Briar", "Hart", "Wolf", "Moss", "Antler"), "might": ("Giant", "Oak", "Anvil", "Bear", "Boulder"), "luck": ("Clover", "Penny", "Magpie", "Hazard", "Fortune"), "tide": ("Tide", "Brine", "Fathom", "Reef", "Salt"),
    "eye": ("Hawk", "Vigil", "Owl", "Watch", "Keen"), "oath": ("Oath", "Vow", "Banner", "Pledge", "Honor")}
ENDS = {"blade": ("fang", "song", "edge", "brand", "bite", "wake", "glint"), "blunt": ("fall", "break", "knell", "maul", "toll", "strike"), "pole": ("reach", "thorn", "pike", "branch", "spire"), "bow": ("flight", "string", "sting", "song", "draw"),
        "shield": ("wall", "ward", "guard", "gate", "stay"), "armor": ("mantle", "husk", "shell", "coat"), "head": ("crown", "brow", "helm", "crest"), "hands": ("grip", "grasp", "touch", "hold"), "feet": ("stride", "step", "tread", "path"),
        "cloak": ("fold", "shade", "veil", "cowl", "trail"), "belt": ("buckle", "clasp", "bond", "knot"), "ring": ("loop", "band", "bind", "coil"), "neck": ("bead", "heart", "tear", "charm")}
FACTS = {METAL, SEWN, SMALL, HARD, ARM, *ENDS}
FELT = {
    "ember": (("warm snow|{It} {is} warm to the touch, even in snow.", "smell|{It} smell{s} faintly of a fire that has just gone out."),
              ("warm snow|Snow has never been seen to lie on {obj}.", "warm|Put into cold water, {it} hiss{es}, and the water is good for tea.", "Whoever carries {obj} never has to ask for a light.")),
    "frost": (("cold summer|A thin rime covers {obj} each morning, also in summer.", "cold|Breath turns to mist in front of {obj}.", "{It} {has} the color of a pond in January."),
              ("cold|Milk keeps fresh for a week beside {obj}.", "cold summer|In a hot summer everybody wants to sit next to whoever has {obj}.", "Nobody who carries {obj} has ever been seen to sweat.")),
    "storm": (("The hair on one's arm stands up near {obj}.", "A blue spark jumps over when one touches {obj}."), ("sound hum|Before bad weather {it} hum{s}, and sailors have offered a ship for that alone.", "Lightning has struck {obj} twice, and both times it seemed to be on purpose.")),
    "venom": (("A green sheen lies on {obj} that does not come off.", "Flies do not settle on {obj}."), ("No dish has ever been poisoned at a table where {its} owner sat.", "Snakes turn their heads when {it} {is} carried past.")),
    "dawn": (("{It} {is} a little brighter than the light in the room allows.", "Whoever takes {obj} in hand stands up straight, without knowing why."), ("The dead do not like to look at {obj}.", "On the longest night {it} glow{s}, just enough to find the door by.")),
    "grave": (("{It} throw{s} two shadows.", "Dogs will not stay in a room with {obj}."), ("Candles burn low beside {obj}, and never go out.", "Whoever carries {obj} is greeted at graveyards, very politely.")),
    "blood": (("{It} seem{s} to have a pulse. It is slower than one's own.", "signs|A dark red line runs through {obj}, and never twice in the same place."), ("Small wounds close when {it} {is} near, and leave no scar.", "clean|Nobody has ever cleaned {obj}, and {it} {is} never dirty.")),
    "stone": (("heavy|{It} {is} heavier than {it} look{s}, and one feels safe with {obj}.", "whole hard|Nothing leaves a scratch on {obj}, not even a file.", "whole -hard|No thorn and no knife has ever made a hole in {obj}."),
              ("The house in whose cellar {it} once lay is the only one of its street that still stands.", "Whoever carries {obj} is seldom pushed aside in a crowd.")),
    "wind": (("{It} {is} never quite at rest when one lays {obj} down.", "There is a slight draft around {obj}, from nowhere."), ("Birds follow whoever carries {obj}, for a while and without a sound.", "clean|Dust has never been found on {obj}.")),
    "silence": (("silent|Dropped down a flight of stairs, {it} make{s} no sound at all.", "hidden|The eye slips off {obj}, and has to be made to go back."), ("hidden|Two owners have searched the house for {obj} a whole day, and {it} lay on the table.", "Doors that have creaked for years fall silent when {it} {is} carried through.")),
    "tongue": (("Everybody asks at once where one got {obj}.", "In company {it} {is} hard not to look at."), ("It is not easy to be rude to whoever has {obj}.", "Three marriages, a peace and a very good price for herring are owed to {obj}.")),
    "mind": (("signs|Fine signs cover {obj}, and one could swear that yesterday there was one less.", "Whoever touches {obj} remembers an old name."), ("Whoever sleeps beside {obj} wakes with the answer, though not always to the right question.", "Near {obj} books fall open at the right page.")),
    "wild": (("A fresh leaf hangs on {obj}. If one picks it off, there is another one tomorrow.", "smell|{It} smell{s} of rain on dry ground."), ("Horses calm down when they see {obj}.", "Wolves have followed {its} owner for miles, and only looked.")),
    "might": (("Whoever has held {obj} wants to lift something heavy.", "hard -small sound|{It} creak{s} slightly, like a beam under load."), ("{Its} owner once held a cart on a slope until the wheel was back on, which took an hour.", "Nobody has yet beaten {its} owner at arm wrestling, and people still try.")),
    "luck": (("A coin dropped next to {obj} lands on its edge.", "-small|Whoever trips over {obj} finds a coin on the ground."), ("Bread that falls down near {obj} never lands on the butter.", "count|{It} {has} been lost nine times and found nine times, always on the same day.")),
    "tide": (("salt|{It} taste{s} of salt, if anybody should want to know.", "sound hum|Held to the ear, {it} sound{s} like a shell."), ("Twice a day {it} grow{s} a little heavier, and every fisherman can say when.", "{It} {has} been thrown overboard twice, and {was} home before the ship both times.")),
    "eye": (("One feels looked at by {obj}.", "However one turns {obj}, the same side seems to be in front."), ("Nobody has ever taken {its} owner by surprise, not even with a birthday cake.", "lie|Whoever tells a lie in front of {obj} starts to stutter.")),
    "oath": (("signs|There was a sentence on {obj} once, and only its last words can still be read: \"and so will we\".", "{It} feel{s} like a handshake."), ("Whoever breaks their word finds {obj} gone in the morning, and seldom dares to look for {obj}.", "Oaths were sworn on {obj} for a hundred years, and only one was broken.")),
}
KNOWN = ("excalibur caliburn durandal joyeuse tizona gungnir mjolnir mjölnir stormbringer sting glamdring anduril andúril narsil orcrist frostmourne ashbringer thunderfury icingdeath twinkle blackrazor wave whelm vecna needle longclaw oathkeeper "
         "oathbringer lightbringer dawnbringer masamune muramasa dragnipur kingslayer heartseeker sulfuras doombringer shadowmourne gram balmung kusanagi aegis enserric ravager frostbite frostbrand flametongue thunderbrand thunderstrike stormbreaker "
         "dawnbreaker oathbreaker runefang rimefang bloodfang nightsong nightwing nightfall nighthold windhelm winterhold winterfell winterkeep stormhold stormreach stormgate stormwind frosthold honorhold dawnguard windwaker silverthorn silverhand stoneheart "
         "bloodguard frostfall briarheart wolfheart oakheart flintheart featherfall windsong heartsbane chillrend goldbrand").split()
KNOWN_BY_ALL = re.compile(rf"\b(?:{'|'.join(KNOWN)}|widow'?s wail)\b", re.I)
# Two parts that together are a word of every day, an insult to what it is about, or a joke that nobody meant
NOT_SO = frozenset(("squallwall squallfall hartheart featheredge nightflight nightguard bloodtrail windknot thunderclasp ashfall ashtrail beardraw bloodknot hearthold hearthelm hearthusk mothcoat owlcowl watchbuckle watchcharm "
                    "windband windfall windward windbreak heartbreak heartstring nightshade candleshade bloodpath snowfall wintercoat hushband watchband watchguard honorguard stonewall reefknot thorncrown swiftsong honeybuckle "
                    "bouldergate vowbreak pledgebreak honorbreak bannerbreak nettlethorn briarthorn briarbranch larksong owlflight hawkthorn silverband songstring silverstring").split())
SOFT = frozenset("Feather Moth Lark Clover Honey Candle Moss Owl Magpie Penny Quill Oak Velvet Zephyr Gleam Hollow Hush Whisper Still".split())  # they neither bite nor have a fang
AMISS = {"whip": ("pike", "spire"), "staff": ("pike",), "scythe": ("pike",), "trident": ("pike",), "sling": ("string",), "robe": ("shell",)}  # they share the ends of their kind, but not these


class Told(NamedTuple):
    name: str
    seen: str
    told: str
    tale: str  # its key: the module remembers it


def facts_of(thing, makes, end):
    """What a thing is, for the stories: {"metal", "hard", "arm", "blade"}"""
    soft = SEWN in makes or thing in ("sling", "whip")
    return {*makes, end} | ({HARD} if not soft else set()) | ({ARM} if end in ("blade", "blunt", "pole", "bow") else set())


def fits(marks, facts):
    """Whether a thing is all that these words ask for"""
    return all(mark[1:] not in facts if mark[0] == "-" else mark in facts for mark in marks.split() if mark.lstrip("-") in FACTS)


def claims(marks):
    return {mark for mark in marks.split() if mark.lstrip("-") not in FACTS}


def that_fit(some, facts, claimed=()):
    """Those of some sentences or names that suit a thing and don't deny what is claimed of it already, with their marks"""
    return [one for one in some if fits(marks := one.rpartition("|")[0], facts) and not any(frozenset((new, old)) in CLASHES for new in claims(marks) for old in claimed)]


def alike(name, known):
    """One letter apart at most, or only the ending is missing: "dawnbreak" of "dawnbreaker" """
    at = next((n for n, (one, other) in enumerate(zip(name, known)) if one != other), min(len(name), len(known)))
    return name[at + 1:] in (known[at:], known[at + 1:]) or name[at:] in (known[at + 1:], known[at:].removesuffix("er"))


@functools.cache
def grown(theme, end, thing=""):
    """The names of two parts for a theme and a kind of thing"""
    names = [f"{root}{tail}" for root in ROOTS[theme] for tail in ENDS[end] if tail not in AMISS.get(thing, ()) and root[-1].lower() != tail[0] and root[-2:].lower() != tail[:2] and not (root in SOFT and tail in ("fang", "bite"))]
    return tuple(name for name in names if name.lower() not in NOT_SO and not re.search(r"(\w{3,})\1", name.lower()) and not any(alike(name.lower(), known) for known in KNOWN))


def fit(words, many, **given):
    """A sentence with all that its thing is called. many: whether it is more than one, as boots are"""
    forms = {"it": "they", "its": "their", "obj": "them", "is": "are", "was": "were", "has": "have", "s": "", "es": "", "itself": "themselves", "this": "these", "do": "do"} if many else {
        "it": "it", "its": "its", "obj": "it", "is": "is", "was": "was", "has": "has", "s": "s", "es": "es", "itself": "itself", "this": "this", "do": "do"}
    forms |= {name.capitalize(): value.capitalize() for name, value in [*forms.items()]} | {f"{name}_": re.split(r"\s", value)[0] for name, value in given.items() if name in ("maker", "owner")} | given
    return re.sub(r"\{(\w+)\}", lambda hit: forms[hit[1]], words)


class Teller:
    """Finds a name and a story for one find after another. taken: names that nobody may get again. told: the stories that the module has already, by key, and before: the texts of its finds. What was used comes again only when all
    else was used as often: of stories, people, places, and what one feels of a thing"""
    def __init__(self, draw, taken=(), told=(), before=()):
        self.draw, self.names, self.words = draw, {name.lower() for name in taken}, set()
        some = "|".join(re.escape(name) for name in sorted((*FIRST, *LAST, *PLACES), key=len, reverse=True))
        self.tales, self.used = [*told], collections.Counter(name for text in before for name in {*re.findall(rf"\b(?:{some})\b", str(text))})

    def one_of(self, some):
        """One of those that were used least"""
        least = min(self.used[one] for one in some)
        self.used[one := self.draw.choice([one for one in some if self.used[one] == least])] += 1
        return one

    def tale(self, facts):
        fit_ = [tale for tale in TALES if fits(tale.of, facts)]
        least = min(map(self.tales.count, (tale.key for tale in fit_)))
        tale = self.draw.choice([one for one in fit_ if self.tales.count(one.key) == least])
        self.tales.append(tale.key)
        return tale

    def is_free(self, name):
        """Whether nothing is called so, and no other find of this wish nearly so"""
        parts = {part for part in re.findall(r"[a-z]{4,}", name.lower())}
        return name.lower() not in self.names and not parts & self.words and not KNOWN_BY_ALL.search(name)

    def keep(self, name):
        self.names.add(name.lower())
        self.words |= {part for part in re.findall(r"[a-z]{4,}", name.lower())}
        return name

    def feeling(self, some, facts, claimed):
        """(a sentence of the theme that goes with what is claimed already, or "" if none does, and what is claimed then)"""
        if not (those := that_fit(some, facts, claimed)):
            return "", claimed
        marks, _, said = self.one_of(those).rpartition("|")
        return said, claimed | claims(marks)

    def tell(self, thing, many, makes, end, theme, name="", lies=""):
        """-> Told. thing: "sword", many: whether it is more than one, makes: METAL, SEWN, SMALL, end: which of ENDS, theme: its key, name: what somebody has called it, lies: the area in which it waits"""
        facts = facts_of(thing, makes, end)
        tale = self.tale(facts)
        needs = {*re.findall(r"\{(maker|owner|place|town)", " ".join((*tale.names, tale.told)))}  # who isn't in it uses up no name
        given = {"thing": thing} | {who: f"{self.one_of(FIRST)} {self.one_of(LAST)}" for who in ("maker", "owner") if who in needs} | {where: self.one_of(PLACES) for where in ("place", "town") if where in needs}
        say = lambda words: fit(words, many, **given)
        own, grown_ = [say(one.rpartition("|")[2]) for one in that_fit(tale.names, facts)], [*grown(theme, end, thing)]
        self.draw.shuffle(own)
        self.draw.shuffle(grown_)
        some = [*own[:2], *grown_[:8], *own[2:], *grown_[8:]] if self.draw.random() < 0.6 else [*grown_[:8], *own, *grown_[8:]]
        name = self.keep(name or next((one for one in some if self.is_free(one)), None) or next(one for n in range(2, 999) for one in (f"{some[0]} the {numeral(n)}",) if one.lower() not in self.names))
        felt, claimed = self.feeling(FELT[theme][0], facts, claims(tale.of))
        does, _ = self.feeling(FELT[theme][1], facts, claimed)
        last = f"{{It}} {{was}} last seen near {lies}." if lies else ""
        end_ = " ".join(filter(None, (does, last)))
        return Told(name, say(" ".join(filter(None, (tale.seen, felt)))), say("\n\n".join(filter(None, (tale.told, end_)))), tale.key)


def numeral(n):
    """2 -> "Second": when every other name is taken"""
    return ("", "First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth", "Ninth", "Tenth")[n] if n < 11 else f"{n}th"
