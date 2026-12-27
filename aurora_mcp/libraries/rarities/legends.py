"""A remarkable name for a find, and its story: what one sees before it is identified, and what is known of it after that. All of it is put together from what stands here, and all of it was written for this library: nothing is taken
from a book, a game or a site. Each find tells another story, those that a module has already come last, and no two finds of one wish share a name, a person or a place. Library "rarities"."""
import re
from typing import NamedTuple

METAL, SEWN, SMALL, ANY = "metal", "sewn", "small", ""  # what a story needs its thing to be


class Tale(NamedTuple):
    key: str
    of: str        # METAL, SEWN, SMALL or ANY
    names: tuple   # what such a thing is called
    seen: str      # what somebody sees who doesn't know it
    told: str      # what is known of it


# {thing}: "sword", {it} {its} {is} {was} {has} and {s} follow how many it is: "boots warm", "a ring warms". {maker}, {owner}: a whole name, {maker_} {owner_}: the first part of it, {place}, {town}: two places
TALES = tuple(Tale(*row) for row in (
    ("bell", METAL, ("The Last Bell", "Vesperstroke", "Toll of {town}", "Evensong"),
     "Tapped with a fingernail, {it} ring{s} far longer than {it} should.",
     "When the great bell of {town} cracked, nobody could pay for a new one, and the bronze was sold by the pound. {maker} put some of it into {this} {thing} and swore that not an ounce was wasted. Since then {it} {has} rung by {itself} three times, each time an hour before a fire. The people of {town} still ask for {obj} back every spring."),
    ("wager", ANY, ("Double or Nothing", "The Third Throw", "Fool's Wager", "The Laughing Stake"),
     "Somebody has scratched a tally into {obj}: eleven times lost, once won.",
     "{owner} won {this} {thing} at dice from a stranger who laughed all the way to the door. Within a year {owner_} had won a ship, a vineyard and a title, and had lost all three again. The stranger came back once, asked for one more throw, and left without an answer. The dice are gone. The luck, people say, stayed where it was."),
    ("debt", METAL, ("The Unpaid Debt", "{maker_}'s Patience", "Nine Winters Owed", "The Open Hand"),
     "Where nobody would look, a small mark is stamped into {obj}: a hand, held open.",
     "{maker} made {this} {thing} for a lord of {place} and was never paid. There were no letters and no threats. {maker_} only stood at the gate every morning, for nine years. On the day the lord died, the heirs brought {obj} back with twice the money, and asked for forgiveness. {It} {is} said to serve badly whoever owes anything to anybody."),
    ("ferry", ANY, ("The Ferryman's Fare", "Farshore", "Last Crossing", "The Far Bank"),
     "{It} smell{s} of river water, and there is fine sand in every seam and corner.",
     "The ferry at {place} was never held up, not by floods and not by soldiers. When old {owner_} no longer came down to the landing, {this} {thing} lay on the bench of the boat, dry, in the middle of a storm. Three ferrymen have carried {obj} since. None of them has drowned, and none of them has liked to talk about it."),
    ("apprentice", METAL, ("The Refused Masterpiece", "Journeyman's Pride", "Better Than Yours", "The Quiet Answer"),
     "The work is so fine that the maker's mark must be missing on purpose.",
     "{maker} was still an apprentice when {this} {thing} lay on the table of the guild of {town}. The masters looked at {obj} for a whole evening, found no fault, and refused {obj} for that very reason. {maker_} went out by the back door and never made another. The guild has been offering a reward for {obj} for forty years, and will not say what it wants to do with {obj}."),
    ("siege", ANY, ("Holdfast", "The Hundredth Day", "Bread and Iron", "Until Relieved"),
     "A row of small notches runs along {its} edge. There are a hundred of them.",
     "{town} held out for a hundred days. {owner}, who had come only to sell onions, stood on the wall on every one of them with {this} {thing}, and cut a notch at each sunset. When the gates were opened at last, {owner_} asked what the onions would bring now. There is a street in {town} with that name, and a feast on which everybody eats soup."),
    ("winter", SEWN, ("Second Winter", "The Kindly Cold", "Hearthward", "The Long Night's Gift"),
     "{It} {is} mended in many places, each time with another thread, and by another hand.",
     "In the year with two winters everybody in {place} gave a piece of their own clothes, so that one of them could walk over the pass for help. {owner} went, in {this} {thing}, and came back with eleven sledges of grain. Since then whoever has to go the hardest way gets {obj} for the time. Nobody has ever kept {obj}. Until somebody did."),
    ("judge", ANY, ("The Even Hand", "Fair Hearing", "The Judge's Doubt", "Mercy at Noon"),
     "Two words are written on {obj}, on one side \"perhaps\" and on the other \"perhaps not\".",
     "{owner} was judge in {town} for thirty years and never sentenced anybody before noon. In the mornings, so it is said, the judge sat alone with {this} {thing} and asked {obj} what to do. After the last trial {owner_} hung {obj} on the door of the court and went fishing. The next judge had {obj} thrown into the well, and {it} hung on the door again in the morning."),
    ("lighthouse", ANY, ("Lampkeeper", "The Ninth Lantern", "Seen From Afar", "The Keeper's Hours"),
     "In the dark {it} {is} never quite where the shadow should be.",
     "The light on the rocks off {place} burned without oil for one winter, when no boat could bring any. {owner} kept it, and never told how. Under the floor, long after, somebody found {this} {thing} wrapped in sailcloth, with a list of all ships that came home that winter. The list has forty names. Next to the last one stands: enough."),
    ("twin", SMALL, ("The Other Half", "Sister's Promise", "Two Roads", "The Elder Twin"),
     "One side of {obj} is worn quite smooth, as if something had always lain against it.",
     "{maker} made two of them, for two sisters of {town} who would not see each other again. As long as one of them wore hers, the other knew that she was well. One night both grew cold at the same hour, a hundred leagues apart. The other one was buried. {This} one {is} still a little warm on some evenings, and nobody knows of whom."),
    ("thief", ANY, ("Thrice Stolen", "Nobody's Property", "The Honest Thief", "Finders"),
     "Three different marks of ownership were filed off {obj}, with great care each time.",
     "{owner} stole {this} {thing} from a duke, found a letter beside {obj}, and stole {obj} back to where the duke had {obj} from. There {it} lay for a week. Then the duke's people came, and {owner_} had to do it all over again. After the third time all sides grew tired, and {it} {was} left on a milestone on the road to {town}, with a note: please."),
    ("garden", ANY, ("The Gardener's Quarrel", "Nettlecrown", "Rootbound", "Green Year"),
     "A thin root has grown around {obj} and will not be cut.",
     "{owner} dug {this} {thing} out of a bed of beans in {place}, cursed, and hung {obj} on the scarecrow. That year no crow came, no hail and no tax collector. The neighbors asked for {obj} next, and the village after that. In the end {it} {was} so fought over that {owner_} buried {obj} again, deeper, and planted an oak on top. The oak is still there. The hole beside it is newer."),
    ("map", ANY, ("Wayfinder's Regret", "The Wrong Turning", "North of Nowhere", "The Unwritten Road"),
     "A few fine lines are scratched into {obj}. They might be a coast.",
     "{owner} drew the best maps between {town} and {place}, and trusted none of them. The only true one, {owner_} used to say, was on {this} {thing}, and that was a map of a place where one should not go. Two parties went. One came back and would not say a word against it, which worried people more than anything."),
    ("ghost", ANY, ("The Late Guest", "Someone's Chair", "Whispering Hour", "The Empty Place"),
     "Whoever holds {obj} for a while has the feeling that somebody has just left the room.",
     "At the inn of {place} one chair was always kept free. Its guest had paid for a hundred years, and had left {this} {thing} as a pledge. When the hundred years were over, the innkeeper, {owner}, found the bed slept in, the breakfast eaten and the bill settled to the penny. Only the {thing} {was} still there. Perhaps as a tip."),
    ("bridge", METAL, ("The Bridge at Dawn", "No Further", "One Stood Here", "The Narrow Way"),
     "Old dents cover {obj}, all of them on the side that faces the enemy.",
     "Four companies wanted to cross the bridge at {place}, and one person did not want them to. {owner} had {this} {thing}, a cold breakfast and a great deal to say. By the evening three companies had gone home and the fourth had stayed to listen. The stone there has {its} shape in it, and children lay flowers into it without knowing for whom."),
    ("song", ANY, ("The Seventh Verse", "Hush Now", "The Unsung", "Refrain"),
     "Close to the ear {it} {has} a sound, like a tune that one almost knows.",
     "There is a song in {town} about {this} {thing}. It has six verses, and everybody knows them. {owner} wrote a seventh, sang it once, at a wedding, and the bridegroom left by the window. Since then the tune ends where it ends. {It} hum{s} the rest of it at times, very softly, when {it} think{s} that nobody is listening."),
    ("pilgrim", ANY, ("Pilgrim's Rest", "The Thousandth Step", "Dust of the Road", "Barefoot Saint"),
     "Names are written all over {obj}, so small that one takes them for scratches.",
     "It is a thousand steps up to the shrine above {place}. {owner} went up every day for one other person who could not, and wrote the name on {this} {thing}. After nine years there was no room left on {obj}, and nobody in the valley who still needed it. The shrine fell down long ago. People go up there all the same."),
    ("clock", METAL, ("The Stopped Hour", "Five to Midnight", "Borrowed Time", "The Clockmaker's Sleep"),
     "{It} tick{s}. One has to wait for it, but {it} do{es}.",
     "{maker} built the clock of {town}, and its last wheel was left over. A clock that runs without one of its wheels has time to give away, thought {maker_}, and made {this} {thing} from it. The clock has been five minutes slow since then. Nobody minds. More than one person in {town} has needed just those five minutes."),
    ("dragon", METAL, ("Scalebreaker's Doubt", "The Missing Scale", "What the Wyrm Forgot", "Hoardbane"),
     "One spot on {obj} is darker than the rest, and no polish ever takes there.",
     "{owner} went up the mountain behind {place} to kill the dragon, and came down again with {this} {thing} and without a scratch. Asked about the fight, {owner_} said that there had been none: the old beast was tired of counting, and glad to be rid of one piece. It asked only that {it} should be used and not kept. It still counts, by the way. It knows that one is out there."),
    ("mirror", SMALL, ("The Second Glance", "Vanity's Cure", "The True Likeness", "Looking Glass Heart"),
     "A face that is mirrored in {obj} looks a little friendlier than the real one.",
     "{maker} was asked for something that would make {owner} beautiful, and was honest enough to refuse. {This} {thing} came a year later, with a letter: it does not change how you look, only how you look at others. {owner_} wore {obj} to a single feast in {town}, and was never again seen without company."),
    ("soldier", ANY, ("The Old Campaigner", "Last to Leave", "Rearguard", "The Sergeant's Word"),
     "Inside, where it does not show, stands a number: the third of the seventh.",
     "The seventh company marched out of {town} with ninety people and {this} {thing}. {owner} carried {obj} at the front on the way there, and at the back on the way home, and counted. Ninety came back. No general has ever found out how it was done, and {owner_} always gave the same answer to that: one waits for the slowest."),
    ("star", METAL, ("Fallen Bright", "Skyshard", "The Uninvited Star", "What the Night Let Go"),
     "{It} {is} far too light for {its} size, and always a little colder than the air.",
     "On a clear night something fell into the duck pond of {place} and boiled it dry. {maker} bought what lay there for a cow, worked at it for seven years with borrowed tools, and got {this} {thing} out of it. {It} {has} no rust and no scratch. On the shortest night of the year, people say, {it} {is} hard to hold: {it} want{s} up."),
    ("liar", ANY, ("The Honest Lie", "Straight Face", "Word of {owner_}", "Believe Me"),
     "The inscription on {obj} says that it is worthless. It is a very fine inscription.",
     "{owner} told so many lies about {this} {thing} that in the end nobody knew what was true: that {it} had belonged to a queen, that {it} had been a queen, that {it} could swim. When {owner_} died, the heirs tried all of it out. {It} can swim. About the rest they have not made up their minds."),
    ("widow", SEWN, ("The Patient Stitch", "Every Evening", "Threadbare Vow", "Homecoming"),
     "The seams are sewn so close that no needle would fit between two stitches.",
     "{maker} sewed one stitch into {this} {thing} each evening that {owner} was at sea, and said that it would be finished when the ship came home. It took twenty six years. {It} {was} still a stitch short when somebody knocked. That last one was never made, and as long as it is missing, so they say in {place}, nothing that sets out in {obj} is lost for good."),
    ("king", ANY, ("The King's Excuse", "Crownless", "A Smaller Kingdom", "The Reluctant Heir"),
     "A crest was worked into {obj} once. Somebody has turned it into a daisy.",
     "{owner} was king of {place} for one afternoon. It was a mistake about a birthmark, and it was cleared up by supper, but {this} {thing} had been handed over with great ceremony and nobody dared to ask for {obj} back. {owner_} ran a bakery after that, and used {obj} for the heavy doors. Two real kings have come by since to buy {obj}. Both left with bread."),
    ("well", SMALL, ("The Wishing Price", "Deepwater", "Granted Once", "Coin of the Well"),
     "{It} {is} always damp, however long {it} lie{s} in the sun.",
     "The well of {town} gave everybody one wish and took something for it. {owner} wished for nothing and threw {this} {thing} in all the same, out of politeness. In the morning {it} lay on the rim. {owner_} threw {obj} in again, and it went on like that for a month, until one of them gave in. The well has granted nothing since then. It is thought to be waiting."),
    ("smith", METAL, ("Coldforged", "The Blind Smith's Eye", "Hammerless", "Four Hundred Blows"),
     "There is no mark of a hammer anywhere on {obj}, nor of a mold.",
     "{maker} was blind and worked at night, so as not to be disturbed by people who wanted to help. {This} {thing} took four hundred blows. The neighbors counted. It was to be the last, and {maker_} stopped each evening before the end and said that something was still missing. One morning the forge was cold and swept, and {it} lay on the anvil. In {place} they say that it was finished when somebody was needed for it."),
    ("river", ANY, ("Driftwood Crown", "The Returned", "Downstream", "Flood's Apology"),
     "Water runs off {obj} at once, as if it were in a hurry.",
     "The flood took {town} in one night, and brought one thing back: {this} {thing}, in the fork of a tree, at the height of a church tower. It had belonged to {owner}, who had been laughed at for building a boat. The new town stands on the hill. {It} {is} carried down to the river once a year and shown to the water, and so far the water has looked away."),
))

# ---- people and places --------------------------------------------------------------------------------
FIRST = ("Maravel", "Odrun", "Ysmere", "Halvic", "Tessaly", "Berrin", "Corvane", "Ildra", "Pell", "Sorrel", "Jorrit", "Wenna", "Aldous", "Brannoch", "Cindrel", "Dorthe", "Edwyn", "Fenna", "Gisbert", "Hestia", "Ivo", "Jessamy",
         "Kestrin", "Lorcan", "Mirabel", "Nestor", "Orla", "Perrin", "Quilla", "Rosmund", "Senna", "Tobin", "Ursel", "Veit", "Wilmot", "Yorick", "Zenobie", "Anselm", "Bettrys", "Crispin", "Dagny", "Emeric", "Frauke", "Godwin",
         "Hylda", "Isbrand", "Joan", "Konrad", "Lisbet", "Marten", "Nerys", "Osric", "Petra", "Rainald", "Sunniva", "Thibaut", "Ulla", "Volkmar", "Winifred", "Yolande")
LAST = ("Wainwright", "Thistlewood", "Crane", "Oakenshaw", "Vane", "Fairweather", "Lowmarsh", "Penhallow", "Quickstep", "Ravensworth", "Saltpan", "Tarrow", "Underhay", "Whitlock", "Ashgrove", "Bellwether", "Coldwell", "Dunmore",
        "Eastlake", "Fallowfield", "Greenhand", "Hartwick", "Inglewood", "Kettleby", "Larkspur", "Merriweather", "Nightingale", "Orchard", "Pepperell", "Redfern", "Stillwater", "Tanglewood", "the Patient", "the Younger", "One-Ear",
        "of the Mill", "the Tall", "of the Seven Sheep", "the Late", "Twice-Married", "the Quiet", "of the Upper Road", "the Lefthanded", "Longacre")
PLACES = ("Harrowmoor", "Ninewells", "Tarn Lowe", "Upper Wicken", "Oldbridge", "Dunbrook", "Marrowdale", "Sallowfen", "Greystile", "Candlewick", "Hobbinsford", "Larch Hollow", "Stonebarrow", "Merrowmouth", "Quillhaven", "Low Ferry",
          "Bittern Cross", "Wetherby Fold", "Ravenscar Point", "Thornmere", "Ambleton", "Copper Hythe", "Eldergate", "Foxholt", "Gallowsend", "Hazelwick", "Ironmarket", "Kingsrest", "Lanternby", "Mothmarsh", "Nether Vale", "Otterbank",
          "Pilgrim's Stair", "Rookery Hill", "Saint Odo", "Tallowgate", "Umberfield", "Vinegar Hill", "Wolfsleep", "Yarrowdown")

# ---- what it is about: names that grow from two parts, what one feels of it, and what it does in its story ------------
ROOTS = {
    "ember": ("Ember", "Cinder", "Ash", "Hearth", "Kindle"), "frost": ("Frost", "Rime", "Hoar", "Winter", "Sleet"), "storm": ("Storm", "Thunder", "Squall", "Levin", "Gale"), "venom": ("Adder", "Bane", "Nettle", "Wasp", "Thorn"),
    "dawn": ("Dawn", "Morrow", "Lark", "Gleam", "Candle"), "grave": ("Grave", "Dusk", "Shroud", "Mourn", "Hollow"), "blood": ("Blood", "Heart", "Red", "Leech", "Vein"), "stone": ("Stone", "Granite", "Cairn", "Keep", "Bulwark"),
    "wind": ("Wind", "Swift", "Feather", "Hare", "Drift"), "silence": ("Hush", "Whisper", "Moth", "Night", "Still"), "tongue": ("Silver", "Honey", "Song", "Court", "Lark"), "mind": ("Riddle", "Rune", "Candle", "Quill", "Lore"),
    "wild": ("Briar", "Hart", "Wolf", "Moss", "Antler"), "might": ("Giant", "Ox", "Anvil", "Bear", "Brunt"), "luck": ("Clover", "Penny", "Magpie", "Hazard", "Lucky"), "tide": ("Tide", "Brine", "Fathom", "Gull", "Salt"),
    "eye": ("Hawk", "Vigil", "Owl", "Watch", "Keen"), "oath": ("Oath", "Vow", "Banner", "Troth", "Honor")}
ENDS = {"blade": ("fang", "song", "edge", "brand", "kiss", "bite", "wake", "tooth"), "blunt": ("fall", "break", "knell", "maul", "toll", "strike"), "pole": ("reach", "thorn", "pike", "branch", "spire"), "bow": ("flight", "string", "sting", "song", "arc"),
        "shield": ("wall", "ward", "guard", "gate", "stay"), "armor": ("hide", "mantle", "keep", "shell", "coat"), "head": ("crown", "brow", "helm", "crest"), "hands": ("grip", "grasp", "touch", "hold"), "feet": ("stride", "step", "tread", "path"),
        "cloak": ("fold", "shade", "veil", "drape", "wing"), "belt": ("girth", "clasp", "bond", "knot"), "ring": ("loop", "band", "bind", "seal"), "neck": ("drop", "heart", "tear", "charm")}
FELT = {
    "ember": (("{It} {is} warm to the touch, even in snow.", "{It} smell{s} faintly of a fire that has just gone out."), ("Snow has never been seen to lie on {obj}.", "Put into cold water, {it} hiss{es}, and the water is good for tea.")),
    "frost": (("A thin rime covers {obj} each morning, also in summer.", "Breath turns to mist in front of {obj}."), ("Milk keeps fresh for a week beside {obj}.", "In a hot summer everybody wants to sit next to whoever has {obj}.")),
    "storm": (("The hair on one's arm stands up near {obj}.", "A blue spark jumps over when {it} {is} touched."), ("Before bad weather {it} hum{s}, and sailors have offered a ship for that alone.", "Lightning has struck {obj} twice, and both times it seemed to be on purpose.")),
    "venom": (("A green sheen lies on {obj} that does not come off.", "Flies do not settle on {obj}."), ("No dish has ever been poisoned at a table where {it} lay.", "Snakes turn their heads when {it} {is} carried past.")),
    "dawn": (("{It} {is} a little brighter than the light in the room allows.", "One stands up straight without knowing why when one takes {obj} in hand."), ("The dead do not like to look at {obj}.", "On the longest night {it} glow{s}, just enough to find the door by.")),
    "grave": (("{It} throw{s} two shadows.", "Dogs will not stay in a room with {obj}."), ("Candles burn low beside {obj}, and never go out.", "Whoever carries {obj} is greeted at graveyards, very politely.")),
    "blood": (("{It} seem{s} to have a pulse. It is slower than one's own.", "A dark red vein runs through {obj}, and it is never twice in the same place."), ("Small wounds close when {it} {is} near, and leave no scar.", "{It} {is} never seen to be cleaned, and never dirty.")),
    "stone": (("{It} {is} heavier than {it} look{s}, and one feels safe with that.", "Nothing leaves a scratch on {obj}, not even a file."), ("A house in whose cellar {it} lay is the only one in its street that still stands.", "Whoever carries {obj} is seldom pushed aside in a crowd.")),
    "wind": (("{It} {is} never quite at rest when {it} {is} laid down.", "There is a slight draft around {obj}, from nowhere."), ("Birds follow whoever carries {obj}, for a while and without a sound.", "Dust has never been found on {obj}.")),
    "silence": (("Laid on a stone floor, {it} make{s} no sound at all.", "The eye slips off {obj}, and has to be made to go back."), ("Two owners have spent a day searching for {obj} while {it} lay before them.", "Doors that have creaked for years stop it when {it} {is} carried through.")),
    "tongue": (("Everybody asks at once where one has {obj} from.", "In company {it} {is} hard not to look at."), ("It is not easy to be rude to whoever has {obj}.", "Three marriages, a peace and a very good price for herring are owed to {obj}.")),
    "mind": (("Fine signs cover {obj}, and one could swear that yesterday there was one less.", "One remembers an old name when one touches {obj}."), ("Whoever sleeps beside {obj} wakes with the answer, though not always to the right question.", "Books fall open at the right page near {obj}.")),
    "wild": (("A fresh leaf hangs on {obj}. One can pick it off, and tomorrow there is another.", "{It} smell{s} of rain on dry ground."), ("Horses calm down when they see {obj}.", "Wolves have followed {obj} for miles, and only looked.")),
    "might": (("One wants to lift something heavy after having held {obj}.", "{It} creak{s} slightly, like a beam under load."), ("With {obj} a cart was once held on a slope until the wheel was mended, which took an hour.", "Nobody has yet beaten {its} owner at arm wrestling, and in {town} they still try.")),
    "luck": (("A coin dropped next to {obj} lands on its edge.", "It was found by somebody who tripped over {obj}."), ("Bread that falls down near {obj} never lands on the butter.", "{It} {has} been lost nine times and found nine times, always on the same day.")),
    "tide": (("{It} taste{s} of salt, if anybody should want to know.", "Held to the ear, {it} sound{s} like a shell."), ("Twice a day {it} grow{s} a little heavier, and nobody had to be told when.", "{It} {has} been thrown overboard twice, and was there before the ship.")),
    "eye": (("One feels looked at.", "However {it} {is} turned, the same side seems to be in front."), ("Nobody has ever taken {its} owner by surprise, not even with a birthday cake.", "Whoever tells a lie before {obj} starts to stutter.")),
    "oath": (("A sentence is engraved on {obj}, and only its last words can still be read: \"and not one step back\".", "{It} feel{s} like a handshake."), ("Whoever breaks their word finds {obj} gone in the morning, and most of them do not dare to look for {obj}.", "In {town} oaths were sworn on {obj} for a hundred years, and only one was broken.")),
}
KNOWN_BY_ALL = re.compile(r"\b(?:excalibur|caliburn|durandal|joyeuse|tizona|gungnir|mj[oö]lnir|stormbringer|sting|glamdring|and[uú]ril|narsil|orcrist|frostmourne|ashbringer|thunderfury|icingdeath|twinkle|blackrazor|wave|whelm|vecna|needle|longclaw|"
                          r"oathkeeper|widow'?s wail|lightbringer|masamune|muramasa|dragnipur|kingslayer|heartseeker|sulfuras|doombringer|shadowmourne|gram|balmung|kusanagi|aegis|enserric|ravager|frostbite)\b", re.I)


class Told(NamedTuple):
    name: str
    seen: str
    told: str
    tale: str  # its key: the module remembers it


def fit(words, many, **given):
    """A sentence with all that its thing is called. many: whether it is more than one, as boots are"""
    forms = {"it": "they", "its": "their", "obj": "them", "is": "are", "was": "were", "has": "have", "s": "", "es": "", "itself": "themselves", "this": "these", "do": "do"} if many else {
        "it": "it", "its": "its", "obj": "it", "is": "is", "was": "was", "has": "has", "s": "s", "es": "es", "itself": "itself", "this": "this", "do": "do"}
    forms |= {name.capitalize(): value.capitalize() for name, value in [*forms.items()]} | {f"{name}_": re.split(r"\s", value)[0] for name, value in given.items() if name in ("maker", "owner")} | given
    return re.sub(r"\{(\w+)\}", lambda hit: forms[hit[1]], words)


class Teller:
    """Finds a name and a story for one find after another. taken: names that nobody may get again, told: the stories that the module has already, by key"""
    def __init__(self, draw, taken=(), told=()):
        self.draw, self.names, self.words = draw, {name.lower() for name in taken}, set()
        self.tales, self.used = [*told], set()

    def one_of(self, some):
        """One that this wish has not had yet"""
        free = [one for one in some if one not in self.used] or [*some]
        self.used.add(one := self.draw.choice(free))
        return one

    def tale(self, makes):
        fit_ = [tale for tale in TALES if not tale.of or tale.of in makes]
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

    def tell(self, thing, many, makes, end, theme, name="", lies=""):
        """-> Told. thing: "sword", many: whether it is more than one, makes: METAL, SEWN, SMALL, end: which of ENDS, theme: its key, name: what somebody has called it, lies: the area in which it waits"""
        tale = self.tale(makes)
        first = lambda: f"{self.one_of(FIRST)} {self.one_of(LAST)}"
        given = {"thing": thing, "maker": first(), "owner": first(), "place": self.one_of(PLACES), "town": self.one_of(PLACES)}
        own = [fit(one, many, **given) for one in tale.names]
        grown = [f"{root}{end_}" for root in ROOTS[theme] for end_ in ENDS[end] if root[-1].lower() != end_[0]]
        self.draw.shuffle(own)
        self.draw.shuffle(grown)
        some = [*own[:2], *grown[:8], *own[2:], *grown[8:]] if self.draw.random() < 0.6 else [*grown[:8], *own, *grown[8:]]
        name = self.keep(name or next((one for one in some if self.is_free(one)), None) or next(one for n in range(2, 999) for one in (f"{some[0]} the {numeral(n)}",) if one.lower() not in self.names))
        felt, does = FELT[theme]
        seen, does = self.one_of(felt), self.one_of(does)
        last = f" {{It}} {{was}} last seen near {lies}." if lies else ""
        say = lambda words: fit(words, many, **given)
        return Told(name, say(f"{tale.seen} {seen}"), say(f"{tale.told}\n\n{does}{last}"), tale.key)


def numeral(n):
    """2 -> "Second": when every other name is taken"""
    return ("", "First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth", "Ninth", "Tenth")[n] if n < 11 else f"{n}th"
