"""Somebody from one plain sentence: "a red skinned tiefling blackguard in black armor with a purplish red glowing axe". This module only understands who that is and
finds what to choose for it in the toolset: race, class, head, colors, picture, voice, clothes and weapons. Jobs carries it out, libraries make what has a look of its own."""
import contextlib
import functools
import re
from typing import NamedTuple

from nwn import gff

import colors
import crowds
import dialogs
import faces
import furniture
import groups
import hakbox
import levels
import nearest
import paintbox
import riding
import shelf
import wardrobe
import worlds
from creatures import called, of_module, row_of, text
from module_check import load_gff
from terrain import found_file
from naming import each_of, singular
from shelf import Person

# ---- the words ----------------------------------------------------------------------------------------------
RACES = {"Half-Elf": r"half[- ]?el(?:f|ves|ven|fin|vish)", "Half-Orc": r"half[- ]?orc(?:s|ish)?", "Human": r"humans?", "Elf": r"el(?:f|ves|ven|vish|fin)", "Dwarf": r"dwar(?:f|fs|ves|ven|vish)", "Gnome": r"gnom(?:e|es|ish)",
         "Halfling": r"halflings?|hobbits?"}
LETTER = {"Human": "h", "Half-Elf": "h", "Elf": "e", "Dwarf": "d", "Gnome": "g", "Halfling": "a", "Half-Orc": "o"}  # in the names of the models of its body


class Kind(NamedTuple):
    race: str  # one of RACES: what the game takes it for
    words: str
    values: dict[str, str]  # its usual look, if nobody says another one
    head: str = ""  # words of faces.HEADS


KINDS = {
    "Half-Drow": Kind("Half-Elf", r"half[- ]drow", {"Skin": "ashen", "Hair": "white"}), "Half-Fiend": Kind("Human", r"half[- ](?:fiend|demon|devil)|cambion", {"Skin": "red", "Wings": "Demon", "Tail": "Devil"}, "horns"),
    "Half-Celestial": Kind("Human", r"half[- ](?:celestial|angel)", {"Skin": "pale", "Hair": "golden", "Wings": "Angel"}), "Half-Dragon": Kind("Human", r"half[- ]dragon", {"Wings": "Dragon", "Tail": "Lizard"}),
    "Tiefling": Kind("Human", r"tieflings?|half[- ]devils?", {"Tail": "Devil"}, "horns"), "Aasimar": Kind("Human", r"aasimars?", {"Skin": "pale", "Hair": "golden"}),
    "Fire Genasi": Kind("Human", r"fire genasi", {"Skin": "dark red", "Hair": "orange"}), "Water Genasi": Kind("Human", r"water genasi", {"Skin": "blue", "Hair": "green"}),
    "Air Genasi": Kind("Human", r"air genasi", {"Skin": "pale blue", "Hair": "white"}), "Earth Genasi": Kind("Human", r"earth genasi", {"Skin": "brown"}, "bald"), "Genasi": Kind("Human", r"genasi", {"Skin": "pale blue"}),
    "Drow": Kind("Elf", r"drows?|dark el(?:f|ves|ven)", {"Skin": "drow", "Hair": "white"}), "Moon Elf": Kind("Elf", r"(?:moon|silver) el(?:f|ves|ven)", {"Skin": "pale", "Hair": "black"}),
    "Sun Elf": Kind("Elf", r"(?:sun|gold|golden|high) el(?:f|ves|ven)", {"Skin": "bronze", "Hair": "golden blond"}), "Wood Elf": Kind("Elf", r"(?:wood|sylvan) el(?:f|ves|ven)", {"Skin": "tan", "Hair": "brown"}),
    "Wild Elf": Kind("Elf", r"wild el(?:f|ves|ven)", {"Skin": "brown", "Hair": "dark brown"}), "Duergar": Kind("Dwarf", r"duergars?|gr[ae]y dwar(?:f|fs|ves|ven)", {"Skin": "duergar", "Hair": "white"}),
    "Gold Dwarf": Kind("Dwarf", r"gold(?:en)? dwar(?:f|fs|ves|ven)", {"Skin": "bronze", "Hair": "black"}), "Shield Dwarf": Kind("Dwarf", r"shield dwar(?:f|fs|ves|ven)", {"Skin": "pale", "Hair": "red"}),
    "Svirfneblin": Kind("Gnome", r"svirfneblins?|deep gnom(?:es?|ish)", {"Skin": "gray", "Hair": "white"}, "bald"), "Vampire": Kind("Human", r"vampires?|vampiric|vampiress", {"Skin": "albino", "Hair": "black"}, "fangs"),
    "Ghost": Kind("Human", r"ghosts?|ghostly|spirits?|phantoms?|apparitions?|spectral|undead souls?", {"Skin": "pale blue", "Hair": "white"})}  # a dead person; Spectre, Wraith and Allip are monsters of the palette


TEMPLATES = ("Vampire", "Half-Fiend", "Half-Celestial", "Half-Dragon")  # the toolset itself knows what these can do


class Job(NamedTuple):
    words: str
    cls: str  # its class
    clothes: str  # in words as somebody would say them, with | between what is taken if the first can't be made
    arms: tuple = ()
    side: str = ""  # its faction, "" is Commoner
    roles: str = ""  # for its picture and voice
    level: int = 0


MASTERS = r"harbou?r|dock|guild|stable|school|head|quarter|house|station|post|toll|ring|horse|kennel|ware ?house|feast|hunt"  # "the harbor master" is no master of anything else
# a monk who does this lives in a monastery and wears a habit. All others fight with their bare hands, as those of the game
OF_A_MONASTERY = re.compile(r"\b(?:tend|water|weed|harvest|pray|kneel|chant|sing|cop(?:y|ies)|writ|read|brew|bak|carr(?:y|ies)|draw|feed|sweep|mop|scrub|collect|bless|preach|light|ring|toll|illuminat|stud(?:y|ies)|serv)(?:e?s|ing)?\b|\b(?:habits?|novices?|monaster(?:y|ies)|abbeys?|cloisters?|priory|chapels?|scriptorium|garden|herbs?|books?|candles?)\b", re.I)
PLAYERS = r"(?:flute|lute|harp|drum|fiddle|violin|horn|lyre|pipe|bagpipe|cello|organ|piano)[ -]?players?"  # a plain "player" is the one who plays the module
JOBS = [
    Job(r"(?:town |city |palace |temple |royal |house |caravan )?guards?(?:m[ae]n|wom[ae]n)?|watchm[ae]n|sentr(?:y|ies)|sentinels?|jailers?|gaolers?|constables?|sheriffs?|bailiffs?|jailors?|(?:prison )?warders?|deput(?:y|ies)|gatekeepers?|doorkeepers?|doorm[ae]n|bouncers?|bodyguards?", "Fighter", "chainmail", ("longsword", "large shield"), "Defender", "guard"),
    Job(r"soldiers?|militia(?:m[ae]n)?|troopers?|infantr(?:y|ym[ae]n)|legionnaires?|men[- ]at[- ]arms|man[- ]at[- ]arms", "Fighter", "chainmail", ("longsword", "large shield"), "Defender", "guard fighter"),
    Job(r"recruits?|cadets?|conscripts?|veterans?|deserters?|corporals?|reservists?", "Fighter", "chainmail", ("longsword",), "Defender", "guard fighter"), Job(r"halberdiers?", "Fighter", "chainmail", ("halberd",), "Defender", "guard fighter"),
    Job(r"rebels?|revolutionar(?:y|ies)|insurgents?|rioters?|conspirators?|agitators?|accomplices?", "Rogue", "studded leather", ("short sword",), "", "bandit rogue"),
    Job(r"knights?|templars?|cavaliers?|crusaders?", "Fighter", "full plate", ("longsword", "large shield"), "Defender", "knight fighter", 5),
    Job(r"death knights?|dark knights?|anti-?paladins?|blackguards?", "Blackguard", "black full plate", ("greatsword",), "", "blackguard evil"),
    Job(r"mercenar(?:y|ies)|sellswords?|sword(?:s|sw)om[ae]n|swordsm[ae]n|warriors?|fighters?|duell?ists?|adventurers?|hero(?:es)?|heroines?|champions?|weapon masters?|dwarven defenders?|purple dragon knights?|warlords?|shieldmaidens?",
        "Fighter", "chainmail", ("longsword",), "", "fighter"),
    Job(r"gladiators?|pit fighters?|wrestlers?", "Fighter", "gladiator's outfit", ("short sword", "small shield"), "", "gladiator fighter"),
    Job(r"boxers?|fist ?fighters?|prize ?fighters?", "Fighter", "gladiator's outfit", (), "", "gladiator fighter"),
    Job(r"archers?|bowm[ae]n|marksm[ae]n|snipers?|arcane archers?", "Ranger", "leather armor", ("longbow",), "", "archer ranger"), Job(r"crossbowm[ae]n", "Fighter", "studded leather", ("light crossbow",), "Defender", "archer guard"),
    Job(r"squires?|pages?", "Fighter", "squire's tunic", ("longsword",), "", "young fighter", 1),
    Job(r"executioners?|torturers?|headsm[ae]n", "Fighter", "black leather armor", ("greataxe",), "", "evil barbarian"),
    Job(r"thugs?|ruffians?|brutes?|bull(?:y|ies)|enforcers?|goons?|henchm[ae]n", "Fighter", "leather armor", ("club",), "Hostile", "bandit evil"),
    Job(r"bandits?|brigands?|outlaws?|highwaym[ae]n|robbers?|raiders?|looters?|marauders?|poachers?", "Rogue", "studded leather", ("short sword",), "Hostile", "bandit rogue evil"),
    Job(r"pirates?|buccaneers?|corsairs?", "Rogue", "bloodsailor uniform", ("scimitar",), "Hostile", "sailor rogue evil"), Job(r"sailors?|seam[ae]n|crewm[ae]n|(?:first|second) mates?|helmsm[ae]n|boatswains?|navigators?|deckhands?|bosuns?|stowaways?|dockers?|dock ?workers?|stevedores?|castaways?|ferrym[ae]n", "Commoner", "dark blue vest over a white shirt and gray trousers|commoner's tunic", (), "", "sailor commoner"),
    Job(r"thie(?:f|ves)|burglars?|pickpockets?|cutpurses?|smugglers?|rogues?|spy|spies|scouts?|scoundrels?|swindlers?|informants?|informers?|con m[ae]n|tricksters?|charlatans?|traitors?|shadowdancers?|harper scouts?", "Rogue", "rogue's tunic", ("dagger",), "", "rogue"),
    Job(r"assassins?|killers?|murderers?|hitm[ae]n", "Assassin", "assassin's garb", ("dagger",), "Hostile", "assassin evil"),
    Job(r"paladins?|champions? of torm|divine champions?|holy knights?", "Paladin", "full plate", ("longsword", "large shield"), "", "paladin"),
    Job(r"cultists?|fanatics?|zealots?", "Cleric", "black priest's robe", ("dagger",), "Hostile", "fanatic evil hood"),
    Job(r"clerics?|battle priests?|war priests?|inquisitors?|exorcists?", "Cleric", "chainmail", ("mace", "large shield"), "", "cleric"),
    Job(r"(?:high )?priest(?:ess(?:es)?|s)?|bishops?|cardinals?|acolytes?|initiates?|soothsayers?|diviners?|healers?|nuns?|abb(?:ot|ess)|friars?|missionar(?:y|ies)|preachers?|prophets?|oracles?|seers?|deacons?|herbalists?|pilgrims?", "Cleric", "priest's robe", (), "", "cleric"),
    Job(r"wizards?|(?:arch)?mag(?:e|es|i|ician|icians)|conjurers?|summoners?|enchanters?|sages?|warmages?|pale masters?", "Wizard", "wizard's robe", ("quarterstaff",), "", "wizard"), Job(r"illusionists?", "Wizard", "illusionist's robe", ("quarterstaff",), "", "wizard"),
    Job(r"necromancers?", "Wizard", "necromancer's robe", ("quarterstaff",), "", "wizard evil"), Job(r"alchemists?", "Wizard", "conjurer's robe", (), "", "wizard"),
    Job(r"sorcer(?:er|ers|ess|esses)|warlocks?|enchantress(?:es)?|red dragon disciples?", "Sorcerer", "sorcerer's robe", ("dagger",), "", "sorcerer"), Job(r"witch(?:es)?|hags?|crones?", "Sorcerer", "black conjurer's robe", (), "", "sorcerer evil"),
    Job(r"druids?|hermits?|recluses?|shamans?|shifters?|witch doctors?", "Druid", "woodsman outfit", ("quarterstaff",), "", "druid"),
    Job(r"rangers?|hunters?|huntsm[ae]n|huntress(?:es)?|trackers?|trappers?|woodsm[ae]n|foresters?|gamekeepers?|falconers?", "Ranger", "leather armor", ("longbow",), "", "ranger"),
    Job(r"barbarians?|savages?|tribes(?:m[ae]n|wom[ae]n)|berserkers?|warchiefs?", "Barbarian", "barbarian's outfit", ("greataxe",), "", "barbarian"),
    Job(r"monks?|martial artists?|senseis?", "Monk", "monk's outfit", (), "", "monk"), Job(r"ninjas?", "Monk", "assassin's garb", ("kama",), "", "assassin monk"),
    Job(r"bards?|troubadours?", "Bard", "bard's tunic", ("rapier",), "", "bard"),
    Job(rf"minstrels?|musicians?|singers?|storytellers?|poets?|fiddlers?|drummers?|pipers?|flutists?|lutists?|harpists?|violinists?|lut[ea]nists?|trumpeters?|{PLAYERS}", "Bard", "bard's tunic", (), "", "bard"),  # nobody fiddles with a rapier in the hand
    Job(r"performers?|entertainers?|dancers?|acrobats?", "Bard", "performer's outfit", (), "", "bard"), Job(r"jesters?|fools?|clowns?", "Bard", "jester's outfit", (), "", "jester bard"),
    Job(r"kings?|queens?|emperors?|empress(?:es)?|monarchs?", "Commoner", f"{crowds.ROYAL}|noble outfit", (), "", "noble"),
    Job(r"nobles?(?:m[ae]n|wom[ae]n)?|lords?|lad(?:y|ies)|barons?|baroness(?:es)?|dukes?|duchess(?:es)?|earls?|heirs?|heiress(?:es)?|counts?|countess(?:es)?|princes?|princess(?:es)?|aristocrats?|mayors?|governors?|diplomats?|envoys?|"
        r"ambassadors?|dames?|(?:court |royal )?advis[eo]rs?|counsell?ors?|councill?ors?|chancellors?|viziers?|chamberlains?|(?:court |royal |high )?stewards?|ministers?", "Commoner", f"{crowds.FINE}|noble outfit", (), "", "noble"),
    Job(r"judges?|magistrates?", "Commoner", "black priest's robe", (), "", "noble old"),
    Job(rf"(?:{MASTERS})[- ]?(?:masters?|mistress(?:es)?)", "Commoner", "dark blue coat over a white shirt and gray trousers|green noble's tunic", (), "", "merchant noble", 5),
    Job(r"merchants?|traders?|shopkeepers?|shop owners?|vendors?|sellers?|hawkers?|stall ?(?:keepers?|holders?)|jewell?ers?|peddlers?|tailors?|bankers?|(?:green)?grocers?|vintners?|hatters?|furriers?|pawnbrokers?|moneylenders?|usurers?", "Commoner", "dark green doublet with gold sleeves and brown trousers|green noble's tunic", (), "Merchant", "merchant"),
    Job(r"inn-?keepers?|bartenders?|barkeep(?:er)?s?|tavern ?keepers?|cooks?|chefs?|bakers?|butchers?|brewers?", "Commoner", "white apron over a beige shirt and brown trousers|commoner's outfit", (), "", "innkeeper"),
    Job(r"barmaids?|waitress(?:es)?|maids?|maidens?|housewi(?:fe|ves)|seamstress(?:es)?|nurses?|midwi(?:fe|ves)|(?:milk|chamber|kitchen|dairy) ?maids?|laundress(?:es)?|fishwi(?:fe|ves)|governess(?:es)?|nann(?:y|ies)|handmaidens?|nurse ?maids?|wet ?nurses?|chaperones?|embroiderers?|spinners?|knitters?", "Commoner", "blue dress", (), "", "innkeeper commoner"),
    Job(r"(?:black|gold|silver)?smiths?|weaponsmiths?|armou?rers?|tanners?|cobblers?|shoemakers?|saddlers?|bowyers?|fletchers?|glaziers?|gunsmiths?|(?:wheel|ship|cart)wrights?|farriers?|smelters?|plumbers?", "Commoner", "leather apron over a gray shirt and dark brown trousers|commoner's outfit", ("light hammer",), "", "smith commoner"),
    Job(r"miners?|prospectors?|carpenters?|masons?|bricklayers?|roofers?|plasterers?|thatchers?|workers?|labou?rers?|stonecutters?", "Commoner", f"{crowds.PLAIN}|commoner's outfit", ("light hammer",), "", "smith commoner"),
    Job(r"lumberjacks?|woodcutters?", "Commoner", "woodsman outfit", ("handaxe",), "", "farmer smith"),
    Job(r"farmers?|peasants?|fisher(?:m[ae]n|folk)|shepherd(?:s|ess|esses)?|(?:goat|swine|cow)herds?|herders?|herdsm[ae]n|farm ?hands?|ostlers?|stable ?(?:hands?|boys?)|gardeners?|millers?|reapers?|ranchers?|shearers?|wagoners?|carters?", "Commoner", f"{crowds.PLAIN}|commoner's tunic", (), "", "farmer commoner"),
    Job(r"servants?|butlers?|valets?|waiters?|footm[ae]n|scullions?|dish ?washers?|(?:food |royal )?tasters?|embalmers?|vergers?|messengers?|couriers?|porters?|caretakers?|undertakers?|sextons?|bell ?ringers?|lamplighters?|chimney ?sweeps?|heralds?", "Commoner", "dark red vest over a white shirt and black trousers|commoner's tunic", (), "", "commoner"),
    Job(r"scribes?|clerks?|librarians?|scholars?|teachers?|tutors?|professors?|cartographers?|coroners?|lawyers?|advocates?|accountants?|historians?|archivists?|writers?|playwrights?|architects?|archaeologists?|notar(?:y|ies)|(?:tax|debt) ?collectors?|treasurers?|doctors?|physicians?|surgeons?|apothecar(?:y|ies)|astronomers?|astrologers?|inventors?", "Commoner", "dark gray coat over a white shirt and dark brown trousers|commoner's tunic", (), "", "commoner"),
    Job(r"villagers?|towns(?:folk|people|m[ae]n|wom[ae]n)|citizens?|commoners?|locals?|inhabitants?|residents?|settlers?|colonists?|immigrants?|serfs?|charcoal burners?|rat ?catchers?|rowers?|oarsm[ae]n|elders?(?! (?:brothers?|sisters?|sons?|daughters?|trees?)\b)|refugees?|slaves?", "Commoner", f"{crowds.PLAIN}|commoner's tunic", (), "", "commoner"),
    Job(r"brides?|bridesmaids?", "Commoner", "white dress", (), "", "noble young"), Job(r"(?:bride)?grooms?|best m[ae]n", "Commoner", "black noble outfit", (), "", "noble young"),
    Job(r"(?:\w+ )?guests?|courtiers?|gentry|celebrants?|dignitar(?:y|ies)|mourners?", "Commoner", f"{crowds.FINE}|noble outfit", (), "", "noble"),
    Job(r"patrons?|customers?|travell?ers?|visitors?|passers?[- ]?by|onlookers?|bystanders?|shoppers?|tourists?|foreigners?|newcomers?|hecklers?|protesters?|strangers?|attendants?|(?:\w+ )?keepers?|helpers?|assistants?|witness(?:es)?|accused|defendants?|suspects?|culprits?|victims?|companions?|rivals?|suitors?|admirers?|debtors?|creditors?|survivors?|heretics?|runaways?|inmates?|wanderers?|explorers?|gamblers?|lovers?|sweethearts?|fianc[eé]e?s?|tenants?|widow(?:er)?s?|landlords?|landlad(?:y|ies)", "Commoner", f"{crowds.PLAIN}|commoner's outfit", (), "", "commoner"),
    Job(r"novices?|postulants?|altar ?boys?", "Monk", "monk's outfit", (), "", "young monk", 1),
    Job(r"pupils?|students?|apprentices?", "Commoner", "gray vest over a white shirt and dark brown trousers|squire's tunic", (), "", "young commoner", 1),
    Job(r"beggars?|tramps?|cripples?|vagabonds?|vagrants?|urchins?|prisoners?|captives?|hostages?|slaves?|madm[ae]n|madwom[ae]n|lunatics?|drunk(?:ard)?s?|lepers?", "Commoner", f"{crowds.POOR}|vagabond rags", (), "", "beggar commoner")]
RANKS = ((r"grand ?masters?|arch(?=mage)|supreme|legendary|epic", 20), (rf"bosse?s?|overlords?|mighty|powerful|{''.join(f'(?<!{one}[ -])' for one in MASTERS.replace('u?', '').replace(' ?', '').split('|'))}(?<!harbour[ -])master", 12), (r"high(?= priest)|elite|captains?|commanders?|chiefs?|chieftains?|leaders?|generals?|champion|warchief", 8),
         (r"veterans?|experienced|seasoned|hardened|lieutenants?|sergeants?", 6), (r"young|novices?|apprentices?|initiates?|recruits?|rookies?|trainees?|weak", 1))
WOMAN = (r"wom[ae]n|female|lad(?:y|ies)|girls?|she|her|hers|(?:arch)?priestess(?:es)?|sorceress(?:es)?|enchantress(?:es)?|huntress(?:es)?|witch(?:es)?|barmaids?|maids?|maidens?|waitress(?:es)?|nuns?|queens?|princess(?:es)?|countess(?:es)?|"
         r"duchess(?:es)?|baroness(?:es)?|empress(?:es)?|heiress(?:es)?|handmaidens?|brides?|bridesmaids?|nurses?|wet ?nurses?|chaperones?|mothers?|grandmothers?|granddaughters?|nieces?|grandma|granny|wi(?:fe|ves)|housewi(?:fe|ves)|midwi(?:fe|ves)|widows?|daughters?|sisters?|aunt|heroines?|matrons?|hostess|seamstress(?:es)?|laundress(?:es)?|governess(?:es)?|shepherdess(?:es)?|\w+(?<!mer)maids?|(?:school|choir|flower|farm|servant|serving|kitchen|dairy) ?girls?|fishwi(?:fe|ves)|nann(?:y|ies)|fianc[eé]es?|(?:step|god)mothers?|mistress|abbess|"
         r"shieldmaidens?|\w+wom[ae]n|dames?|matriarch|crones?|hags?|vampiress|miss|mrs|ms|madam|madame")
MAN = (r"m[ae]n|males?|gentlem[ae]n|boys?|he|his|him|sir|mister|mr|kings?|princes?|lords?|dukes?|counts?|barons?|emperors?|fathers?|grandfathers?|grandsons?|nephews?|grandpa|husbands?|sons?|brothers?|uncles?|fellow|guy|patriarch|monks?|friars?|abbot|butlers?|(?:bride)?grooms?|widowers?|"
       r"(?:swords|hunts|watch|guards|noble|towns|fisher|woods|bow|marks|tribes|seam|crossbow|mad|heads|high?way|infantry|militia)?m[ae]n")
ALIGNED = r"(lawful|neutral|chaotic|true)?[ -]?(good|evil|neutral)\b|\b(lawful|chaotic)"
SIDES = ((r"(?:hostile|aggressive|unfriendly)(?: (?:to|towards?|against) (?:every(?:one|body)|any(?:one|body)|(?:(?:all|the) )*(?:players?|party|adventurers?|strangers?|travell?ers?)))?|enem(?:y|ies)", "Hostile"), (r"friendly|peaceful|harmless|neutral to all|commoner faction", "Commoner"), (r"defenders?|protects? the (?:town|city|village)", "Defender"),
         (r"merchant faction", "Merchant"))
# "who attacks everybody" says whose side somebody is on. "Who attacks everybody who draws a weapon" is how they react, and that is for others to read
AT_SIGHT = r"(?:(?:on|at) (?:first )?sight|at once|right away|immediately)"
FOE = re.compile((r"(?:[\s,]*\b(?:(?:and|but) )?(?:who|that|which|he|she|they|it) )?(?<!never\s)(?<!not\s)(?<!n['’]t\s)\b(?:(?:always|will|would|immediately|instantly|simply) )*(?:attack|fight|kill|slay|hunt)s? "
                  rf"(?:{AT_SIGHT}|(?:every(?:one|body)|any(?:one|body)|(?:(?:all|any|the) )*(?:players?|party|adventurers?|strangers?|travell?ers?|intruders?|visitors?|passers-?by|living))(?: else)?"
                  rf"(?: (?:(?:that |whom? )?(?:he|she|it|they) (?:sees?|meets?|finds?)|(?:who|that) (?:comes?|gets?) (?:too )?(?:near|close|by|in)))?(?: {AT_SIGHT})?)(?![\w'’-])(?! (?:who|that|with|when|if|as|unless)\b)").replace(" ", r"\s+"), re.I)
LADIES = (r"(?!(?:luca|joshua|ezra|elia|nikita|attila|garona|kota|barda|kava|sasha|mika|ninja|militia)\b)[\w'’-]*[^\W\d_]{2}a|"  # a first name such as Marta or Elsbeth, if nothing else tells
          r"agnes|ali[cs]e|alys|anne?|annie|aribeth|arwen|astrid|beatrice|bess|beth|betty|bronwyn|bridget|catherine|cecily|charlotte|chloe|clare|claire|constance|daisy|deirdre|dorothy|edith|eleanor|elsbeth|elspeth|eli[sz]abeth|emily|"
          r"eowyn|esther|ethel|faith|florence|freydis|genevieve|gertrude|gudrun|guinevere|gwen|gwendolyn|gwyneth|hannah|hazel|heather|helen|hild(?:e|egard)?|brunhilde?|ingrid|iris|irene|isabel(?:le)?|isolde|ivy|jane|jenny|jill|joan|judith|"
          r"juliet|kate|katherine|kathryn|lily|linu|lucy|mabel|madeleine|margaret|margery|marie|marigold|mary|matilde|maude?|meg|meredith|mildred|millicent|miriam|molly|nancy|nell|nelly|peggy|poppy|rachel|rosalind|rose|rosemary|rosie|ruth|"
          r"sarah|scarlett|sharwyn|sigrid|solveig|sophie|susan|sylvie|tess|violet|vivienne|willow|winifred|yvonne|zoe")
PUPILS = r"pupils?|students?|(?:school|choir) ?(?:girls?|children)|apprentices?|teenagers?|youths?"
CHILD = r"child(?:ren)?|(?:school|choir) ?(?:boys?|girls?|child(?:ren)?)|grand(?:child(?:ren)?|sons?|daughters?)|kids?|(?:little|small|young)? ?(?:girls?|boys?)|toddlers?|orphans?"
LITTLE = rf"{CHILD}|pupils?|urchins?|bab(?:y|ies)|infants?"  # whoever is called that is as small as a child, whatever trade they have
AGES = "none one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
OF_THE_GAME = r"\b(?:game['’]?s?(?: own)?|original|standard|bioware['’]?s?)\s+(?=(?:model of (?:an? |the )?)?(?:\w+ )?(?:child|boy|girl|kid))"  # "the game's own girl"
BESIDES = r"(?<![\w-])(?:with|who|whose|that|which|and|in|of|for|from|to|near|behind|beside|at|on|under|by|wearing|holding|carrying|looking|teaching|like)(?![\w-])"  # what follows is about something else
BODY = r"skins?|hairs?|beards?|wings?|tails?|eyes?|horns?|heads?|faces?|hands?|ears?|noses?|legs?|arms?|teeth|fangs?|scars?|tattoos?"  # never something to wear
KIN = r"wi(?:fe|ves)|husbands?|(?:step)?(?:daughters?|sons?)|(?:grand|step|god)?(?:mothers?|fathers?)|sisters?|brothers?|uncles?|aunts?|cousins?|nephews?|nieces?|spouses?"  # what one is to somebody else, and no trade
TITLES = r"captains?|commanders?|generals?|chiefs?|chieftains?|leaders?|lieutenants?|sergeants?|boss(?:es)?|overlords?"
SKINNY = r"pale|tann?ed|ashen|albino|sunburn(?:t|ed)|ruddy|swarthy|ebony"  # words that only skin is described with
STOUT = r"fat|obese|stout|plump|chubby|overweight|heavy ?set|burly|bulky|big[- ]bellied|pot[- ]bellied|round"
ELDER = r"elders|elder(?!\s+(?!(?:of|in|at|on|by|from|with|without|who|that|and|or|is|sits|stands)\b)\w)"  # one of the village's elders. "an elder dwarf" is an old one
OLD, YOUNG = r"old|elder(?! (?:brother|sister|son|daughter|tree)s?\b)|elderly|aged|ancient|wrinkled|aging|grizzled|venerable", r"young|youthful|teenaged?"
LOOKS = {"bald": r"bald(?:[- ]headed)?|hairless|shaved head|shaven head", "shaven": r"clean[- ]?shaven|beardless", "beard": r"beard(?:ed|s)?", "moustache": r"mou?stach(?:e|ed|es|ioed)|mustached", "goatee": r"goatee|chin beard",
         "stubble": r"stubble|stubbly|unshaven", "sideburns": r"sideburns|mutton ?chops|side whiskers", "ponytail": r"pony ?tails?", "topknot": r"top ?knot", "mohawk": r"mohawk", "bun": r"(?:hair )?bun|updo|hair up|pinned[- ]up",
         "braids": r"braid(?:s|ed)?|plaits?|pigtails", "dreadlocks": r"dread(?:lock|lock)?s|dreadlocked", "curly": r"curl(?:y|s|ed)|wavy", "bob": r"bob(?:bed)?(?:[- ]cut)?", "slicked": r"slicked(?:[- ]back)?|greasy", "receding": r"receding|balding|thinning",
         "bowl": r"bowl cut|tonsure", "messy": r"messy|unkempt|wild|tousled|dishevell?ed", "spiky": r"spiky", "straight": r"straight", "eyepatch": r"eye ?patch(?:es)?|one[- ]eyed", "scar": r"scar(?:s|red)?", "piercings": r"piercings?|pierced|nose ring",
         "horns": r"horn(?:s|ed)?", "fangs": r"fang(?:s|ed)?", "ears": r"pointed ears|pointy ears", "glasses": r"glasses|spectacles|monocle", "earrings": r"ear ?rings?", "headband": r"head ?band|bandan(?:n)?a", "tiara": r"tiara|circlet|diadem",
         "turban": r"turban", "veil": r"veil(?:ed)?|masked?|face scarf", "hat": r"hat|cap|beret", "feathers": r"feathers", "undead": r"undead|rotting|decaying", "hood": r"hood(?:ed|s)?|cowl(?:ed)?"}
LENGTHS = {"long": "long", "flowing": "long", "short": "short", "cropped": "short", "shoulder-length": "medium", "medium": "medium"}
HOW = (r"long|short|flowing|cropped|shoulder-length|medium|thick|thin|big|bushy|full|braided|curly|wavy|straight|spiky|messy|wild|unkempt|tousled|greasy|slicked|neat|fine|silky|shiny|dirty|trimmed|small|huge|magnificent|"
       r"pointed|forked|high|low")
BEARDED = r"beard(?:ed|s)?|mou?stach(?:e|ed|es|ioed)|mustached|goatee|stubble|sideburns|eyebrows"
HAIR = rf"hair(?:ed|s)?|locks|mane|curls|pony ?tails?|braids?|plaits?|pigtails|dreadlocks|mohawk|bun|bob(?:bed)?[- ]cut|top ?knot|{BEARDED}"
DIM = {"dark": "dark brown", "light": "blond", "fair": "blond", "sandy": "dark blond"}  # of hair such a word is a color by itself
DIMLY = re.compile(rf"(?<![\w-])({'|'.join(DIM)})(?=[\s-]+(?:(?:{HOW})[\s-]+)*(?:{HAIR})(?![\w-]))")
SHADED = {"blond": r"blonde?s?", "brown": r"brunettes?", "red": r"red ?heads?(?:ed)?", "ginger": r"gingers?", "raven black": r"raven", "gray": r"gr[ae]y(?= ?(?:wom[ae]n|m[ae]n|old))"}  # words for hair without the word hair
NATURAL = {"Human": ("brown", "dark brown", "black", "blond", "dark blond", "auburn"), "Elf": ("blond", "brown", "black", "golden blond", "auburn"), "Half-Elf": ("brown", "blond", "dark brown", "auburn", "black"), "Dwarf": ("brown", "red", "black", "auburn", "dark brown"), "Gnome": ("brown", "white", "gray", "blond"),
           "Halfling": ("brown", "dark brown", "blond", "auburn"), "Half-Orc": ("black", "dark brown")}
GRAYS = ("gray", "white", "light gray")  # a gnome may have such hair at any age, but no child has
TATTOOED = ("Left Bicep", "Right Bicep", "Left Forearm", "Right Forearm", "Left Thigh", "Right Thigh", "Left Shin", "Right Shin", "Torso")  # look 2 of these has them
WINGS = (("Dragon", r"drag\w+|scal\w+"), ("Bat", r"bat|vampire"), ("Demon", r"dem\w+|devil\w*|fiend\w*|leather\w*|infernal"), ("Butterfly", r"butterfly|fairy|pixie|insect|gossamer"), ("Bird", r"bird|raven|crow|eagle|falcon|owl"),
         ("Angel", r"ange\w+|feather\w*|holy|celestial|white|swan|dove"))
TAILS = (("Lizard", r"lizard|reptil\w+|scal\w+"), ("Bone", r"bon[ey]\w*|skelet\w+"), ("Devil", r"dem\w+|devil\w*|fiend\w*|spaded|pointed|infernal"))
# generic words for clothes; what "armor" and "robe" mean depends on the class
GARMENTS = {"dress": (r"(?:dress(?:es)?|gowns?|frocks?)", "dress"), "clothes": (r"clothes|clothing|outfits?|garb|attire|garments?|suits?|tuxedo(?:e?s)?|liver(?:y|ies)|apparel|raiments?|costumes?|silks|motley|finery|regalia", ""), "rags": (r"rags|tatters|tattered clothes|sackcloth", "Vagabond Rags"), "uniform": (r"uniforms?", "Soldier's Tunic"),
            "armor": (r"armou?rs?|body armou?r", ""), "robe": (r"robes?|togas?|kimonos?", ""), "tunic": (r"tunics?|shirts?|vests?|blouses?|jerkins?|doublets?|(?:waist|tail|over)?coats?|jackets?|aprons?|smocks?|overalls?|jerseys?|sweaters?|ponchos?|kilts?", "Commoner's Tunic"), "habit": (r"habits?|cassocks?|vestments?|surplices?", "Priest's Robe"),
            "helmet": (r"helm(?:et)?s?", "Pot Helmet"), "cloak": (r"cloaks?|capes?|mantles?", "")}
HEAVY = {"Fighter": "Full Plate", "Paladin": "Full Plate", "Blackguard": "Full Plate", "Cleric": "Full Plate", "Barbarian": "Hide Armor", "Druid": "Hide Armor", "Ranger": "Studded Leather Armor", "Rogue": "Studded Leather Armor", "Bard": "Studded Leather Armor",
         "Assassin": "Studded Leather Armor", "Shadowdancer": "Studded Leather Armor", "Harper Scout": "Studded Leather Armor", "Arcane Archer": "Studded Leather Armor", "Commoner": "Leather Armor", "Wizard": "Leather Armor", "Sorcerer": "Leather Armor",
         "Monk": "Leather Armor"}  # all others: Full Plate
ARMORS = {"plate": "Full Plate", "heavy": "Full Plate", "heavily": "Full Plate", "chain": "Chainmail", "medium": "Chainmail", "scale": "Scale Mail", "splint": "Splint Mail", "banded": "Banded Mail", "hide": "Hide Armor", "fur": "Hide Armor",
          "padded": "Padded Armor", "cloth": "Padded Armor", "studded": "Studded Leather Armor", "leather": "Leather Armor", "light": "Leather Armor", "lightly": "Leather Armor"}
FINE, POOR = r"fine|noble|rich|elegant|royal|expensive|fancy|luxurious|courtly", r"poor|ragged|torn|tattered|dirty|worn|shabby|filthy"
# what somebody is like and nobody can see
CHARACTER = (r"loyal|faithful|trusty|trustworthy|devoted|dutiful|obedient|brave|courageous|bold|fearless|cowardly|kind|kind-hearted|friendly|gentle|generous|polite|rude|grumpy|gruff|angry|furious|proud|arrogant|humble|modest|wise|clever|smart|"
             r"cunning|sly|stupid|dumb|shy|timid|nervous|anxious|worried|frightened|scared|cheerful|merry|jolly|happy|sad|lonely|gloomy|bored|jealous|greedy|stingy|lazy|hard-?working|curious|nosy|suspicious|stern|strict|cruel|mean|wicked|"
             r"honest|crooked|talkative|quiet|mysterious|eccentric|crazy|confused|forgetful|hot-tempered|patient|impatient|romantic|superstitious|pious|religious")
OVER = r"(?:over)?coats?|jackets?|aprons?|vests?"  # what is worn over a shirt or a dress
HIDES = r"\b(?:coat|apron|regalia)\b"  # of the outfits in crowds.py: what hides a belt
DYED = dict.fromkeys(("brown", "dark green", "blue", "burgundy", "beige"), 1.0)  # dresses that nobody named a color for
WORN = ("clothes", "armor", "robe", "dress", "tunic", "habit", "uniform", "rags")
PRECIOUS = (r"\b(?:glow\w*|aura|light|flam\w+|fire|lightning|frost\w*|sparks?|runes?|glyphs?|sigils?|gems?|jewels?|rub(?:y|ies)|emeralds?|sapphires?|diamonds?|topaz|amethysts?|crystals?|orb|blades?|pommel|hilt|crossguard|handle|grip|haft|"
            r"shaft|engravings?)\b")
DRAGONS = ("brass", "bronze", "copper", "silver", "gold", "black", "blue", "green", "red", "white")
ROBES = {"Cleric": "Cleric's Robe", "Sorcerer": "Sorcerer's Robe", "Wizard": "Wizard's Robe", "Druid": "Priest's Robe", "Monk": "Priest's Robe"}  # all others: Conjurer's Robe
OFF = {"helmet": {"helmet", "helm", "hat", "headgear"}, "cloak": {"cloak", "cape", "mantle"}, "shield": {"shield"}, "weapon": {"weapon", "arm"}, "armor": {"armor", "armour", "clothe", "cloth", "clothing"}, "gloves": {"glove", "gauntlet"},
       "boots": {"boot", "shoe"}, "belt": {"belt"}, "ring": {"ring"}, "amulet": {"amulet", "necklace"}}  # what can be taken off again
AMMO = {"bow": "Arrow", "crossbow": "Bolt", "sling": "Bullet"}
STOWED = r"(?:on|at|over|across|by) (?:his|her|its|their|the) (?:back|belt|side|hips?|waist|shoulders?)\b"
BY_ARMS = {"bow": r"archers?|bowm[ae]n|marksm[ae]n|snipers?", "crossbow": r"crossbowm[ae]n", "sword": r"swordsm[ae]n|swordswom[ae]n"}  # trades that are called by what they hold: a goblin archer has a bow
SMALLER = {"longbow": "shortbow", "greatsword": "longsword", "greataxe": "battleaxe"}  # nobody uses a weapon that is two sizes larger than they are
ASKED = (r"^(?:(?:hey|hi|hello|ok|okay|please|now|and|then|so|claude|can you|could you|would you|will you|i want|i need|i would like|i'd like|we need|let's have|let there be|there is|give me|build|make|create|add|place|put|design|generate|get me|show me|it is|"
         r"it's|he is|she is|they are|he's|she's|me|us|him|her|them|npcs?|character|creature|person|who is|which is|to be|also|just|new|of|as)\s*[:,]?\s+)+")
JOINT = (r"(?:and|but|plus|also|with|in|wearing|wears?|wielding|wields?|holding|holds?|brandish(?:es|ing)?|(?:rais(?:es?|ing)|lift(?:s|ing)?)(?= (?:an?|his|her|their|two) (?:[\w-]+ )?(?:dagger|sword|blade|knife|knives|axe|spear|mace|hammer|staff|club|scythe|torch|shield|trident|wand)e?s?\b)|carrying|carr(?:y|ies)|armed with|equipped with|dressed (?:all )?in|dressed as|clad in|clothed in|having|has|have|"
         r"who(?:se| is| has| wears| wields| holds| carries)?|(?:that|which) (?:is|has|wears|holds|carries)|(?:he|she|it|they) (?:is|are|has|have|wears?|holds?|carr(?:y|ies)|wields?)|riding|on|using|uses?)")
CUT = re.compile(rf"\s*(?:[,;()]|\.(?=\s|$)|/|(?<=\s)-+(?=\s))\s*((?:{JOINT}\s+)*)|\s+({JOINT}(?:\s+{JOINT})*)\s+|\s+(?=without\b)")
IDLE = (r"\b(?:an?|the|some|any|its?|his|her|their|is|are|was|has|have|very|quite|rather|really|big|large|little|tiny|small|nice|good[- ]looking|own|full of|kind of|sort of|look(?:s|ing)?(?: like)?|like|as|of|all|both|with|and|to|by|for|from|in|on|at|who|that|this|"
        r"person|people|persons|lives?|living|there|here|everywhere|characters?|npcs?|creatures?|races?|sub-?races?|class(?:es)?|levels?|lvl|hands?|head|face|body|eyes?|please|wearing|holding|named|called|made|it|he|she|him|they|them|adult|middle[- ]aged|normal|typical|ordinary|simple|plain|color(?:ed)?|colour(?:ed)?)\b")
NUMBERS = {"one": 1, "a": 1, "an": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
           "eighteen": 18, "nineteen": 19, "twenty": 20, "a pair of": 2, "a couple of": 2, "a few": 3, "several": 4, "some": 3, "a group of": 4, "a dozen": 12}
GODS = ("Lolth|Tyr|Torm|Helm|Lathander|Mystra|Selune|Shar|Bane|Cyric|Bhaal|Myrkul|Moradin|Corellon Larethian|Corellon|Gruumsh|Tempus|Oghma|Mask|Tymora|Beshaba|Chauntea|Silvanus|Mielikki|Ilmater|Talos|Umberlee|Auril|Malar|Kossuth|Gond|Sune|Eldath|Hoar|"
        "Kelemvor|Velsharoon|Loviatar|Talona|Garl Glittergold|Yondalla|Azuth|Milil|Waukeen|Deneir|Lliira|Eilistraee|Vhaeraun|Laduguer|Clangeddin|Bahamut|Tiamat|Asmodeus|Orcus")
SOFT = {"town", "city", "village", "local", "common", "ordinary", "normal", "simple"}  # words that make no other people of guards
JOINTS = {"wear": "wearing ", "have": "with ", "carr": "with ", "are": "", "look": ""}  # "guards carry halberds": somebody with halberds
MARK = "make_person: "  # stands in the comment of somebody made here, before the sentence
ABILITIES = "|".join(levels.SCORES.values()).lower()
ABLE = re.compile(rf"(?<![\w+«-])(?<!of )(?<!giant )(?:an? )?(?:({ABILITIES})(?: score)?(?: of| is| at|:|=)? ?(\d{{1,3}})|(\d{{1,3}}) ({ABILITIES}))(?![\w%-])")  # "strength 18", "a constitution of 16", "18 strength", and no belt of strength
WHOLE = 3  # the level somebody gets who has a class and of whom nobody says one
DEVOUT = 10  # the same for a class that needs others before it


class Thing:
    """Something it wears or holds"""
    def __init__(self, what, look="", slot="", kind=""):
        self.what, self.look, self.slot, self.kind, self.extras, self.name = what, look, slot, kind, [], ""

    def phrase(self):
        words = f"{self.look} {self.what}".strip() + "".join(f" with {extra}" for extra in self.extras)
        return f"{self.name}: {words}" if self.name else words


# ---- small helpers --------------------------------------------------------------------------------------------
def titled(words):
    small = ("of", "the", "and", "with", "in", "a", "an", "von", "van", "de", "la", "al", "el", "du", "da")
    return " ".join(w if n and w in small else re.sub(r"(^|-)([a-z])", lambda m: m[1] + m[2].upper(), w) for n, w in enumerate(words.split()))


@functools.cache
def hair_listed():
    """The words before hair, with the commas between them: "long, dark, curly hair", but not "in red, blond hair\""""
    words = "|".join([HOW, *map(re.escape, sorted(shades(), key=len, reverse=True))])
    return re.compile(rf"(?<![\w-])(?<!\bin )(?<!\bof )(?:{words}),\s+(?:and\s+)?(?:(?:{words}),?\s+(?:and\s+)?)*(?=(?:{HAIR})(?![\w-]))")


@functools.cache
def shades():
    """All words that a color may be said with"""
    names = [*colors.NAMED, *colors.ISH, *colors.SHADES, *colors.SKIN, *colors.HAIR, *colors.METAL]
    return {w for name in names for w in re.split(r"[ -]", name)} - {"of", "a", "the", "and", "human", "normal", "natural", "orc", "half", "goblin", "devil", "demon", "elf", "zombie", "corpse", "dead", "undead", "plain", "drow", "duergar", "tiefling",
                                                                     "devilish", "demonic"} | {"grey", "greyish"}


def color_of(words, layer="Cloth 1"):
    """The words if they are a color and nothing else, else "" """
    words = " ".join(re.sub(r"^(?:(?:an?|the|very own|all|dyed|colou?red|in|of|with|its|his|her)\s+)+", "", words.strip()).split())
    if not words or not all(w in shades() or w == "and" or re.fullmatch(r"#[0-9a-f]{6}", w) for w in re.split(r"[ -]", words)):
        return ""
    try:
        colors.number(layer, words)
        return words
    except ValueError:
        return ""


@functools.cache
def class_names(haks=()):
    """{"fighter": "Fighter"} of all classes that a player can have"""
    rules = levels.Rules(haks)
    return {rules.name(n).lower(): rules.name(n) for n, row in enumerate(rules.rows("classes")) if row.get("PlayerClass") == "1" and row.get("Name")}


SMALL = r"the|of|von|van|de|la|al|el|du|da"
CALLED = re.compile(rf",?\s*\b(?:(?:who|that|which) (?:is|are) |(?:whose|his|her|its|their) )?(?:called|named|by the name of|with the name(?: of)?|name is)\s+"
                    rf"(?:[\"“']([^\"“”]+?)[\"”']|((?:[A-ZÀ-Þ][\w'’-]*|{SMALL})(?:\s+(?:[A-ZÀ-Þ][\w'’-]*|{SMALL}))*)|([a-z][\w'’-]*(?: the [a-z]+)?))")


ONE_OF_THEM = re.compile(r"^\s*(?:another|(?:(?:an?|the)\s+)?(?:other|second|third|fourth|fifth|further|additional))\s+(?=[a-z])")  # "another pupil" was called Another Pupil
HOW_MANY = set("the a an some two three four five six seven eight nine ten several many both all another".split())
NO_NAMES = set("""old young elderly ancient aged big large huge small little tiny tall short fat thin slim ugly pretty beautiful
    handsome dead undead evil good holy brave poor rich drunk drunken blind lame wounded armed tired weary sleepy hungry thirsty
    strong weak bald bearded cloaked hooded masked next here there""".split())  # what else may stand first in a sentence


@functools.cache
def beings(haks=()):
    """What people and creatures are called: races, kinds, trades, titles, classes"""
    try:
        classes = class_names(haks)
    except ValueError:  # no table of classes: then the other words have to do
        classes = ()
    return "|".join((*RACES.values(), *(kind.words for kind in KINDS.values()), *(job.words for job in JOBS), TITLES, WOMAN, MAN, CHILD, *(name.lower() + "s?" for name in classes)))


TOLD_FIRST = re.compile(r"^\s*(?:the |an? )?(?P<who>[^:,.\"“”]{2,40}?)\s+(?P<what>(?:who|that|which)\s[^:.\"“”]+?)\s*:\s+(?P<rest>\S.*)$", re.S | re.I)  # "the wolf that takes a lamb: a wolf" is called Wolf


def name_first(text, haks=()):
    """("Tom the Miller", "the miller, fat") of "Tom the miller, fat", ("Tom", "a fat miller") of "Tom, a fat miller", else None"""
    start = re.match(ASKED, text, re.I)
    text = text[start.end():] if start else text
    hit = re.match(r"\s*((?:[A-ZÀ-Þ][\w'’-]+\s+){0,2}[A-ZÀ-Þ][\w'’-]+)(?:\s+(the\s+([\w-]+).*)|\s*,\s+((?:an?|the|our|my|some|who|that)\s.*))$", text, re.S)
    if not hit or hit[1].split()[0].lower() in HOW_MANY or all(re.fullmatch(beings(haks), word.lower()) or word.lower() in shades() or word.lower() in NO_NAMES for word in hit[1].split()):
        return None
    return (titled(f"{hit[1]} the {hit[3]}"), hit[2]) if hit[2] else (hit[1], hit[4])


def name_in(text, is_thing, haks=()):
    """-> (the name somebody gave it, "" if none, the text without it). A name behind a thing is that of the thing: "an axe called Doom" becomes "an axe «Doom»" """
    text = TOLD_FIRST.sub(r"\g<who>: \g<what>, \g<rest>", text)
    if named := re.match(r"\s*[\"“']?([^:,\"“”]{2,40}?)[\"”']?\s*:\s+(\S.*)$", text, re.S):
        return named[1].strip(), named[2]
    if not CALLED.search(text) and (named := name_first(text, haks)):
        return named
    if (does := re.match(rf"\s*({groups.NAME})\s+((?:{groups.DEEDS})(?:e?s)?(?![\w'’-]).*)$", text, re.S)) and all(word.lower() in NO_NAMES or not plain(word) for word in does[1].split()) and not all(map(plain, does[1].split())) \
            and not are_guards(does[1], does[2]):
        return does[1], does[2]  # "Marta sits at the table"
    if (knight := re.match(r"\s*((?:Sir|Dame)(?:\s+(?:(?:of|the|von|van|de)\s+)?[A-ZÀ-Þ][\w'’-]+)+)(?![\w'’-])(.*)$", text, re.S)) and not re.search(rf"(?<![\w-])(?:{'|'.join(job.words for job in JOBS)})(?![\w-])", knight[2], re.I):
        return knight[1], f"a {'female ' if knight[1].startswith('Dame') else ''}knight{knight[2]}"
    person = ""
    while hit := CALLED.search(text):
        said = next(g for g in hit.groups() if g)
        name = said if hit[1] else re.sub(rf"(?:\s+(?:{SMALL}))+$", "", said)
        before, after = text[:hit.start()], text[hit.end() - (0 if hit[1] else len(said) - len(name)):]
        if is_thing(cut(before.lower())[-1][1]):
            text = f"{before} «{name}»{after}"
        else:
            person, text = titled(name) if name == name.lower() else name[:1].upper() + name[1:], f"{before} {after}"
    return person, text


def cut(text):
    """[(what joins it to the one before, piece)]. The name of a thing stays whole: an axe «Fire and Ice»"""
    names = iter(re.findall(r"«[^»]*»", text))
    whole = lambda piece: re.sub("«»", lambda _: next(names), (piece or "").strip())
    parts = CUT.split(re.sub(r"«[^»]*»", "«»", text))
    return [("", whole(parts[0])), *((whole(a or b), whole(piece)) for a, b, piece in zip(parts[1::3], parts[2::3], parts[3::3]))]


class Reader:
    """Takes a sentence apart, piece by piece. What nobody could use stays in unused"""
    def __init__(self, items, creatures, files, haks=()):
        self.items, self.creatures, self.files, self.haks = [r for r in items if r["path"][0] != "Creature Items"], creatures, files, haks
        self.ranked = self.scale = self.text = self.race = self.kind = self.subrace = self.tint = self.skin = self.hair = self.tattoo = self.side = self.deity = self.wings = self.tail = self.called = ""
        self.job = self.level = self.head = self.beast = None
        self.kin = ""  # what a creature of the palette is called whose name there says its trade, too: "lizardfolk"
        self.classes, self.rank, self.align, self.stout = [], 0, ("", ""), False
        self.dressed_heads = {}  # {one of LOOKS: with which words it was said, "straw hat"}
        self.tags, self.without, self.unused, self.things = set(), set(), [], []
        self.instead = []  # what the user should know of a thing that the game has only as something else

    # ---- things ------------------------------------------------------------------------------------
    def kind_of(self, row):
        """What a row of the palette is: weapon, shield, clothes, helmet, cloak, ammo, or the place it goes to"""
        item = wardrobe.blueprint(row["resref"], self.files, self.haks)
        slots = wardrobe.kind_of(item, self.haks)[2]
        cls = str(wardrobe.base_items(self.haks).get(int(item.get("BaseItem", -1)), {}).get("ItemClass") or "").lower()
        first = next(iter(slots), "")
        return "shield" if cls.startswith("ash") else "weapon" if "right hand" in slots else {"chest": "clothes", "head": "helmet", "arrows": "ammo", "bolts": "ammo", "bullets": "ammo"}.get(first, first)

    def row_of(self, noun):
        for words in dict.fromkeys((noun, singular(noun))):
            if row := wardrobe.found(words, self.items) or wardrobe.plain(words, self.items):
                return row, words
        return None, ""

    def in_hand(self, row):
        """What a creature of the palette holds: "shortbow", or "" """
        try:
            held = {one.struct_id: str(one.get("EquippedRes") or "") for one in self.fields_of(row).get("Equip_ItemList", [])}.get(wardrobe.SLOTS["right hand"][1])
            return wardrobe.kind_of(wardrobe.blueprint(held, self.files, self.haks), self.haks)[0].lower() if held else ""
        except (KeyError, ValueError):  # its item is nowhere
            return ""

    def fields_of(self, row):
        return load_gff(self.files.get(f"{row['resref'].lower()}.utc") or found_file(f"{row['resref'].lower()}.utc", self.haks)[0])[0]

    @staticmethod
    def is_such(held, arms):
        """Whether a weapon is one of this kind: a crossbow is no bow"""
        return bool(arms) and arms in held and (arms != "bow" or "cross" not in held)

    def armed_so(self, row):
        """The game has several goblins, and one of them has a bow: that is the goblin archer. Else this one"""
        arms = next((arms for arms, said in BY_ARMS.items() if re.search(rf"(?<![\w-])(?:{said})(?![\w-])", self.text)), "")
        return next((one for one in self.creatures if arms and one["path"] == row["path"] and self.is_such(self.in_hand(one), arms)), row)

    def thing_in(self, piece):
        """-> Thing, or None. Its noun ends the piece: a "purplish red glowing axe" is one, an "axe fighter" is not"""
        text, name, hand = " ".join(piece.split()), "", ""
        if marked := re.search(r"«([^»]*)»", text):
            name, text = marked[1], " ".join((text[:marked.start()] + text[marked.end():]).split())
        if held := re.search(r"‹(\w*)›", text):
            hand, text = held[1], " ".join((text[:held.start()] + text[held.end():]).split())
        text = re.sub(rf"^(?:(?:{JOINT}|an?|the|some|his|her|its|their|full|suit of|set of|also|only|just)\s+)+", "", text)  # "king: in a red cloak" was the cloak "in Red Cloak"
        if re.match(r"(?:no|without)\b", text):
            return None
        text = re.sub(r"\b(?:gold(?:en)? )?(?:crown|diadem|tiara|coronet)$", "golden circlet", text)  # the only crown for a king that the game has
        for said, named in ((r"\b(?:(?:death|skull|bone)(?:'s)?[ -](?:head )?mask)$", "mask of the skull"), (r"(?<!moonstone )\b(?:(?:face|leather|cloth|beaked|long|plague|bird) )*mask$", "mask of persuasion"), (r"\bgoggles$", "goggles of night")):
            text = re.sub(said, named, text)
        if (lamp := LAMP.search(text)) and self.row_of("torch")[0]:
            self.instead.append(f"the game has no {lamp[1].lower()} that a hand can hold, so it is a torch")
            text = "torch"
        text = wardrobe.spaced(text, self.items)
        for words in dict.fromkeys((text, text.partition(" of ")[0])):
            tail, split = text[len(words):].removeprefix(" of ").strip(), words.split()
            for start in range(len(split)):
                noun, look = " ".join(split[start:]), " ".join(split[:start])
                if re.search(r"\b(?:for|like|holding|with|against)\b", look) or re.fullmatch(BODY, noun):
                    continue
                kind = next((k for k, (pattern, _) in GARMENTS.items() if re.fullmatch(pattern, noun)), "")
                row, plain = (None, "") if kind and kind != "helmet" else self.row_of(noun)
                if not kind and not row or row and not self.kind_of(row):  # a gem or a potion can't be worn
                    continue
                thing = Thing(plain or (noun if kind in ("clothes", "rags") else singular(noun)), look, "left hand" if hand in ("left", "off", "other") else "", self.kind_of(row) if row else kind)
                if tail and (color_of(tail) or thing.kind in ("weapon", "shield") and paintbox.is_look(tail)):
                    thing.extras.append(tail)
                elif tail:
                    self.unused.append(tail)
                if pair := re.match(r"(?:two|twin|dual|paired|a pair of|pair of|both)(?:\s+|$)", look):
                    thing.look = look[pair.end():]
                if (pair or hand in ("each", "both")) and thing.kind == "weapon":
                    thing.slot = "both hands"
                thing.name = name
                return thing
        return None

    def adds_to(self, piece):
        """Does this piece say more about something it wears: "gold trim", "a ruby in the pommel", "black boots"?"""
        text = re.sub(r"^(?:(?:an?|the|some|its?|his|her|their|with)\s+)+", "", piece)
        arms, worn = [t for t in self.things if t.kind in ("weapon", "shield")], [t for t in self.things if t.kind in WORN]
        last = self.things[-1] if self.things else None
        if last and last.kind == "tunic" and wardrobe.cut_for(text):  # "and black trousers"
            last.extras.append(text)
            return True
        if last and last.kind == "cloak" and (lined := re.fullmatch(r"(.+?) (?:lining|inside|collar|clasps?|hem|emblem|edges?|borders?)", text)) and color_of(lined[1]):
            last.extras.append(f"{lined[1]} trim")
            return True
        if arms and re.search(PRECIOUS, text):
            (last if last in arms else arms[-1]).extras.append(text)
            return True
        name, color = wardrobe.part_in(re.sub(r"\b(?:pants|trousers|leggings|breeches|skirt|hose|tights|surcoat)\b", "cloth", text), None)
        if not name or not color_of(color):
            return False
        if name == "trim" and last and (last in arms or last.kind in ("cloak", "helmet")):
            last.extras.append(f"{color} trim")
            return True
        if not worn:  # of what it wears anyway
            worn = [Thing("", "", "", "clothes")]
            self.things.append(worn[0])
        (last if last in worn else worn[-1]).extras.append(f"{color} {name.lower()}")
        return True

    # ---- the person ----------------------------------------------------------------------------------------
    def blank(self, start, end):
        self.text = self.text[:start] + " " * (end - start) + self.text[end:]

    def take(self, pattern):
        """The first place with one of these words, which are used up then"""
        if hit := re.search(rf"(?<![\w-])(?:{pattern})(?![\w-])", self.text):
            self.blank(*hit.span())
        return hit

    def before(self, start, others=r"$^"):
        """-> (the color right before a place, [other words there that fit the pattern]), used up"""
        color, more, words, said = [], [], [(m.start(), m[0]) for m in re.finditer(r"\S+", self.text[:start])], []
        for n in range(len(words) - 1, -1, -1):
            at, word = words[n]
            if word in shades() or word == "and" and color and n and words[n - 1][1] in shades():
                color.insert(0, word)
            elif re.fullmatch(others, word):
                more.append(word)
            else:
                break
            said.append((at, at + len(word), word in more))
        some = color
        while color and not any(color_of(" ".join(color), layer) for layer in ("Skin", "Hair", "Cloth 1", "Metal 1")):  # "a very light woman" is a light one
            color = color[1:]
        if some and not color:  # "a very old man", "a strong man": such a word only says how much there is of a color
            said = [one for one in said if one[2]]
        for at, end, _ in said:
            self.blank(at, end)
        return " ".join(color), more

    def colored(self, pattern, layer, others=r"$^"):
        """-> (the words, their color, [other words before them]) of "long dark red hair" or "skin as red as blood", or None"""
        if not (hit := self.take(pattern)):
            return None
        color, more = self.before(hit.start(), others)
        if not color and (said := re.match(r"\s*(?:(?:is|are|colou?r|colou?red|as|of|:)\s+)*((?:[\w#-]+\s*){1,3})", self.text[hit.end():])):
            words = said[1].split()
            color = next((c for n in range(len(words), 0, -1) if (c := color_of(" ".join(words[:n]), layer))), "")
            if color:
                at = hit.end() + said.start(1)
                self.blank(hit.end(), at + len(re.match(r"\s*".join(map(re.escape, color.split())), self.text[at:])[0]))
        return hit[0], color_of(color, layer), more

    def describe(self, piece):
        """Who it is and how it looks"""
        self.text = f" {piece} "
        who = who_ends(self.text)
        if not any((self.kind, self.race, self.beast)) and not re.search(rf"\b(?:{'|'.join([k.words for name, k in KINDS.items() if name != 'Ghost'] + list(RACES.values()))})\b", self.text[:who]) and (hit := self.monster()) and hit[0].start() < who:
            self.beast = self.armed_so(hit[1])  # first of all, for a black bear has no black skin and an orc shaman is no druid
            who = min(who, does_what(self.text, hit[0]) or who)  # "a troll guards the bridge" is no guard
            self.blank(*hit[0].span())
        if hit := self.take(r"head (?:number |no\.? |#)?(\d{1,3})"):
            self.head = int(hit[1])
        while hit := self.take(r"(?:no|without(?: an?| any)?)\s+(\w+)"):
            self.without.add(singular(hit[1]))
        if hit := self.take(r"unarmed|naked|undressed|bare[- ]?headed"):
            self.without.add({"unarmed": "weapon", "naked": "clothe", "undressed": "clothe"}.get(hit[0], "helmet"))
        if self.take(r"tattoo(?:ed)? face|face tattoos?|war ?paint(?:ed)?|painted face|tattoo\w* (?:on|across|all over) (?:\w+ )?face"):
            self.tags.add("tattoo")
        if found := self.colored(r"tattoo(?:s|ed)?(?: (?:all over|on|across)(?: \w+){1,3})?", "Tattoo 1", r"tribal|big|many|full|ornate|magical|arcane"):
            self.tattoo = found[1] or "black"
        if found := self.colored(r"skin(?:ned)?|complexion|flesh(?:ed)?|scales|scaled", "Skin", r"smooth|scaly|leathery|rough|fair"):
            self.skin = found[1] or ("fair" if "fair" in found[2] else self.skin)
        while found := self.colored(HAIR, "Hair", HOW):
            noun, color, styles = found
            self.hair = color or self.hair
            self.tags |= {"hair"} | {tag for tag, pattern in LOOKS.items() if re.fullmatch(pattern, noun)}
            if re.fullmatch(BEARDED, noun):  # a long beard is no long hair
                styles = [w for w in styles if w.startswith("braid")]
            self.tags |= {tag for w in styles for tag, pattern in LOOKS.items() if re.fullmatch(pattern, w)} | {LENGTHS[w] for w in styles if w in LENGTHS}
        for color, pattern in SHADED.items():
            if self.take(pattern):
                self.hair = self.hair or color
                self.tags.add("hair")
        if hit := self.take(SKINNY):
            self.skin = self.skin or hit[0]
        for what, choices, pattern in (("wings", WINGS, r"wings?|winged"), ("tail", TAILS, r"tails?|tailed")):
            if hit := self.take(pattern):
                color, words = self.before(hit.start(), r"large|big|great|long|huge|small|spiked|" + "|".join(p for _, p in (*choices, ("Dragon", r"drag\w+|scal\w+"))))
                name = next((n for n, p in (("Dragon", r"drag\w+"), *choices) if any(re.fullmatch(p, w) for w in [*words, *color.split()])), "")
                if name == "Dragon":
                    shade = next((c for c in DRAGONS if c in color.split()), "")
                    name = f"Dragon{' Wing' if what == 'wings' else ''}, {shade.title()}" if shade else name
                setattr(self, what, name or "?")
        for tag, pattern in LOOKS.items():
            if hit := self.take(pattern):
                self.tags.add(tag)
                color, stuff = self.before(hit.start(), r"leather|straw|felt|wool(?:l?en)?|fur|cloth|silk|linen|velvet|wide|broad|brimmed|(?:wide|broad)-brimmed")
                if color or stuff:  # the game's hats, horns and hoods belong to a head and have a color of their own
                    self.dressed_heads[tag] = " ".join(filter(None, (*reversed(stuff), color, hit[0])))
        if hit := self.take(r"(?:(?:glowing|shining|big|bright) )?[\w-]+ eye[sd]|eyes"):
            self.unused.append(hit[0])
        self.stout |= bool(self.take(STOUT))
        if re.search(rf"(?<![\w-])(?:{ELDER})(?![\w-])", self.text):  # it says who they are, so it isn't used up
            self.tags.add("old")
        for tag, pattern in (("old", rf"(?!(?:{ELDER})(?![\w-]))(?:{OLD})"), ("young", YOUNG)):
            if self.take(pattern):
                self.tags.add(tag)
        if self.take(r"(?:but |who (?:is|are) |that (?:is|are) )?not (?:yet )?(?:hostile|aggressive|(?:an )?enem(?:y|ies))(?: (?:at first|yet|at the (?:start|beginning)|to (?:the )?(?:players?|party|everybody|everyone)))?"):  # it was read as hostile
            self.side = "Commoner"
        for pattern, side in SIDES:
            if self.take(pattern):
                self.side = side
        if hit := self.take(r"(?:of|to|worship\w*|follow\w*|serv\w+|devoted to|pray\w* to) (?:the )?(?:god(?:dess)? )?(" + GODS.lower() + ")"):
            self.deity = titled(hit[1])
        while hit := self.take(ALIGNED):
            self.align = hit[1] or hit[3] or self.align[0], hit[2] or self.align[1]
        self.nouns(who)
        for part in (self.text[:who], self.text[who:]):
            if left := [w for w in re.sub(IDLE, " ", part).split() if re.search(r"\w", w)]:
                self.unused.append(" ".join(left))

    def nouns(self, who):
        """Its race, classes, trade and rank. All are looked for before one is used up, for "fighter" is a class and a trade. who: see who_ends"""
        if hit := self.take(r"sub-?race"):  # "human subrace tiefling"
            if after := re.match(r"[:\s]*(?:(?:an?|is|of)\s+)?([\w'-]+)", self.text[hit.end():]):
                self.subrace = after[1]
        spots, names = [], class_names(self.haks)
        find = lambda pattern: [hit for hit in re.finditer(rf"(?<![\w-])(?:{pattern})(?![\w-]|['’]s?\s)", self.text) if hit.start() < who]  # "the smith's daughter" is no smith
        for name, kind in KINDS.items():
            spots += [(hit, "kind", name) for hit in find(kind.words)]
        for name, pattern in RACES.items():
            spots += [(hit, "race", name) for hit in find(pattern) if not any(hit.start() < s[0].end() and s[0].start() < hit.end() for s in spots)]
        listed = "|".join(sorted(map(re.escape, names), key=len, reverse=True))
        spots += [(hit, "class", [names[hit[1]], int(hit[2]) if hit[2] else None]) for hit in find(
            rf"({listed or '(?!)'})s?(?:\s*[(]?\s*(?:(?:of )?(?:level|lvl|lv)\.?\s*)?(\d{{1,2}})(?!\s*(?:st|nd|rd|th|level|lvl))[)]?)?")]
        if level := self.take(r"(?:level|lvl|lv)\.?\s*(\d{1,2})|(\d{1,2})(?:st|nd|rd|th)?[\s-]*(?:level|lvl)"):
            level = int(level[1] or level[2])
            here = [value for _, what, value in spots if what == "class"]
            if len(here) == 1 and here[0][1] is None and (self.classes or self.level):  # "level 6 fighter / level 4 rogue"
                if len(self.classes) == 1 and self.classes[0][1] is None:
                    self.classes[0][1] = self.level
                here[0][1] = level
            else:
                self.level = level
        spots += [(hit, "job", job) for job in JOBS for hit in find(job.words)]
        spots += [(hit, "rank", level) for pattern, level in RANKS for hit in find(pattern)]
        self.ranked = self.ranked or next((singular(hit[0]) for hit in find(TITLES)), "")
        spots += [(hit, "sex", "") for hit in find(f"{WOMAN}|{MAN}")]
        if not spots:
            return
        first = min(spots, key=lambda s: s[0].start())
        color, more = self.before(first[0].start(), r"dark|shadow")
        self.scale = next((c for c in DRAGONS if c in color.split()), "")
        if color and first[1] in ("kind", "race", "sex"):  # "a red tiefling", but "a red wizard" is one in red
            self.skin = self.skin or color_of({"black": "very dark", "white": "pale", "very light": "pale"}.get(color, color), "Skin")
        else:
            self.tint = self.tint or color or ("black" if more else "")
        jobs = [(hit.end(), hit.end() - hit.start(), n) for n, (hit, what, _) in enumerate(spots) if what == "job"]
        if jobs and (not self.job or self.classes and any(what == "class" for _, what, _ in spots)):  # "Fighter 6, Blackguard 4" is a blackguard
            hit, _, self.job = spots[max(jobs)[2]]
            self.called = singular(hit[0])
        for hit, what, value in spots:
            if what in ("kind", "race"):
                setattr(self, what, getattr(self, what) or value)
            elif what == "class":
                if not (known := next((one for one in self.classes if one[0] == value[0]), None)):
                    self.classes.append(value)
                elif known[1] is None:  # "a bard, bard 5"
                    known[1] = value[1]
            elif what == "rank":
                self.rank = max(self.rank, value)
            self.blank(*hit.span())

    def is_somebody(self, piece):
        """Whether a piece is about somebody else: "his two guards", "a wolf", but not "the skills of a thief" """
        self.text = f" {piece} "
        begins = r"\s*(?:an?|the|his|her|its|their|two|three|four|five|six|some|\d+)\s+(?:(?!of\b)[\w'’-]+\s+){0,3}?"
        return bool(re.match(rf"{begins}(?:{beings(self.haks)})(?![\w'’-])(?!\s+(?:{BODY})\b)", self.text) or (hit := self.monster()) and re.fullmatch(begins, self.text[:hit[0].start()]))

    def monster(self):
        """(where, row) of the creature of the palette whose name is here, if it is none of the people: a goblin, a lizardfolk shaman, a red dragon"""
        words, named = list(re.finditer(r"[\w'-]+", self.text)), {}
        for row in self.creatures:
            if row["path"][0] != "NPCs":
                named.setdefault(row["path"][-1].lower(), row)
        beasts = {name.rsplit(" ", 1)[-1] for name, row in named.items() if row["path"][1:2] in (["Animals"], ["Insects"], ["Magical Beasts"])}
        for one, beast in zip(words, words[1:]):  # "two giant rats" were hill giants
            if re.fullmatch(LARGE, one[0]) and not self.text[one.end():beast.start()].strip() and f"{one[0]} {singular(beast[0])}" not in named and (row := named.get(f"dire {singular(beast[0])}")):
                self.kin = f"{one[0]} {singular(beast[0])}"
                return re.compile(re.escape(self.text[one.start():beast.end()])).search(self.text, one.start()), row
        for size in range(min(4, len(words)), 0, -1):
            for start in range(len(words) - size + 1):
                span = words[start].start(), words[start + size - 1].end()
                if size == 1 and words[start][0] == "giant" and (after := re.match(r"\s+([\w'-]+)", self.text[span[1]:])) and (singular(after[1]) in {*named, *beasts} or re.fullmatch(BEAST, after[1])):  # "a giant bat" is a bat
                    continue
                said = " ".join(self.text[span[0]:span[1]].split())
                own, said = said, as_the_palette(said)
                trades = "|".join((WOMAN, MAN, TITLES, *(job.words for job in JOBS), *(words for words, _ in RANKS)))
                if not re.sub(rf"\b(?:{trades})\b", "", said).strip() or re.search(rf"\b(?:{BODY})$", said):  # a bandit leader is one of the people, and red eyes are no beholder, the All-Seeing Eye
                    continue
                row = named.get(said) or named.get(singular(said))
                if not row and not re.search(rf"\b(?:{trades})$", said):  # "red dragon": the adult one
                    row = next((named[name] for name in sorted(named, key=lambda name: ("adult" not in name, len(name))) if re.search(rf"[^\W_] {re.escape(singular(said))}$", name) and len(said) > 3), None)  # "Rat - Small" only says which rat: a small girl was one
                    if not row and len(said) > 3 and len(kin := [name for name in named if re.fullmatch(rf"{re.escape(singular(said))} (?:{trades})", name)]) > 1:  # a lizardfolk: the game has a warrior, a shaman and a chieftain of them
                        row, self.kin = named[next((name for name in kin if name.endswith("warrior")), kin[0])], singular(own)
                if row and own != said:  # as the user calls them: they look for "the lizardman shaman" later
                    self.kin = singular(own)
                if row and re.fullmatch(rf"{BEAST}|(?:[\w-]+ )?(?:{HERDED})", said, re.I) and re.match(rf"\s+(?:{HANDLES})(?![\w'’-])", self.text[span[1]:], re.I):
                    continue  # a camel driver is no camel, and a horse trader no horse
                if row:
                    return re.compile(re.escape(self.text[span[0]:span[1]])).search(self.text, span[0]), row
        return None


LARGE = r"giant|huge|enormous|gigantic|monstrous"  # such an animal is one of the game's dire ones, if there is one of its kind
KNOWN_AS = (("lizard", "lizardfolk"), ("rat", "wererat"), ("fish", "sahuagin"), ("snake", "yuan-ti"), ("wolf", "werewolf"))  # a lizardman, two fish men -> what the palette of the game calls them


def as_the_palette(said):
    """What people call a creature as the palette calls it: "lizardman shaman" -> "lizardfolk shaman" """
    for theirs, ours in KNOWN_AS:
        said = re.sub(rf"\b{theirs}[ -]?(?:m[ae]n|wom[ae]n)\b", ours, said)
    return said


PLACED = r"at|by|near|beside|besides|behind|under|beneath|around|next to|in front of|on|onto|into|inside|outside|against|between|among|opposite|across|along|towards?|from|for|to"
IS_ONE = r"\b(?:who|that|which)(?:\s+(?:is|are|was|were|works?\s+as|became|becomes)|['’]s)\s|\bas\s+(?:an?|the)\s"  # "a dwarf from the hills who is a smith"


def who_ends(text):
    """Where the words end that say who somebody is. What they do and where they are comes behind that and names others: "two maids | offer cake to the guests", "a cook | for the king",
    "an old man | at the table" """
    place, ends = re.search(rf"(?<=[\w'’])\s+(?:(?:{PLACED})|(?:who|that|which)(?!\s+(?:is|are|was|were|has|have|had|wears?|holds?|carr\w+|looks?|can|knows?)\b))\s", text), []
    if place and text[:place.start()].strip() and not re.search(IS_ONE, text[place.start():]):
        ends.append(place.start())
    return min((*ends, *filter(None, (does_what(text, hit) for hit in re.finditer(rf"(?<![\w-])(?:{beings()})(?![\w'’-])", text)))), default=len(text))


def does_what(text, hit):
    """Where somebody ends whose deed is told behind them, or None. hit: of who it is"""
    rest = text[hit.end():]
    more = re.match(rf"\s+(?:{beings()})(?![\w'’-])(?!\s+(?:the|an?|his|her|its|their|this|that|each|every)\s)", rest)  # "two dwarf guards", but "a dwarf guards the door"
    does = not more and not re.search(IS_ONE, rest) and does_something(rest, "the" if text.split()[:1] == ["the"] else "a", hit[0].split()[-1])
    return hit.end() if does else None


# ---- the whole person --------------------------------------------------------------------------------------------
def spoken(sentence):
    """The sentence without what only asks for it, in the spelling of the tables"""
    text = " ".join(str(sentence).replace("’", "'").split())
    text = re.sub(ASKED, "", re.sub(r"[.!?;\s]+$", "", text), flags=re.I)
    return re.sub(r"[ ,]*\bplease\b", "", text, flags=re.I)


BEAST = (r"(?:(?!(?:with|in|on|of|and|an?|the|his|her|who|is)\b)[\w-]+ ){0,2}?(?:dragons?|wyrms?|wyverns?|drakes?|lions?|lioness|wol(?:f|ves)|bears?|snakes?|serpents?|vipers?|spiders?|scorpions?|ravens?|crows?|eagles?|falcons?|hawks?|owls?|birds?|boars?|bulls?|rams?|stags?|deer|"
         r"horses?|unicorns?|griff[io]ns?|gryphons?|phoenix(?:es)?|demons?|devils?|skeletons?|beholders?|medusas?|krakens?|panthers?|tigers?|leopards?|cats?|dogs?|hounds?|rats?|bats?|foxe?s?|fish(?:es)?|beasts?|angels?)"
         r"(?:(?:'s|s') (?:heads?|claws?|skulls?|faces?))?")
DRAWN = r"painted|drawn|embroidered|stitched|sewn|woven|engraved|etched|carved|printed|inked|emblazoned|depicted|burned|stamped|tattooed"
PICTURE = r"emblems?|crests?|sigils?|symbols?|signs?|pictures?|paintings?|images?|figures?|motifs?|patterns?|badges?|brooch(?:es)?|pendants?|amulets?|masks?|tattoos?|carvings?|statuettes?"
WORN_THERE = r"shields?|cloaks?|capes?|tabards?|surcoats?|armou?r|breastplates?|plates?|helmets?|helms?|hoods?|hats?|robes?|gowns?|dress(?:es)?|tunics?|shirts?|coats?|belts?|buckles?|banners?|flags?|staffs?|staves|blades?|hilts?|pommels?|swords?|axes?|bows?|gloves?|boots?|rings?"
ON_THEM = r"shoulders?|arms?|hands?|fists?|chest|back|neck|cheeks?|legs?|face|forehead|wrists?|gloves?"
HERDED = r"camels?|dromedar(?:y|ies)|goats?|sheep|pigs?|swine|cows?|cattle|ox(?:en)?|mules?|donkeys?|pon(?:y|ies)|pigeons?|doves?|chickens?|geese|goose|ducks?"
HANDLES = r"drivers?|herders?|herdsm[ae]n|traders?|dealers?|merchants?|sellers?|breeders?|trainers?|handlers?|keepers?|tamers?|catchers?|charmers?|hunters?|slayers?|riders?|wranglers?|thie(?:f|ves)|rustlers?|doctors?|owners?|farmers?|lad(?:y|ies)|boys?|girls?|m[ae]n|wom[ae]n"
PICTURED = tuple(re.compile(rf"(?:(?<![\w-])(?=\w)|(?=,)){pattern}(?![\w-])", re.I) for pattern in (  # what is drawn on something, or sits on somebody, is never the one who is meant. "keep" stays
    rf"(?:,|and|with|bearing|showing|has|having|carrying)\s+(?P<out>(?:an?|the|two|three|his|her|its)?\s*{BEAST}(?: (?:{DRAWN}))?(?: \w+ly)? (?:on|across|over|into|onto) (?:it|them|(?:his|her|its|their|the|each|both) (?:(?:left|right|bare|upper|lower) )?(?:{ON_THEM})))",
    rf"(?:,|and|with|bearing|showing|has|having|carrying)\s+(?P<out>(?:an?|the|two|three|his|her|its)?\s*{BEAST}(?: (?:{DRAWN}))?(?: \w+ly)? (?:on|across|over|into|onto)) (?P<keep>(?:his|her|its|their|the|an?|each|both) (?:[\w-]+ ){{0,3}}?(?:{WORN_THERE}))",
    rf"(?P<out>(?:{DRAWN}|decorated|adorned|marked|covered) with (?:an?|the|two|three|many)?\s*{BEAST})",
    rf"(?:{PICTURE}|heads?|skulls?|masks?) (?P<out>(?:of|like|showing|in the (?:shape|form) of) (?:an?|the|two|three)?\s*{BEAST})",
    rf"(?:eat|hunt|roast|skin|grill|carv|butcher|kill|slay|fear)(?:e?s|e|ing|ed)? (?P<out>(?:an?|the|some|two|three|four)?\s*(?:(?:roast(?:ed)?|grilled|fried|smoked|cold) )?{BEAST})",
    rf"(?P<out>{BEAST}) (?P<keep>(?:emblems?|crests?|sigils?|symbols?|motifs?|patterns?|badges?|tattoos?))"))


def without_pictures(text):
    """-> (the sentence without the beasts that are only drawn on something or sit on somebody, [those]). A noble "with a dragon painted on the shield" was a dragon"""
    called, colon, text = text.rpartition(":") if text.count(":") == 1 else ("", "", text)  # "Dragon Tattoo: a sailor" is a name
    seen, text = [], f" {text}"
    for pattern in PICTURED:
        while hit := pattern.search(text):
            seen.append(re.sub(r"^(?:,|and|with|bearing|showing|has|having|carrying)?\s*(?:(?:an?|the|his|her|its) )?", "", " ".join(hit[0].split())))
            text = text[:hit.start("out")] + text[hit.end("out"):]
    if seen:  # a joint that joins nothing any more
        text = re.sub(r",\s*(?=,|$)", "", re.sub(r"\s*\b(?:and|with|bearing|showing|has|having|carrying)\b\s*(?=,|$|\b(?:and|in|who|with)\b)", " ", text))
    return " ".join(f"{called}{colon} {text}".split()), seen


def lowered(text):
    """Small letters but for the names of things, and hints for what the cut would tear apart: "in his left hand", "red-haired" """
    text = wardrobe.fine("".join(piece if piece.startswith("«") else piece.lower() for piece in re.split(r"(«[^»]*»)", text)))
    for old, new in ((r"\b(?:(?:long|flowing|silk(?:en)?|sweeping|floor[- ]length),? )+(?=(?:(?!and\b|with\b|in\b|an?\b)[\w-]+ ){0,3}?robes?\b)", ""),  # every robe is
                     (r"\bgrey", "gray"), (r"armour", "armor"), (r"colour", "color"), (r"(?<=\w)-(?=(?:skinned|haired|bearded|eyed|colored|clad|robed|armored|winged|tailed|horned|cloaked|hooded|faced)\b)", " "),
                     (r"\s+(?:in|on) (?:(?:his|her|its|their|the|a) )?(left|right|off|other|main|one|each|both|either)?[ -]?hands?\b", lambda m: f" ‹{m[1] or ''}›"),
                     (r"(?<!tattoo)(?<!tattoos)(?<!tattooed)(?<!scar)\s+(?:on|at|over|around|across|by) (?:his|her|its|their|the) (?:back|head|belt|side|hips?|waist|shoulders?|neck|feet|fingers?|arms?|chest|body)\b", "")):
        text = re.sub(old, new, text)
    return text


def unfolded(text, is_thing):
    """Sentences for those who write a list: "race: elf, hair: long, red, cloak: blue" is an elf, long red hair, blue cloak"""
    parts = re.split(rf"(?:^|\s*[,;.]\s*|\s+and\s+)({'|'.join(LABELS)})\s*:\s*", text, flags=re.I)
    if len(parts) < 3:
        return text
    out = [parts[0].strip()]
    for label, value in zip(map(str.lower, parts[1::2]), parts[2::2]):
        value, what = value.strip(" ,;."), LABELS[next(k for k in LABELS if re.fullmatch(k, label))]
        first, rest = re.match(r"(.*?)((?:\s+with\b|\s+and\s+(?:with|an?|his|her)\b|\s*[,;]).*)?$", value, re.S).groups()
        while what in ("hair", "beard", "skin") and rest and (more := re.match(rf"\s*,\s*(?:and\s+)?((?:(?:{HOW}|[\w-]+)\s*)+?)(?=,|$)", rest)) and all(re.fullmatch(HOW, w) or w in shades() for w in more[1].lower().split()):
            first, rest = f"{first} {more[1].strip()}", rest[more.end():]
        if re.fullmatch(r"none|no|nothing|-+|n/a", first, re.I):
            out.append(f"no {what}{rest or ''}" if what else rest or "")
        elif re.fullmatch(r"yes|true", first, re.I):
            out.append(f"{what}{rest or ''}")
        elif what in ("called", "level", "worships"):
            out.append(f"{what} {value}")
        elif not what or re.search(rf"\b{what}", first, re.I) or is_thing(first.lower()):
            out.append(value)
        else:
            out.append(f"{first} {what}{rest or ''}")
    return ", ".join(piece for piece in out if piece)


def number_in(text):
    """(3, "human guards") of "three human guards" """
    words = "|".join(sorted(NUMBERS, key=len, reverse=True))
    if hit := re.match(rf"(?:({words})|(\d{{1,2}}))\s+(?!level|lvl|st\b|nd\b|rd\b|th\b)", text):
        return min(12, NUMBERS.get(hit[1]) or int(hit[2] or 1)), text[hit.end():]
    return 1, text


SOME = 3  # of whom no number was said


def is_several(text):
    """Whether words are about more than one, without a number: "loyal servants with trays", "the townsfolk", but not "a walrus" or "a priestess" """
    head = re.split(r"[,.;:\"“”]|\s(?:with(?:out)?|in|of|who|that|which|[a-z]+ing)(?!\w)", text[:who_ends(text)].strip(), maxsplit=1)[0].strip()
    last = head.split()[-1].lower() if head else ""
    if re.fullmatch(r"(?:\w*(?:folk|people)|gentry|children|men|women|gentlemen|\w+(?:smen|swomen|kmen))", last):
        return True
    one = rf"(?<![\w-])(?:{beings()}|{groups.COMPANIONS}|(?:{groups.PEOPLES})s?)$"
    return bool(last) and singular(last) != last and bool(re.search(one, head, re.I) and re.search(one, f"{head[:-len(last)]}{singular(last)}", re.I))


def known(look):
    """-> (the words that are a color, [the others])"""
    words = look.replace("grey", "gray").split()
    colored = [w for n, w in enumerate(words) if w in shades() and (w != "royal" or words[n + 1:n + 2] == ["blue"]) or re.fullmatch(r"#[0-9a-f]{6}", w)]  # royal clothes are of any color
    return color_of(" ".join(colored)), [w for w in words if w not in colored and not re.fullmatch(IDLE, w)]


WIG = re.compile(r"\b(?:(?P<joint>in|with|wearing|wears|has|under)\s+)?(?:an?|his|her|their|the)\s+(?P<how>(?:(?!(?:and|with|in)\b)[\w-]+\s+){0,3}?)wigs?(?![\w'’-])", re.I)
ONE_EYE = re.compile(r"\b(with|has|and)\s+(?:only\s+)?(?:one|a single|a missing|a blind)\s+eye(?![\w'’-])(?!\s+(?:on|open|closed|half)\b)", re.I)


def in_hair(hit):
    """"with white curly hair" for "with a white wig" """
    how = re.sub(r"\bpowdered\b", "white", hit["how"], flags=re.I).strip()
    how += " curly" * (not re.search(r"\b(?:curl\w*|straight|long|short|braid\w*)\b", how, re.I))
    return f"{'with ' if hit['joint'] else ''}{how.strip()} hair"


def in_years(text):
    """What a number of years says, as a word: "a ten year old boy" was an old man called Old. Up to thirteen it is a child, from sixty on somebody old, and between them it can't be seen"""
    def said(hit):
        years = AGES.index(hit["years"].lower()) if hit["years"].lower() in AGES else int(hit["years"]) if hit["years"].isdigit() else 60 if re.match("sixty|seventy|eighty|ninety", hit["years"], re.I) else 40
        before, next_ = hit["before"] or "", (re.match(r"[\w-]+", hit["after"]) or [""])[0]
        if years > 13:
            return f"{before}{'old ' if years >= 60 and next_ else 'an old person' * (years >= 60 and not before)}{hit['after']}"
        if re.fullmatch(LITTLE, next_, re.I):
            return before + hit["after"]
        noun = next_ and not re.fullmatch(BESIDES, next_, re.I)
        return f"{before or ('' if noun else 'a ')}child{' ' if hit['after'] else ''}{hit['after']}"
    return re.sub(rf"(?P<before>(?<![\w-])an?\s+)?(?<![\w-])(?P<years>\d+|{'|'.join(AGES)}|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:[- ]\w+)?)[- ]years?[- ]old\b\s*(?P<after>[\w-]*)", said, text, flags=re.I)


class Sentence:
    """Puts together what the reader found: all that is said, and for what is not said something that fits"""
    def __init__(self, sentence, items, creatures, files, haks=(), given="", there=None, home=True, meant=None):
        self.read, self.haks, self.files, self.rules = Reader(items, creatures, files, haks), haks, files, levels.Rules(haks)
        self.there, self.sentence = there or {}, " ".join(str(sentence).split())
        self.meant = meant or (lambda alike: next(iter(alike), ""))  # of those who were made from the same words
        sentence, self.ride = riding.taken(sentence)
        self.on_foot, sentence = bool(riding.GETS_DOWN.search(sentence)), riding.GETS_DOWN.sub("", sentence)
        said, pictures = without_pictures(in_years(spoken(sentence)))
        said, wig = WIG.subn(in_hair, ONE_EYE.sub(lambda hit: f"{'and' if hit[1].lower() == 'and' else 'with'} an eye patch", said))
        self.read.unused += pictures
        name, text = name_in(unfolded(said, self.read.thing_in), self.read.thing_in, haks)
        if not name and not given and (begins := re.match(rf"\s*({groups.NAME})\s+((?:in|with|has|is|wearing|who)\s.*)$", text, re.S)) and self.known_as(begins[1]) and not all(map(plain, begins[1].split())):
            name, text = begins[1], begins[2]  # "Lia in a green dress" is the Lia who is there, and no second one
        self.text, self.guess = lowered(text), ""
        self.many, self.text = number_in(re.sub(ASKED, "", self.text))
        self.text = ONE_OF_THEM.sub("a ", self.text) if self.many == 1 else self.text
        if not given and not name and self.many == 1 and is_several(self.text):  # "his loyal servants" were a single one
            self.many = SOME
            self.guess = f"no number was said, so they are {SOME}: 'two' or 'six' before the word makes as many"
        if given and self.many > 1 and re.search(rf"(?<!\w){re.escape(given.split()[-1])}(?!\w)", self.text, re.I):
            given = each_of(given, self.many)
        self.name, self.told, self.seed, self.heads = given or name, [self.guess] if self.guess else [], self.text, ""  # heads: the words that say who it is
        self.told += ["the game knows no wigs, so it is their own hair that looks so"] * bool(wig)
        self.beyond, self.able = [], {}  # what they do, and where they are; {"Strength": 18}
        self.code = self.known_as(self.name) or self.known_as(spoken(sentence))
        self.old = self.there.get(self.code)
        if self.old and not given and self.is_another(name, text):
            self.code, self.old = "", None
        self.new_name = name if self.old and given and name[:1].isupper() and not self.known_as(name) else ""  # "called Martha", said about Marta
        self.whole = lowered(in_years(text if self.old else f"{given or name} {sentence}"))
        self.only = bool(self.old) and self.known_as(spoken(sentence)) == self.code  # nothing but its name
        if not self.only:
            self.pieces()
            if home and not self.old and not self.read.beast:
                self.at_home()

    def is_another(self, name, text):
        """"Fisherman: a man in overalls" and "Fisherman: a woman in a shirt" are two people, for that is what they do and no name. Without this the second made a woman of the first"""
        if not name or not re.fullmatch(rf"(?:{beings(self.haks)})", name.strip(), re.I) or not re.match(r"\s*(?:an?|one|another)\s", text, re.I):
            return False
        if self.sentence.lower() == str(self.old.get("Comment", "")).partition(MARK)[2].lower().strip():
            return not self.meant([self.code])
        said = next((female for female, words in ((1, WOMAN), (0, MAN)) if re.search(rf"(?<![\w-])(?:{words})(?![\w-])", text, re.I)), None)
        return "Gender" not in self.old or said is not None and said != int(self.old["Gender"])  # one of the same call has none yet

    def first_name(self):
        """"Marta" of "Cook Marta", "Old Marta" and "Marta the Bold", "John" of "John Garcia": the first word of a name that is no trade, no rank and no age. "" for a guard from Luskana"""
        begins = re.match(groups.NAME, re.sub(ASKED, "", self.sentence, flags=re.I))
        words = re.findall(r"[^\W\d_][\w'’-]*", re.split(r"\s(?:of|from|at|in|with)\s", self.name or (begins[0] if begins else ""))[0])
        ranks = "|".join(said for said, _ in RANKS)
        return next((word for word in words if not re.fullmatch(rf"(?:the|an?|{OLD}|{YOUNG}|{STOUT}|{ranks}|{beings(self.haks)})", word, re.I)), "")

    def known_as(self, name):
        """The file name of the creature of the module that has this name or file name, or "" """
        name = re.sub(r"^(?:the|an?) (?=.)", "", " ".join(str(name).lower().split()))
        return next((code for code, fields in self.there.items() if name and name in (code, re.sub(r"^(?:the|an?) (?=.)", "", called(fields).lower()))), "")

    def pieces(self):
        read = self.read
        self.able = {(hit[1] or hit[4]).title(): int(hit[2] or hit[3]) for hit in ABLE.finditer(self.text)}
        self.text = DIMLY.sub(lambda hit: DIM[hit[1]], hair_listed().sub(lambda hit: hit[0].replace(",", ""), ABLE.sub(" ", self.text)))
        if foe := FOE.search(self.text):  # what stands behind "who" is cut off, for it is a deed
            read.side, self.text = "Hostile", f"{self.text[:foe.start()]} {self.text[foe.end():]}"
        self.text = re.sub(r"(?<=[\w'’])\s+(?=not (?:hostile|aggressive)\b)", ", ", self.text)  # "two trolls with clubs not hostile", once what stood between is taken out
        for joint, piece in cut(self.text):
            last = read.things[-1] if read.things else None
            if not piece:
                continue
            if joint and (does := re.search(rf"\s+(?:{groups.DEEDS})(?:e?s)?{groups.END}.*$", piece)) and not read.thing_in(piece) and read.thing_in(piece[:does.start()].strip()):  # "a queen in a golden gown plays the same scene"
                self.beyond, read.unused, piece = [*self.beyond, does[0].strip()], [*read.unused, does[0].strip()], piece[:does.start()].strip()
            if thing := read.thing_in(piece):
                if joint.startswith("and") and last and last.what == "clothes" and last.look and not last.extras and thing.kind in WORN and color_of(thing.look):  # "in red and black armor"
                    thing.look, thing.extras = last.look, [f"{thing.look} trim"]
                    read.things.pop()
                elif last and last.kind == thing.kind == "tunic" and wardrobe.cut_for(both := f"{last.look} {last.what} and {thing.look} {thing.what}"):  # "in a white shirt and a brown vest"
                    thing.look, thing.what, thing.extras = "", " ".join(both.split()), last.extras
                    read.things.pop()
                read.things.append(thing)
            elif re.search(r"\b(?:in|wear\w*)$", joint) and color_of(piece):
                read.things.append(Thing("clothes", color_of(piece), "", "clothes"))
            elif last and last.kind in WORN and joint in ("and", "") and color_of(piece):
                last.extras.append(f"{color_of(piece)} trim")
            elif self.heads and (re.match(r"with\b|holding|carrying", joint) and read.is_somebody(piece) or re.search(r"\b(?:who|that|which)$", joint) and not re.search(IS_ONE, f"who {piece} ")):  # "a ranger with a wolf" is no wolf, "an orc who serves the wizard" no wizard
                read.unused.append(piece)
                self.beyond.append(piece)
            elif not read.adds_to(piece):
                for word, noun in (("armored", "armor"), ("robed", "robe"), ("cloaked", "cloak"), ("uniformed", "uniform")):  # "a black armored knight"
                    read.text = f" {piece} "
                    if found := read.colored(word, "Cloth 1", r"heavily|lightly"):
                        read.things.append(Thing(noun, " ".join([*found[2], found[1]]).strip(), "", noun))
                        piece = read.text
                read.describe(piece)
                who = who_ends(f" {piece} ") - 1
                self.heads = self.heads or piece[:who].strip()
                self.beyond += [piece[who:].strip()] if piece[who:].strip() else []
        if not self.old and not read.kind and not read.beast and re.search(rf"(?<![\w-])(?:{KINDS['Ghost'].words})(?![\w-])", self.name, re.I):  # "the ghost of the miller: a pale old man"
            read.kind = "Ghost"
        if not self.old and not read.tags & {"old", "young"}:  # Old Marta
            read.tags |= {tag for tag, pattern in (("old", OLD), ("young", YOUNG)) if re.search(rf"(?<![\w-])(?:{pattern})(?![\w-])", self.name, re.I)}

    def at_home(self):
        """What the user's world says of people like this one, such as "guards wear black and silver", as far as the sentence leaves it open. What speaks of fewer people counts more"""
        words, out = worlds.contents(self.text), []
        for who, does, what, line in worlds.now().sentences("people"):
            everybody, named = worlds.EVERYBODY.match(who), worlds.contents(who) - SOFT
            hit = next(((job, one) for job in JOBS if (one := re.fullmatch(rf"(.* )?(?:{job.words})", who, re.I))), None)
            fits = hit[0] is self.read.job and worlds.contents(hit[1][1] or "") - SOFT <= words if hit else named <= words
            if (everybody or fits) and does in JOINTS:
                like = Sentence(f"somebody, {JOINTS[does]}{what}", self.read.items, self.read.creatures, self.files, self.haks, home=False).read
                out.append((0 if everybody else 1 + len(named), like, who, line))
        for _, like, who, line in sorted(out, key=lambda one: -one[0]):
            if got := self.taken_from(like):
                worlds.took(line, f"{' and '.join(got)} of {who.lower()}")

    def taken_from(self, like):
        """Takes from another reader what this one heard nothing of -> [what that is]"""
        read, got = self.read, []
        group = lambda thing: "clothes" if thing.kind in WORN else thing.kind
        mine = {group(thing): thing for thing in read.things}
        for thing in like.things:
            kind = group(thing)
            if read.without & OFF.get("armor" if kind == "clothes" else kind, set()):
                continue
            if kind not in mine:
                read.things.append(thing)
            elif kind == "clothes" and known(thing.look)[0] and not known(mine[kind].look)[0] and not mine[kind].extras:  # "in armor": in that of their colors
                mine[kind].look, mine[kind].extras = f"{known(thing.look)[0]} {mine[kind].look}".strip(), thing.extras
            else:
                continue
            got.append(kind)
        if (like.race or like.kind) and not (read.race or read.kind or read.subrace):
            read.race, read.kind, read.subrace = like.race, like.kind, like.subrace
            got.append("race")
        for name in ("skin", "hair", "tattoo", "deity", "side", "wings", "tail"):
            if getattr(like, name) and not getattr(read, name):
                setattr(read, name, getattr(like, name))
                got.append({"side": "faction"}.get(name, name))
        beardless = re.search(rf"(?<![\w-])(?:{WOMAN})(?![\w-])", self.whole) or read.race == "Elf"
        if (styled := like.tags - {"old", "young"} - (faces.BEARDS if beardless else set())) and not read.tags:
            read.tags |= styled
            got.append("looks")
        return list(dict.fromkeys(got))

    # ---- who ------------------------------------------------------------------------------------------
    def settle(self):
        """-> Person"""
        read, old = self.read, self.old
        kind = KINDS.get(read.kind)
        fresh, people = not old, not read.beast and (not old or wardrobe.body(old, {}, self.haks)[1] or int(old.get("Race", 99)) <= 6)
        letters = lambda name: re.sub(r"[\W_]", "", name.lower())  # the tables of the game write "Half-orc", "Half_Orc" and "HalfOrc"
        was = next((name for name in RACES if old and letters(name) == letters(levels.race_name(int(old.get("Race", 6)), self.rules))), "")
        self.race = read.race if kind and kind.race == "Human" and read.race else kind.race if kind else read.race or was or "Human"
        look = wardrobe.body(old, {}, self.haks)[0] if old and people else ""
        look = next((name for name in LETTER if letters(name) == letters(look)), look)
        grown = re.search(r"(?<![\w-])(?:grown(?:[ -]?up)?|adult|(?:wo)?m[ae]n)(?![\w-])", self.text, re.I)
        if look in LETTER and not kind and read.race and was == self.race and (look == self.race or not grown):
            read.race = ""  # "Bodo: a halfling man in a red tunic" got another head, once there was a Bodo: a race said once more is no wish for anything
        self.build = look if look in LETTER and not kind and (not read.race or look == "Halfling" and childs_word(old, self.haks) and not grown) else self.race  # whose body it is: a child has that of a halfling, and keeps it
        self.known = bool(old and kind and titled(read.kind or read.subrace) and titled(read.kind or read.subrace) == str(old.get("Subrace", "")))  # and so is "a drow" of a drow
        whole = self.whole
        for part in self.beyond:  # "a bard sings for the queen" is no woman because of her, but "a bard sings her song" is one
            whole = whole.replace(part, " ".join(re.findall(r"(?<![\w-])(?:he|she|his|hers?(?=\s+\w))(?![\w-])", part)), 1)
        named = rf"|\s*(?:[\w'’-]+\s+){{0,2}}?{re.escape(self.first_name().lower())}(?![\w-])" if self.first_name() else ""
        whole = re.sub(rf"^((?:[^:.,;]{{1,40}}:{named})?\s*)(?:his|her)\s+(?=[\w-])", r"\1", whole, flags=re.I)  # "Pim: her son" and "her son Pim" are no woman: "her" is somebody else there
        said = [(m.start(), female, m[0]) for female, words in ((True, WOMAN), (False, MAN)) if (m := re.search(rf"(?<![\w-])(?:{words})(?![\w-]|['’]s?\s+(?:daughter|son|wife|widow|husband|mother|father|sister|brother|child)s?\b)", whole))]  # "a king's daughter" was a man
        said = said or [(0, True, "") for _ in re.findall(r"(?<![\w-])(?:mermaids?|sirens?)(?![\w-])", whole)[:1]]  # what she is called says it
        said = said or [(0, True, "woman") for t in read.things if t.kind == "dress" and not old]
        if not old and not said and re.fullmatch(LADIES, self.first_name(), re.I):
            said = [(0, True, "")]
        self.female = min(said)[1] if said else bool(old and int(old.get("Gender", 0)))
        self.sexed, values = bool(said), {}
        kid = ""
        if fresh and people and not kind and (read.job or read.classes) and self.is_called_child():
            code = "nw_femalekid01" if self.female else "nw_malekid01"
            kid, self.build = next((code for r in read.creatures if r["resref"].lower() == code), ""), "Halfling"
            self.told.append(f"{'they have' if self.many > 1 else 'she has' if self.female else 'he has'} the body of a halfling, which is as tall as a child")
        if not old and not read.job and not read.classes and not read.beast and (hit := self.is_called_child()):  # the game has models of its own for them
            code = "nw_femalekid01" if self.female else "nw_malekid01"
            read.beast = next((r for r in read.creatures if r["resref"].lower() == code), None)
            if read.beast and re.search(OF_THE_GAME, self.whole):  # one whole model, on which no hair and no clothes can be changed
                people = False
                read.unused = [rest for one in read.unused if (rest := " ".join(re.sub(rf"{OF_THE_GAME}|\b(?:the|game['’]?s?|own|original)\b", " ", one, flags=re.I).split()))]
            else:  # a girl in a red dress was a woman. A halfling's body has the size of a child
                kid, read.beast, self.build, read.called = code if read.beast else "", None, "Halfling", singular(re.sub(r"children$", "child", hit[0].split()[-1].lower())) if read.beast else "child"
                self.told.append(f"{'they have' if self.many > 1 else 'she has' if self.female else 'he has'} the body of a halfling, which is as tall as a child"
                                 + (f". The game's own {'girl' if self.female else 'boy'}, a whole model without other clothes or hair, comes with \"the game's own {'girl' if self.female else 'boy'}\"" if kid else ""))
            read.unused = [rest for one in read.unused if (rest := " ".join(re.sub(rf"(?<![\w-])(?:{CHILD}|play(?:s|ing)?)(?![\w-])", " ", one).split()))]  # who they are, and what children do
        title = self.new_name or self.titled()
        if fresh or self.new_name:
            values |= {"First Name": title} | ({"Last Name": ""} if read.beast or old else {})
        templated = read.kind in TEMPLATES
        if people and (fresh or kind or read.race):
            values |= {"Race": self.race, "Appearance": self.build}
        values |= self.able  # what is said counts, whatever the class would give
        if templated:
            values |= {"Template": f"Half-Dragon, {self.scales()}" if read.kind == "Half-Dragon" else read.kind}
            values.pop("Race", None)
        if people and (fresh or self.female != bool(int(old.get("Gender", 0)))):
            values["Gender"] = "Female" if self.female else "Male"
        if people and read.stout:
            values["Phenotype"] = "Large"
        if (sub := titled(read.kind or read.subrace)) and not templated:
            values["Subrace"] = sub
        if read.deity:
            values["Deity"] = read.deity
        classes = self.classes(values)
        if people:
            values |= self.looks(kind, fresh)
        elif colored := [f"{color} {what}" for what, color in (("skin", read.skin), ("hair", read.hair), ("tattoos", read.tattoo)) if color]:
            self.told.append(f"{', '.join(colored)}: not possible in the toolset, for it is one whole model. make_monster without a model repaints one")
        elif fresh and read.beast and (coat := next((one for one in read.unused if color_of(one) and self.stands_before(one, title.lower(), read.called, *(name[-1] for name in (title.lower().split(), read.beast["path"][-1].lower().split())))), "")):  # "a brown wolf"
            read.unused.remove(coat)
            near = list(dict.fromkeys(row["path"][-1] for row in read.creatures if row["path"][:-1] == read.beast["path"][:-1] and row["path"][-1] != read.beast["path"][-1]))
            self.told.append(f"{coat!r}: the game has this one in a single coat, for it is one whole model" + (f". Beside it in the palette: {', '.join(near[:8])}" if near else "") + ". make_monster without a model repaints one")
        values |= self.on_a_horse(people, title)
        values |= classes
        if side := read.side or (read.job.side or "Commoner" if fresh and not read.beast and read.job else "Commoner" if fresh and not read.beast else ""):
            values["Faction"] = side
        if values.get("Subrace") == "Ghost":  # ghosts.py
            self.told.append("in the game one sees through " + ("them" if self.many > 1 or not self.sexed else "her" if self.female else "him"))
        if fresh and not read.beast and not kid:  # a child has both from the game's own one
            values |= self.picture_and_voice(kind)
        elif people and old:
            values |= self.picture_again()
        self.pack, self.away = [], []  # what it carries, and which weapons these are
        wears = self.wears(fresh and not read.beast)
        values |= {"Add Items": ", ".join(self.pack)} if self.pack else {}
        base = "" if old else kid or read.beast["resref"] if kid or read.beast else "nw_comfemale" if self.female else "nw_commale"
        note = str(old.get("Comment", "")) if old else ""
        if fresh:
            code = wardrobe.code_of(title, set(self.there) | {n[:-4] for n in self.files if n.endswith(".utc")})
            values["Tag"] = code.upper()
        values["Comment"] = f"{note} | {self.sentence}" if note else MARK + self.sentence
        if self.many > 1 and people and is_mixed(self.text, title) and not is_name(title, self.sentence, self.haks):
            self.told.append(f"placed, the {self.many} are {'boys and girls' if self.is_small() else 'men and women, young and old'}, each with a face of their own{'' if read.things else ' and clothes of their own'}; say {"'boys' or 'girls'" if self.is_small() else "'men' or 'women'"} for only these")
        inner = [word for one in read.unused for word in one.split() if re.fullmatch(CHARACTER, word)]  # "his loyal servants" had a word that was "not used", as if something were missing
        if inner:
            read.unused = [" ".join(word for word in one.split() if word not in inner) for one in read.unused]
            self.told.append(f"{', '.join(map(repr, dict.fromkeys(inner)))} can show only in what {'they say' if self.many > 1 else 'is said'}")
        own = {*str(title).lower().split(), *(("dead",) if read.kind == "Ghost" else ())}  # "Berta: a baker. Berta bows"
        unused = [" ".join(word for word in one.split() if word.lower() not in own) for one in read.unused]
        return Person(code if fresh else self.code, title, base, values, wears, self.many, [*self.told, *dict.fromkeys(read.instead)], [one for one in unused if one])

    def on_a_horse(self, people, title):
        """The body of a rider and the horse, which is a tail for the game -> {setting: value}"""
        heavy = self.read.stout or int((self.old or {}).get("Phenotype", 0)) in (2, 5)
        if self.on_foot and self.old and riding.rides(self.old):
            return {"Phenotype": "2" if heavy else "0", "Tail": "0"}
        if not self.ride:
            return {}
        if not people:
            self.told.append(f"no horse: {title} is one whole model, and the game has the bodies of riders only for the peoples that players can be")
            return {}
        horse, told = riding.horse(self.ride, self.seed)
        self.told += [f"rides {riding.told(horse)}{'' if self.many < 2 else ', and the others have horses of their own'}{f': {told}' if told else ''}"]
        return {"Phenotype": riding.LARGE if heavy else riding.NORMAL, "Tail": horse}

    def again(self):
        """-> Person, if it is there already: only its name was said, or a sentence from which somebody was made before. Else None"""
        if not self.only and not (self.name and self.old):
            before = lambda fields: " ".join(str(fields.get("Comment", "")).partition(MARK)[2].lower().split())
            alike = [code for code, fields in self.there.items() if before(fields) == self.sentence.lower()]
            if not (code := self.meant(alike)):
                self.seed += f"\n{len(alike)}" if alike else ""  # another one with the same clothes, but with a face of their own
                return None
            self.code, self.old = code, self.there[code]
        elif not self.only:
            return None
        return Person(self.code, self.now(), "", {}, [], self.many, [], [], True, self.only)

    def now(self):
        """How the one is called that gets changed"""
        return called(self.old) if self.old else ""

    def titled(self):
        """Its name: the one that was given, or what it is"""
        read = self.read
        if self.old:
            return self.now()
        if self.name:
            return titled(re.sub(r"^(?:the|an?) (?=.)", "", self.name)) if self.name == self.name.lower() else self.name
        what = (read.kind or read.subrace or ("" if read.race in ("", "Human") else read.race)).lower()
        kin = re.search(rf"(?<![\w-])(?:{KIN})(?![\w'’-])", self.heads, re.I)  # his wife is a wife, and no woman
        does = read.called or next((name for name, _ in read.classes), "").lower() or (singular(kin[0].lower()) if kin else "woman" if self.female else "man" if self.sexed else "")
        if read.beast:
            what, does = "child" if self.many > 1 and not self.sexed and read.beast["resref"].lower() in crowds.KIDS else read.kin or read.beast["path"][-1].lower(), read.called
            what = f"ghost {what}" if read.kind == "Ghost" else what
        elif re.search(rf"(?<!\w)(?i:{TITLES}) (?:{'|'.join(re.escape(titled(one)) for one in read.unused) or '(?!)'})(?!\w)", self.sentence):
            pass  # "Captain Elsbeth in full plate": that is a name, and understood() finds it
        elif does in ("", "man", "woman") and (word := next((one for one in read.unused if not re.search(rf"(?<!\w)(?:{WOMAN}|{MAN}|{CHILD}|people|folk) {re.escape(one)}(?!\w)", self.heads, re.I) and (one in self.heads or one in self.heads.replace("old ", "")) and (not what or self.heads.endswith(f"{what} {one}"))), "")):  # "a mermaid", "a lazy usher", "a wise old advisor": nobody knew the word, but that is who it is
            if animal := nearest.gap_of(word, gaps=nearest.ANIMALS):  # "a black cat" was a man of that name
                raise ValueError(f"{nearest.in_words(animal, {row['path'][-1].lower() for row in read.creatures})} A model of your own can be one: guide('new_monsters'). Nothing was made")
            read.unused.remove(word)
            self.told.append(f"{word!r} is only its name. What it looks like and wears, say in other words")
            named = " " in word and re.search(rf"(?<!\w){re.escape(titled(word))}(?!\w)", self.sentence)  # Usher Thomas is no Thoma
            what, does = f"{what} {word if named else singular(word)}".strip(), does if re.search(r"(?:ly|y|ed|ful|ous|ish|ing|less)$", word) or re.search(rf"\b{re.escape(word)} (?:[\w-]+ )*?(?:wo)?man\b", self.heads) else ""  # "a tall dark-skinned woman" is a Tall Woman
        elif does not in ("", "man", "woman") and read.kind != "Ghost" and (word := next((one for one in read.unused if not any(re.fullmatch(CHARACTER, w) or w in NO_NAMES for w in one.split()) and self.stands_before(one, f"{what} {does}".strip(), does)), "")):  # "a storm knight", "a silk merchant"
            read.unused.remove(word)
            self.told.append(f"{word!r} is only in its name. What it looks like and wears, say in other words")
            what = f"{word} {what}".strip()
        elif not what and (not does and not read.ranked or does in ("man", "woman") and re.search(BOTH, self.text)):
            what, does = "commoner" if does or re.search(r"\b(?:people|persons|living)\b", self.text) else "stranger", ""
        return titled(" ".join(filter(None, ("old" if "old" in read.tags and not read.called else "", read.tint if read.called else "", what, does, read.ranked if read.ranked not in f"{what} {does}" else ""))))

    def stands_before(self, word, *trades):
        """Whether a word nobody knew stands right before what somebody is, among the words that say who it is"""
        hit = re.search(rf"(?<![\w-]){re.escape(word)}\s+(.+)$", self.heads)
        return bool(hit) and singular(hit[1].strip()) in trades

    def classes(self, values):
        """{"Classes": ..., "Alignment": ...}"""
        read, rules, out = self.read, self.rules, {}
        own = [list(c) for c in read.classes]
        level = read.level or read.rank or (read.job.level if read.job else 0)
        if not own and (self.old or read.beast):
            return {"Classes": str(read.level)} if read.level else {}
        if not own:
            fights = any(t.kind in ("weapon", "shield", "armor") and not re.search(r"staff|club|dagger|knife|sickle|cane|(?:walking )?stick", t.what) for t in read.things)
            own = [[read.job.cls if read.job else "Fighter" if fights else "Commoner", None]]
            if own[0][0] == "Commoner" and read.kind in ("Vampire", "Half-Fiend", "Half-Celestial", "Half-Dragon"):
                own, level = [["Fighter", None]], level or 8
        rows = [rules.find(name.lower()) for name, _ in own]
        if len(own) == 1 and own[0][1] is None:
            if rules.special(rows[0]):  # "a level 10 blackguard" has ten levels in all
                creature = load_gff(found_file("nw_commale.utc", self.haks)[0])[0]
                first = levels.plan(f"{own[0][0]} 1", creature, self.haks, {k: v for k, v in values.items() if k == "Race"}).levels[:-1]
                before = sum(n for _, _, n in first)
                own = [*([name, n] for name, _, n in first), [own[0][0], max(1, (level or DEVOUT) - before)]]
                rows = [rules.find(name.lower()) for name, _ in own]
            else:
                own[0][1] = level or (1 if own[0][0] == "Commoner" else WHOLE)
        elif open_ := [c for c in own if c[1] is None]:
            rest = (level or WHOLE * len(own)) - sum(c[1] or 0 for c in own)
            for n, c in enumerate(open_):
                c[1] = max(1, rest // len(open_) + (n < rest % len(open_)))
        out["Classes"] = ", ".join(f"{name} {n}" for name, n in own)
        self.levels = own
        law, good = read.align
        good = good or ("evil" if read.job and "evil" in read.job.roles or read.kind in ("Half-Fiend", "Vampire") else "")
        if law or good:
            allowed = rules.alignments(rows)
            wanted = {w for w in (law.replace("true", "neutral"), good) if w}
            fits = [name for name in allowed if (not law or name.lower().startswith(law) or law == "neutral" and name == "True Neutral") and (not good or name.lower().endswith(good))]
            if fits:
                out["Alignment"] = min(fits, key=lambda name: (name.count("Neutral") == 0, name))
            elif read.align != ("", ""):
                read.unused.append(" ".join(sorted(wanted, reverse=True)))
                self.told.append(f"{' and '.join(name for name, _ in own)} can only be {', '.join(allowed)}")
        return out

    # ---- how it looks ------------------------------------------------------------------------------------------
    def scales(self):
        """The color of the dragon in a half-dragon"""
        return next((c.title() for c in DRAGONS if c in (self.read.scale or self.read.skin or self.read.tint or "red").split()), "Red")

    def looks(self, kind, fresh):
        read, out = self.read, {}
        usual = dict(kind.values) if kind and not self.known else {}
        tags = set(read.tags) | set(kind.head.split() if kind and not self.known else ())
        for gone, tag in (("horn", "horns"), ("hood", "hood"), ("hat", "hat"), ("fang", "fangs"), ("eyepatch", "eyepatch")):
            if gone in read.without:
                tags.discard(tag)
        tags |= {"bald"} if "hair" in read.without else set()
        tags |= {"shaven"} if read.without & {"beard", "mustache", "moustache"} else set()
        if "bald" in tags and read.tags & faces.STYLES:  # "a deep gnome with long hair"
            tags.discard("bald")
        if fresh and self.race == "Dwarf" and not self.female and not tags & {*faces.BEARDS, "shaven"}:
            tags.add("beard")
        styled, body = tags - {"hair", "young"}, f"p{'f' if self.female else 'm'}{LETTER[self.build]}{2 if read.stout else 0}"
        if read.head is not None:
            out["Head"] = read.head
        elif fresh or kind and not self.known or read.race or self.female != bool(int(self.old.get("Gender", 0))) or styled - {"old"}:
            there = heads_there(body, self.haks) or heads_there(f"{body[:3]}0", self.haks)
            if self.is_small() and body in faces.YOUNG:  # a child: hair that these have not is grown on them
                there = [n for n in faces.YOUNG[body] if not there or n in there] or there
                self.told += ["NOT bald: the game has no bald head for a child, so the hair stays"] * ("bald" in tags)
            out["Head"] = faces.head(body, tags - {"young"}, self.seed, there)
            self.head_words = " ".join(faces.words_of(body, out["Head"]))
        if "Head" in out:
            has = faces.table_of(faces.HEADS[f"{body[:3]}0"]).get(str(out["Head"]), frozenset())
            read.unused += [read.dressed_heads.pop(tag, tag) for tag in sorted(read.tags & (faces.STRIKING | faces.BEARDS | faces.SHAPES)) if tag not in has and tag != "old"]
            self.told += [f"{said!r}: head {out['Head']} of the game has the nearest, {'an' if tag[0] in 'aeiou' else 'a'} {tag} in a color and shape of its own" for tag, said in read.dressed_heads.items() if tag in has]
        else:
            read.unused += read.dressed_heads.values()
        dark = {"black": "very dark"} if not kind and self.race in ("Human", "Half-Elf", "Halfling", "Gnome", "Dwarf") and not fresh else {}
        skin = dark.get(read.skin, read.skin) or usual.get("Skin") or (faces.pick(dict.fromkeys(("normal", "fair", "tan"), 1.0), self.seed) if fresh and self.race != "Half-Orc" else "half-orc" if fresh else "")
        hair = read.hair or usual.get("Hair") or ("gray" if "old" in read.tags and (fresh or "hair" in read.tags) else faces.pick(dict.fromkeys((color for color in NATURAL[self.race] if not (color in GRAYS and self.is_small())), 1.0), self.seed) if fresh else "")
        out |= {name: color for name, color in (("Skin", skin), ("Hair", hair), ("Tattoo", read.tattoo)) if color}
        if read.tattoo:
            out |= dict.fromkeys(TATTOOED[:-1] if self.female else TATTOOED, "2")
        flies = {"Tiefling": "Demon", "Half-Fiend": "Demon", "Vampire": "Bat", "Half-Dragon": "Dragon"}.get(read.kind, "Demon" if "evil" in read.align else "Angel")
        for field, said, plain in (("Wings", read.wings, flies), ("Tail", read.tail, "Devil")):
            choice = plain if said == "?" else said or usual.get(field, "")
            if read.kind == "Half-Dragon" and said in ("", "?"):
                choice = f"Dragon Wing, {self.scales()}" if field == "Wings" else f"Dragon, {self.scales()}"
            if choice.startswith("Dragon") and "," not in choice and field == "Tail":
                choice = "Dragon, Red"
            if field.lower().rstrip("s") in read.without:
                choice = "" if fresh else "(None)"
            if choice:
                out[field] = choice
        return out

    def picture_and_voice(self, kind):
        read = self.read
        roles = (read.job.roles.split() if read.job else []) + [name.lower().split()[-1] for name, _ in read.classes] + ["evil"] * ("evil" in read.align) + ["old"] * ("old" in read.tags) + ["young"] * ("young" in read.tags)
        roles = list(dict.fromkeys(roles)) or ["commoner"]
        wanted = {role: max(1.0, 3.0 - 0.8 * n) for n, role in enumerate(roles)}
        hair = self.shade_of(read.hair or (kind.values.get("Hair", "") if kind else ""))
        wanted |= {word: 1.3 for word in read.tags & (faces.BEARDS | {"bald", "hood", "long", "short", "curly", "ponytail", "braids", "dreadlocks"})} | ({hair: 1.4} if hair else {})
        wanted |= ({"old": 2.0} if "old" in read.tags else {}) | ({"horns": 4.0, "evil": 1.0} if kind and "horns" in kind.head else {}) | ({read.kind.lower(): 9.0} if read.kind in ("Drow", "Duergar") or read.kind == "Ghost" and self.seen_at_once() <= {"white", "gray"} else {})
        wanted |= {"dark": 3.0} if re.search(r"\b(?:dark|ebony|brown)\b", read.skin) else {}
        number, picture = faces.portrait(self.race.lower(), self.female, wanted, self.seed, self.haks, self.seen_at_once())
        if read.kind == "Ghost" and picture and picture != faces.NAMED["ghost m"]:
            self.told.append("the portrait is of somebody alive: the game has one of a ghost, a man with white hair")
        _, voice = faces.voice(self.race.lower(), self.female, roles, self.seed, self.haks)
        return ({"Portrait": picture} if picture else {}) | ({"Sound Set": voice} if voice else {})

    def seen_at_once(self):
        """What was said that a portrait shows, too: {"red", "beard"}"""
        return self.read.tags & (faces.BEARDS | {"bald"}) | {shade for shade in [self.shade_of(self.read.hair)] if shade}

    def picture_again(self):
        """Who gets a red beard later on had it in the area, and a gray one in their portrait. Another picture of the game is taken if the old one contradicts what is said now. One that somebody has painted or
        brought along stays"""
        start, words = faces.shown(int(self.old.get("PortraitId", 0xFFFF)), self.haks) or ("", set())
        said, shaven = self.seen_at_once(), "shaven" in self.read.tags
        if not start or start == faces.kin(self.race.lower(), self.female) and said <= words and not (shaven and words & faces.BEARDS):
            return {}
        gone = (faces.SHADES if said & faces.SHADES else set()) | (faces.BEARDS if said & faces.BEARDS or shaven else set())
        number, picture = faces.portrait(self.race.lower(), self.female, dict.fromkeys(words - gone, 1.0), self.seed, self.haks, said)
        return {"Portrait": picture} if picture and number != int(self.old["PortraitId"]) else {}

    def shade_of(self, color):
        """The plain word for a color of hair that the portraits are described with"""
        return next((plain for plain, words in (("blond", "blond golden gold platinum"), ("gray", "gray graying silver steel pepper"), ("white", "white"), ("red", "red ginger auburn copper orange"), ("black", "black raven"),
                                                ("brown", "brown brunette chestnut"), ("purple", "purple violet")) if set(words.split()) & set(color.split())), "")

    # ---- what it wears --------------------------------------------------------------------------------------------
    def wears(self, fresh):
        read, out, arms = self.read, [], []
        cls = self.levels[-1][0] if getattr(self, "levels", None) else ""
        worn, more = [t for t in read.things if t.kind in WORN and t.what], [e for t in read.things if t.kind in WORN and not t.what for e in t.extras]
        ours = not worn  # then nobody has said what it wears
        if not worn and fresh and not read.without & {"clothe", "armor"}:
            worn = [plain] if (plain := self.usual(cls)) else []
            if not worn:  # a hak can bring an item palette of its own
                self.told.append("the item palette has nothing that somebody like this mostly wears, so it keeps what its blueprint has on")
        if worn:
            worn[0].extras += more
        elif more:
            out.append(f"armor: {self.colored_so('', more)}")
        for thing in () if self.is_small() else worn:  # those have only the size of a child, and a grown body in them would not be seen
            thing.what, thing.look = (" ".join(re.sub(r"\bchild(?:ren)?['’]?s?(?![\w-])", " ", words, flags=re.I).split()) for words in (thing.what, thing.look))
        worn = [self.closed(thing) if self.is_small() or self.female and self.is_young() else thing for thing in worn]
        if over := next((t for t in worn if re.fullmatch(OVER, t.what)), None):  # "a green dress with a white apron" is an apron over a dress
            below = next((t for t in worn if t is not over and t.kind in ("dress", "robe", "tunic")), None)
            if below and wardrobe.cut_for(both := " ".join(f"{over.look} {over.what} over a {below.look} {below.what}".split())):
                worn = [Thing(both, "", "", "tunic"), *(t for t in worn if t is not over and t is not below)]
                worn[0].extras += over.extras + below.extras
        for thing in worn[:1]:
            out.append(self.dressed(thing, cls))
        for more in worn[1:]:  # "golden plate armor with crimson robes": only one can be worn, and the color of the other is seen where the first has cloth
            if (color := color_of(more.look)) and more.kind != "armor" and re.search("armou?r|mail|plate|leather", out[-1], re.I) and self.fits(phrase := f"{out[-1]}{' and' if ' with ' in out[-1] else ' with'} {color} cloth"):
                out[-1] = phrase
                self.told.append(f"{more.phrase()!r}: over armor nothing else can be worn, so the cloth of its armor is {color}")
            else:
                read.unused.append(more.phrase())
        out += [f"no {what}" for what, words in OFF.items() if read.without & (words if not fresh else {"clothe", "clothing"} & words)]  # somebody new has the outfit of a commoner
        for thing in read.things:
            if thing.kind in WORN:
                continue
            if thing.kind == "weapon":
                arms.append(thing)
                continue
            look, odd = known(thing.look)
            if thing.kind == "shield":
                out += [phrase] if (phrase := self.armed(thing)) else []
            elif thing.kind == "cloak":  # which has a cut of its own, too: "brown hooded cloak"
                out.append(self.colored_so(f"{thing.look} {thing.what}".strip(), thing.extras))
            elif thing.kind == "helmet" and read.row_of(thing.what)[0]:
                read.tags |= {"hood"} & set(odd)
                read.unused += [w for w in odd if w not in ("hooded", "hood")]
                out.append(self.colored_so(f"{look} {thing.what}".strip(), thing.extras))
            else:
                read.unused += [f"{w} {thing.what}" for w in [*odd, *look.split()]]
                out.append(thing.what)
        for n in reversed([n for n, phrase in enumerate(out) if not self.fits(phrase)]):  # one garment that nobody knows is no reason to make nobody
            read.unused += [] if ours and worn and n == 0 else [out[n]]
            plain = self.usual(cls) if worn and n == 0 else None
            out[n:n + 1] = [instead] if plain and self.fits(instead := self.dressed(plain, cls)) else []
        by_arms = next((kind for kind, said in BY_ARMS.items() if re.fullmatch(said, read.called or "")), "") if read.beast and not self.old else ""  # a gnoll archer has a bow, and a gnoll guard keeps what a gnoll has
        if (fresh or by_arms and not read.is_such(read.in_hand(read.beast), by_arms)) and not arms and read.job and not read.without & {"weapon"} and not (read.classes and read.classes[-1][0] != read.job.cls and read.job.cls == "Commoner"):
            shield = any(t.kind in ("shield", "left hand") for t in read.things) or "shield" in read.without  # with a torch in it that hand is full
            for what in map(self.fitting, read.job.arms):
                if any(word in what for word in read.without):  # "a wizard without a staff"
                    continue
                row, _ = read.row_of(what)
                if row and (kind := read.kind_of(row)) == "weapon":
                    arms.append(Thing(what if not shield or not self.both(what) else "longsword", "", "", "weapon"))
                elif row and kind == "shield" and not shield:
                    out.append(what)
        arms = self.in_hands(arms)
        for thing in [*arms]:
            if not (phrase := self.armed(thing)):
                arms.remove(thing)
                continue
            out += [phrase, f"left hand: {phrase}"] if thing.slot == "both hands" else [f"left hand: {phrase}" if thing.slot else phrase]
        if arms and self.both(arms[0].what) and (left := [p for p in out if p.startswith("left hand:") or self.is_shield(p)]):
            out = [p for p in out if p not in left]
            self.told.append(f"no {' and no '.join(p.removeprefix('left hand: ') for p in left)}: the {arms[0].what} takes both hands")
        for thing in [*arms, *self.away]:
            if (instead := self.fitting(thing.what)) != thing.what:
                self.told.append(f"the {thing.what} is too large for somebody so small: nobody uses a weapon that is two sizes larger than they are. A {instead} would fit")
            if not self.old and not any(t.kind == "ammo" for t in read.things) and (row := read.row_of(thing.what)[0]):
                word = next((w for w in ("crossbow", "bow", "sling") if w in f"{thing.what} {row['path'][-1]}".lower()), "")
                out += [AMMO[word]] if word else []
        return out

    def in_hands(self, arms):
        """Those of its weapons that it holds. The game shows none on a back or at a belt, and a bow takes both hands: what is left over comes into the pack, and nobody is refused for it"""
        there = lambda thing: bool(re.search(rf"\b{re.escape(thing.what.split()[-1])}s?\b(?:(?!\b(?:and|with|an?|the)\b)[^,.;])*? {STOWED}", self.sentence, re.I))
        arms = sorted(arms, key=there)
        held, rest = arms[:1], []
        for thing in arms[1:]:
            (rest if len(held) > 1 or there(thing) or self.both(held[0].what) or self.both(thing.what) else held).append(thing)
        if held and there(held[0]):
            self.told.append(f"the game shows no weapon on a back or at a belt, so the {held[0].what} is in the hand")
        for thing in rest:
            if row := self.read.row_of(self.fitting(thing.what))[0]:
                self.pack.append(row["resref"])
                self.away.append(thing)
                self.told.append(f"the {thing.what} is in the pack, for " + ("the game shows no weapon on a back or at a belt" if there(thing) else f"the {held[0].what} takes both hands" if self.both(held[0].what) else "it takes both hands" if self.both(thing.what) else "both hands are full"))
            else:
                self.read.unused.append(thing.phrase())
        return held

    def fits(self, phrase):
        """Can Jobs dress somebody in this?"""
        try:
            return bool(wardrobe.cut_for(phrase) or any(maker.worn and maker.worn(phrase, self.read.items, self.files, self.haks) for maker in shelf.MAKERS) or wardrobe.understood(phrase, self.read.items))
        except ValueError:
            return False

    def size(self):
        """2 small, 3 medium, 4 large"""
        if self.read.beast:
            return wardrobe.body(self.read.fields_of(self.read.beast), {}, self.haks)[2]
        return 2 if self.build in ("Gnome", "Halfling") else 3

    def both(self, what):
        row, _ = self.read.row_of(what)
        return bool(row) and wardrobe.both_hands(wardrobe.blueprint(row["resref"], self.files, self.haks), self.size(), self.haks)

    def fitting(self, what):
        """The same weapon as small as they need it: a longbow is too large for a halfling, and a shortbow isn't"""
        row, _ = self.read.row_of(what)
        if not row or self.read.kind_of(row) != "weapon":
            return what
        base = wardrobe.base_items(self.haks).get(int(wardrobe.blueprint(row["resref"], self.files, self.haks).get("BaseItem", -1)), {})
        smaller = SMALLER.get(str(base.get("label")).lower(), "")
        return smaller if str(base.get("WeaponSize")).isdigit() and int(base["WeaponSize"]) > self.size() + 1 and smaller and self.read.row_of(smaller)[0] else what

    def is_shield(self, phrase):
        thing = self.read.thing_in(phrase)
        return bool(thing) and thing.kind == "shield"

    def colored_so(self, words, extras):
        """"red cloak with gold trim": the extras, as far as they are colors"""
        kept = []
        for extra in extras:
            name, color = wardrobe.part_in(extra, None)
            if name and color_of(color):
                kept.append(extra)
            elif color_of(extra):
                kept.append(f"{extra} trim" if words else extra)
            else:
                self.read.unused.append(extra)
        return f"{words} with {' and '.join(kept)}" if kept and words else " and ".join(kept) or words

    def is_called_child(self):
        """The word that says that somebody is a child, as a match, or None. "A teacher of children" and "a woman with a child's doll" are none, "a beggar boy" and "a girl with black hair, a wizard" are"""
        text = re.sub(r"\b(?:one|group|pair|bunch|line|class|row|gang|crowd|circle|choir|(?:young|old|eld|small|tall)est) of (?:the )?|^\s*of (?:the )?", "", self.text)
        for n, (sign, clause) in enumerate(zip(["", *re.findall("[:,;]", text)], re.split("[:,;]", text))):  # "Ada: a girl", "a prince, a boy of nine"
            who = re.split(BESIDES, clause)[0]
            hit = re.search(rf"(?<![\w-])(?:{LITTLE})(?![\w-]|['’]s?(?![\w-])|\s+(?:dragon|blue|pink|faced?)\b)", who)
            if hit and (n == 0 or sign == ":" or re.match(rf"\s*(?:an?|the|two|three|four|five|six|\d+|{LITTLE})(?![\w-])", who)):
                return hit
        return None

    def is_young(self):
        """Whether it is a child, or somebody at school"""
        old = self.old or {}
        return bool(re.search(rf"(?<![\w-])(?:{CHILD}|{PUPILS})(?![\w-])", f"{self.text} {self.read.called or ''} {called(old) if old else ''}", re.I)) or bool(old) and str(old.get("Race")) == "6" and str(old.get("Appearance_Type")) == "3"

    def is_small(self):
        """Whether it has the body of a halfling and is none, or is called a child: a halfling girl has the body of a grown one, too"""
        old = self.old or {}
        return self.build == "Halfling" and (self.race != "Halfling" or bool(self.is_called_child()) or bool(childs_word(old, self.haks))) or bool(old) and str(old.get("Race")) in "012456" and str(old.get("Appearance_Type")) == "3"

    def closed(self, thing):
        """The same for a child: the game's dresses, tunics and vests for women are cut low, and its long robe is closed up to the neck. Mail and plate are closed as well. Whoever is as small as a child gets clothes of
        the library bodies, for all that the game has is made for grown people"""
        if self.is_small() and wardrobe.cut_for("child's smock"):
            return self.small(thing)
        if re.search(r"\b(?:mail|plate|chain|scale|splint|banded|chainmail)\b|\bpriest'?s robe\b", thing.what, re.I):  # of a plain "robe" the game has one that is cut low
            return thing
        color = next((word for word in re.findall(r"#[0-9a-f]{6}|[a-z]+", f"{thing.look} {thing.what}".lower()) if color_of(word)), "")
        new = Thing("priest's robe", color_of(thing.look) or color or faces.pick(DYED, self.text), "", "clothes")
        new.extras, new.name = [one for one in thing.extras if "trim" in one], thing.name
        if any(thing is one for one in self.read.things):
            self.told.append(f"{thing.phrase()!r}: a child gets it closed up to the neck, so it is the game's long robe in that color")
        return new

    def small(self, thing):
        """The same for a child, as a smock or a shirt and trousers"""
        words = f"{thing.look} {thing.what}".lower()
        color = color_of(thing.look) or next((word for word in re.findall(r"#[0-9a-f]{6}|[a-z]+", words) if color_of(word)), "")
        hard = re.search(r"\b(?:mail|plate|chain\w*|scale|splint|banded|armou?r|breastplate)\b", words)
        smock = re.search(r"\b(?:dress|gown|robe|frock|skirt|smock|habit|cassock|vestment|toga|kimono)", words) or self.female and not re.search(r"\b(?:trousers|breeches|pants|leggings|shirt|tunic|vest|jerkin)\b", words)
        legs = re.search(r"\band ([a-z ]+?) (?:trousers|breeches|pants|leggings)\b", words)
        color = color or ("gray" if hard else faces.pick(DYED, self.text))
        new = Thing("child's smock" if smock else f"child's shirt{f' and {legs[1]} trousers' if legs and color_of(legs[1]) else ''}", color, "", "clothes")
        new.extras, new.name = [one for one in thing.extras if "trim" in one], thing.name
        if any(thing is one for one in self.read.things):
            self.told.append(f"{thing.phrase()!r}: what the game has is made for grown people, so a child gets {'a smock' if smock else 'a shirt and long trousers'} of its own size in that color, closed up to the neck" + (", which is no armor" if hard else ""))
        return new

    def usual(self, cls):
        """What somebody of its trade wears, or None if the palette has nothing of that kind"""
        read, words = self.read, self.read.job.clothes if self.read.job else {"Commoner": f"{crowds.PLAIN}|commoner's outfit"}.get(cls, "")
        words = words or next((job.clothes for job in JOBS if job.cls == cls), "commoner's outfit")
        words = "priest's robe" if words == "monk's outfit" and OF_A_MONASTERY.search(self.sentence) else words
        words = f"{crowds.PLAIN}|commoner's tunic" if words == "blue dress" and not self.female else words  # a nurse may be a man
        *first, words = words.split("|")
        if first and (not self.female or self.belted() or "apron" in first[0] or first[0] in (crowds.POOR, crowds.ROYAL)) and wardrobe.cut_for(phrase := self.put_on(first[0])):
            return Thing(phrase, "", "", "clothes")
        noun = next((some for n in range(len(words.split())) if (some := " ".join(words.split()[n:])) == "dress" or read.row_of(some)[0]), "")
        if not noun:
            return None
        look = read.tint or known(words.removesuffix(noun).strip())[0]  # where the palette has no "noble's tunic", nobody said "noble's"
        if self.female and re.match(r"commoner|noble|woodsman", noun) and (cls == "Commoner" or read.job and read.job.cls == "Commoner"):  # the game has trousers and bare legs for women
            rich = noun.startswith("noble")
            look = look or ("purple" if rich else faces.pick(DYED, self.text))
            thing = Thing("dress", look, "", "dress")
            thing.extras = ["gold trim"] if rich else []
            return thing
        return Thing(noun, look, "", "clothes")

    def belted(self):
        """Whether a sash or a belt was asked for, which another library makes. One sees it only on clothes that nothing hangs over, so neither under a coat nor on a dress"""
        return bool(re.search(r"\b(?:sash(?:es)?|belts?)\b", self.sentence, re.I))

    def put_on(self, words):
        """One outfit of those that people of this kind wear, in the color that was said of them: "a red cook" has a red apron"""
        if words in crowds.OUTFITS:
            words = faces.pick(dict.fromkeys([one for one in crowds.OUTFITS[words] if not (self.belted() and re.search(HIDES, one))] or crowds.OUTFITS[words], 1.0), self.seed)
        return crowds.tinted(words, self.read.tint)

    def in_own_words(self, thing):
        """A shirt, a coat, an apron or rags put together from pieces of the game, as the user said it, or "". Of a tunic the game has no more than a short one, so a woman gets a dress for that"""
        words = f"{thing.look} {thing.what}".strip()  # its last word is what it is, so "a brown coat over a white shirt" is a shirt
        if self.female and thing.kind != "rags" and not re.search(rf"\b(?:{OVER}|shirts?|blouses?|trousers|pants|breeches|leggings|hose)\b", " ".join([words, *thing.extras])):
            return ""
        return self.together(words, thing.extras) if wardrobe.cut_for(words) else ""

    def together(self, words, extras):
        """Clothes that are put together from pieces, with what else was said of them: "with black boots and gold buttons" """
        for extra in extras:
            more = re.sub(r" leather$", " boots", re.sub(r" cloth$", " trousers", extra))
            if wardrobe.cut_for(f"{words} and {more}"):
                words = f"{words} and {more}"
            else:
                self.read.unused.append(extra)
        return words

    def dressed(self, thing, cls):
        """The phrase for its clothes: what "armor" is depends on who wears it"""
        look, odd = known(thing.look)
        what = thing.what
        if (thing.kind in ("tunic", "rags") or thing.kind in ("dress", "robe") and re.search(rf"\b(?:{OVER})\b", thing.look)) and (words := self.in_own_words(thing)):  # "a white apron over a blue dress"
            return words
        if not look and thing.kind in ("armor", "clothes") and {"shining", "shiny", "polished", "gleaming"} & set(odd):
            look, odd = "silver", [w for w in odd if w not in ("shining", "shiny", "polished", "gleaming")]
        if thing.kind == "armor":
            what = next((ARMORS[w] for w in thing.look.split() if w in ARMORS), "") or HEAVY.get(cls, "Full Plate")
            odd = [w for w in odd if w not in ARMORS]
            look = " ".join(w for w in look.split() if w not in ("leather",) or w not in ARMORS)
        elif thing.kind == "robe" and (not self.read.row_of(what)[0] or re.fullmatch(GARMENTS["robe"][0], what)):
            what = ROBES.get(cls, "Conjurer's Robe")
        elif thing.kind == "clothes" and re.fullmatch(GARMENTS["clothes"][0], what) or thing.kind == "dress":
            usual = self.usual(cls) or thing
            rich, poor = ([w for w in odd if re.fullmatch(pattern, w)] for pattern in (FINE, POOR))
            rich = rich + [{"finery": "fine", "regalia": "royal"}[what]] if what in ("finery", "regalia") else rich
            royal = "royal" in rich
            fine = self.put_on(crowds.ROYAL if royal else crowds.FINE) if rich and (royal or not self.female) and thing.kind != "dress" else ""
            what = "dress" if thing.kind == "dress" else ("rags" if wardrobe.cut_for("rags") else "Vagabond Rags") if poor else fine if fine and wardrobe.cut_for(fine) else "Noble Outfit" if rich else "dress" if usual.kind == "dress" else usual.what
            look = look or usual.look or (faces.pick(DYED, self.text) if what == "dress" else "")  # the game's dress is called Conjurer's Robe, and only a copy in a color of its own has the name that was said
            if wardrobe.cut_for(what):  # "a cook in red": of what is put together one sees one piece most
                what, look = crowds.tinted(what, look), ""
            if rich and thing.kind == "dress":
                thing.extras.append("gold trim")
            odd = [w for w in odd if not re.fullmatch(f"{FINE}|{POOR}", w)]
        elif thing.kind in GARMENTS and re.fullmatch(GARMENTS[thing.kind][0], what):
            what = "dress" if self.female and thing.kind == "tunic" else GARMENTS[thing.kind][1]  # a woman's tunic of the game is bare legs and little else, see usual
        self.read.tags |= {"hood"} & {w.removesuffix("ed") for w in odd}
        self.read.unused += [w for w in odd if w not in ("hooded", "long", "short")]
        if wardrobe.cut_for(f"{look} {what}".strip()):
            return self.together(f"{look} {what}".strip(), thing.extras)
        return self.colored_so(f"{look} {what}".strip(), thing.extras)

    def armed(self, thing):
        """The phrase for a weapon or a shield. If its words can't be used, the plain one, and "" if the palette has none of its kind"""
        for phrase in dict.fromkeys((thing.phrase(), f"{thing.look} {thing.what}".strip(), f"{known(thing.look)[0]} {thing.what}".strip(), thing.what)):
            try:
                if any(maker.worn and maker.worn(phrase, self.read.items, self.files, self.haks) for maker in shelf.MAKERS) or wardrobe.understood(phrase, self.read.items):
                    if phrase != thing.phrase():
                        self.read.unused.append(thing.phrase())
                    return phrase
            except ValueError:
                pass
        if any(thing is one for one in self.read.things):  # and not what its trade mostly carries, for nobody asked for that
            self.read.unused.append(thing.phrase())
        return ""


@functools.cache
def heads_there(body, haks=()):
    """The numbers of the heads that this body has, also those of the haks"""
    from tilebook import base as game
    begin = f"{body}_head"
    return frozenset(int(n[-7:-4]) for names in (hakbox.all_names(*haks), game()) for n in names if n.startswith(begin) and re.fullmatch(r"\d{3}\.mdl", n[len(begin):]))


def childs_word(fields, haks=()):
    """The word that a child's face begins with, "childelf", or "" for whoever is grown. A halfling's child has the body of the grown ones, so its face tells. Somebody with the body of a halfling who is none is a child in any case"""
    import modelpack
    if not fields or str(fields.get("Appearance_Type")) != "3":
        return ""
    number, race = int(fields.get("xAppearance_Head") or fields.get("Appearance_Head") or 0), str(fields.get("Race"))
    if number >= 200:
        with contextlib.suppress(ValueError):
            first = modelpack.beginning(found_file(f"p{'f' if int(fields.get('Gender', 0)) else 'm'}a0_head{number:03}.mdl", haks)[0]).split(b"\n")[0].decode("latin-1")
            if hit := re.search(r"(?:# | & )face (child[a-z]*)", first):
                return hit[1]
    return "child" if race in ("0", "1", "2", "4", "5", "6") else ""


def childs_heads(body, girl, fields, said, haks=()):
    """The heads with the face of a child that were made for this body, with all that has grown on the head of the first one of them: an eye patch, and its hair, if that was said. girl: whether that one is"""
    import heads
    import modelpack

    def grown(of, number):
        try:
            first = modelpack.beginning(found_file(f"{of}_head{number:03}.mdl", haks)[0]).split(b"\n")[0].decode("latin-1")
        except ValueError:
            return None
        its = re.findall(r"(?:# | & )([a-z]+) ([^&]*?)(?= & | on \d+)", first)
        kind = next((form.split()[0] for what, form in its if what == "face" and form.startswith("child")), "")  # "childelf", for the one beside an elf's child is one, too
        return {what: form for what, form in its if what != "face" and (what != "hair" or styled)} | {"face": re.split(r"\W", kind)[0]} if kind else None
    styled = "hair" in heads.heard(said, {}, lambda words: "")
    like = grown(f"p{'f' if girl else 'm'}a0", int(fields.get("xAppearance_Head") or fields.get("Appearance_Head") or 0))
    return [] if like is None else sorted(n for n in heads_there(f"{body[:3]}0", haks) if n >= 200 and grown(f"{body[:3]}0", n) == like)


LAMP = re.compile(r"\b(lanterns?|lamps?)$", re.I)
BODIES = ("Dwarf", "Elf", "Gnome", "Halfling", "Half-Elf", "Half-Orc", "Human")  # the first rows of appearance.2da, which are made of parts


BOTH = r"(?<![\w-])(?:men (?:and|or) women|women (?:and|or) men)(?![\w-])"


def is_mixed(said, title):
    """Whether these are men and women: people of a peaceful trade, or only of a race, of whom nobody said which"""
    trade = next((job for job in JOBS if re.fullmatch(rf"(?:.* )?(?:{job.words})", title, re.I)), None)
    said = f"{said} {title.lower()}"
    if re.search(BOTH, said):
        return True
    return (not trade or trade.cls in ("Commoner", "Bard") or bool(re.fullmatch(crowds.FREE, title, re.I))) and not re.search(rf"(?<![\w-])(?:{WOMAN}|{MAN}|{BEARDED}|dress(?:es)?|gowns?)(?![\w-])", said)


def is_name(title, comment, haks=()):
    """Whether somebody has a name of their own, and is no "Guard" or "Usher": such a word stands in their sentence with a small letter, or begins it for several: "Ushers in red coats" """
    if re.search(rf"(?:{beings(haks)})$", title, re.I):
        return False
    first = comment.strip().split(" ")[0].lower()
    words = [*([singular(first)] if singular(first) != first else []), *re.findall(r"(?<![\w'’-])[a-zà-þ][\w'’-]*", comment)]  # "James" is no "Jame"
    return bool(CALLED.search(comment) or re.match(r"[^,]{2,40}?:", comment)) or not {word for one in words for word in (one, singular(one))} >= set(title.lower().split())


def is_commoner(fields, haks=()):
    """Whether somebody has no class but that of the plain people"""
    rows = levels.Rules(haks).rows("classes")
    return all(str(rows[int(one["Class"])].get("Label")).lower() == "commoner" for one in fields.get("ClassList", ()) if int(one["Class"]) < len(rows))


def looks_said(said):
    """What a sentence asks of heads, in the words of faces.HEADS: "scarred", "with long hair". A dark red coat, a long skirt and a hooded cloak ask nothing of them"""
    worn = "|".join(pattern for pattern, _ in GARMENTS.values())
    found = {tag for tag, pattern in LOOKS.items() if re.search(rf"(?<![\w-])(?:{pattern})(?![\w-])(?! (?:[\w-]+ )?(?:{worn})(?![\w-]))", said)}
    return found | {LENGTHS[word] for word in re.findall(rf"(?<![\w-])({'|'.join(LENGTHS)})(?:,? [\w-]+){{0,2}} (?:hair(?:ed)?|locks|mane|curls|braids?|plaits?)(?![\w-])", said)}


def another(fields, nth, haks=(), files=None):
    """What the nth copy of somebody has of their own: four guards of one sentence have four faces, and of six villagers three are women. fields: of their blueprint, nth: 1 for the second of them,
    files: those of the module -> {field: value}. What was said about them holds for all, so red beards are red on each, and whoever has a name is the same person wherever they stand"""
    comment = str(fields.get("Comment", "")).partition(MARK)[2]
    said, look, title = comment.lower(), int(fields.get("Appearance_Type", 99)), called(fields)
    if not nth or not said:
        return {}
    if look >= len(BODIES) or is_name(title, comment, haks):
        return crowds.child(fields, said, nth, haks)
    race, was, mixed = BODIES[look], bool(int(fields.get("Gender", 0))), is_mixed(said, title)
    female, turn = was ^ bool(mixed and nth % 2), nth // 2 if mixed else nth  # turn: which of the men, or of the women
    body = f"p{'f' if female else 'm'}{LETTER[race]}{riding.ON_FOOT.get(now := int(fields.get('Phenotype', 0)), now)}"
    aged, kid = re.search(r"\b(?:old|gray|grey|elderly|aged)\b", said), race == "Halfling" and bool(childs_word(fields, haks))
    old, out = mixed and not aged and turn % 3 == 2 and not re.search(rf"\b(?:{CHILD}|{YOUNG}|pupils?|students?|apprentices?|school)\b", said), {}  # of twelve four are old

    def give(field, number):
        if number != int(fields.get(field, -1)):
            out[field] = type(fields.get(field, gff.Byte(0)))(number)

    def next_of(numbers, field, step=turn):
        now = int(fields.get(field, 0))
        if len(numbers) > 1 and (now in numbers or female != was or old):
            give(field, numbers[((numbers.index(now) if now in numbers else now) + step) % len(numbers)])
        elif numbers and (female != was or old):
            give(field, numbers[0])
    if female != was:
        give("Gender", int(female))
    if female != was or not re.search(r"\bhead\W*\d", said):
        there, heads = heads_there(body, haks) or heads_there(f"{body[:3]}0", haks), faces.table_of(faces.HEADS[f"{body[:3]}0"])
        asked, first = looks_said(said), faces.words_of(f"p{'f' if was else 'm'}{LETTER[race]}0", fields.get("Appearance_Head"))
        dwarf, shaved = race == "Dwarf" and not asked & {*faces.BEARDS, "shaven"}, asked & {*faces.BEARDS, "shaven"}
        named = faces.STRIKING | asked & faces.STYLES | (set() if dwarf else {"bald"}) | (faces.BEARDS if dwarf or shaved else set())  # what one would see at once, and what was asked for
        its = (first & named | (asked & named if female != was else set()) | ({"old"} if old else set())) - (faces.BEARDS if female else set())

        def fits(wanted):
            """The heads with just these of the words that count. One beard is as good as another, and a dwarf has one, whichever"""
            bearded = lambda words: bool(words & {"beard", "moustache", "goatee"}) if dwarf and not female else "beard" in words if "beard" in wanted else words & named & faces.BEARDS == wanted & faces.BEARDS
            return sorted(int(n) for n, words in heads.items() if int(n) in there and bearded(words) and words & named - faces.BEARDS == wanted - faces.BEARDS)
        some = fits(its) + (fits(its | {"scar"}) if "old" in its else [])  # few heads are old
        if kid:
            some = childs_heads(body, was, fields, said, haks) or [n for n in faces.YOUNG.get(f"{body[:3]}0", ()) if n in there]
        next_of(some or (fits(its - {"old"}) or fits(its & {"old"}) or fits(frozenset()) if female != was or old else []), "Appearance_Head", turn // 3 if old else turn)
    if not re.search(r"hair|beard|m(?:o)?ustache|blond|brunette|redhead", said):
        shades = [colors.number("Hair", color, haks) for color in (GRAYS if old or aged else NATURAL[race])]
        give("Color_Hair", shades[(turn // 3 + female) % 3]) if old else next_of(shades, "Color_Hair", nth)
    if not fields.get("Subrace") and not re.search(r"skin", said) and race != "Half-Orc":
        next_of([colors.number("Skin", color, haks) for color in ("normal", "fair", "tan")], "Color_Skin", nth)
    free = re.fullmatch(rf"(?:.* )?(?:{crowds.FREE})", title, re.I)
    if riding.rides(fields) and (ride := riding.taken(comment)[1]):  # four riders on four horses that are not all alike, unless it was said
        give("Tail_New", row_of("tailmodel", "LABEL", riding.horse(ride, comment, nth)[0], haks))
    if not mixed and not free:
        return out
    trade = next((job for job in JOBS if re.fullmatch(rf"(?:.* )?(?:{job.words})", title, re.I)), None)
    roles = tuple([*(trade.roles.split() if trade else ()), *(["old"] if old or aged else [])] or ["commoner"])
    wanted = {role: 2.0 for role in roles} | ({"gray": 1.4} if old or aged else {})
    for field, (number, _) in (("PortraitId", faces.portrait(race.lower(), female, wanted, f"{said}\n{turn}", haks)), ("SoundSetFile", faces.voice(race.lower(), female, roles, f"{said}\n{turn}", haks))):
        if number is not None:
            give(field, number)
    kind = crowds.of_kind(trade) or (crowds.PLAIN if not trade and is_commoner(fields, haks) else "")
    return out | crowds.worn(fields, said, kind if free else "", female, turn, haks, files, kid or bool(re.search(rf"(?<![\w-])(?:{CHILD}|{PUPILS})(?![\w-])", said)), kid)


LABELS = {"name": "called", "race|species|kind|type|class(?:es)?|gender|sex|job|trade|role|occupation|profession|alignment|faction|side|age|build|look|appearance|description": "", "level|levels?|lvl": "level", "deity|god": "worships",
          "skin(?: colou?r)?": "skin", "hair(?: ?style| colou?r)?": "hair", "beard": "beard", "tattoos?": "tattoo", "wings?": "wings", "tail": "tail", "horns?": "horns", "clothes|clothing|outfit|wears|wearing": "clothes",
          "armou?r": "armor", "dress": "dress", "robes?": "robe", "cloak|cape": "cloak", "helmet|helm": "helmet", "hat|hood": "hood", "shield": "shield", "weapons?|equipment|gear|right hand|main hand|holds|carries": "", "boots|shoes": "boots",
          "gloves": "gloves", "belt": "belt", "trim": "trim"}


def lines_of(text, name=""):
    """One person in each line, or with semicolons between them, or in a sentence of their own. A list of what one is like is about one of them. name: whoever is named, and then each sentence is about them"""
    lines = [line.strip(" -*•\t") for line in str(text).splitlines() if line.strip()]
    if len(lines) > 1 and sum(bool(re.match(rf"(?:{'|'.join(LABELS)})\s*:", line, re.I)) for line in lines) >= len(lines) - 1:
        return [", ".join(line.rstrip(".,;") for line in lines)]
    lines, told = [line for line in (re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", line).strip() for line in re.split(r"[\n;]+", str(text))) if line], None
    lines = lines if name else one_line_each([groups.dressed_apart(line, lambda noun: re.fullmatch(rf"{beings()}|dogs?|hounds?|cats?|horses?", noun, re.I)) for line in lines])
    if not name and any(groups.SENTENCE.search(line) for line in lines):
        told = story()
    some = [some for line in lines for sentence in (told.sentences(line) if told else [line]) for some in introduced(hers(sentence))]
    if not name and any(groups.THE_SAME.match(line) or groups.THEY_DO.match(line) or re.match(groups.NAME, line) for line in some[1:]):
        some = (told or story()).again(some)
    return [one for those in some for each in groups.told_apart(those, beings(), WOMAN, MAN, plain) for one in map(she_is, each_in(each))]


LABELED = re.compile(r"\s*(?P<name>[^\W\d][^:\"\u201c,.]{0,40}?)\s*:\s+(?P<rest>\S.*)", re.S)


def one_line_each(lines):
    """"Mira: a thin girl" and further down "Mira: she weeps at the well" are about one Mira, so they become one line. "Guard: an old man" and "Guard: a young woman" stay two, for a trade is no
    name. Another trade for the same name stays a line of its own, too, and whoever makes them says that it doesn't fit"""
    out, at = [], {}
    for line in lines:
        hit = LABELED.fullmatch(line)
        name = hit["name"].lower() if hit else ""
        if not hit or name not in at:
            at.update({name: len(out)} if hit and not all(map(plain, name.split())) else {})
            out.append(line)
            continue
        first, rest = out[at[name]].rstrip(" .,"), hit["rest"]
        trades = lambda text: {one[0].lower() for one in re.finditer(rf"(?<![\w-])(?:{beings()})(?![\w-])", text, re.I)} - {"man", "woman", "boy", "girl", "child", "person", "human"}
        who = re.match(r"(?:an?|the)\s+(.*?)(?=\s(?:who|that|which|with|in|on|at|and|from|of)\s|[,.]|$)", rest, re.I | re.S)
        if who and (new := trades(who[1])) and (old := trades(first)) and not new & old:
            out.append(line)
        elif re.match(r"(?:he|she|they|it)\s", rest, re.I):
            out[at[name]] = f"{first}. {rest[0].upper()}{rest[1:]}"
        else:
            out[at[name]] = f"{first}, {'who ' if re.match(r'(?:[a-z]+ly |also |always |often |never )?[a-z]+[^s\W]s\b(?! of\b)', rest) else ''}{rest}"
    return out


def story():
    return groups.Told(beings(), WOMAN, MAN, plain, a_woman, introduced, LADIES)


def a_woman(line):
    """The same words, and one that says that it is a woman"""
    return hers(f"{line} and her daughter").removesuffix(" and her daughter")


def she_is(line):
    """"A bard with a lute. She sings." is a woman. What somebody does is taken out before one looks who they are, so nothing would say it any more"""
    hit = re.match(r"(.*?[^\s.])[.!]\s+(?:.*?[.!]\s+)?(?:and\s+)?she\s", re.sub(r"\"[^\"]*\"|“[^”]*”|(?<!\w)'[^']*'(?!\w)", lambda said: "_" * len(said[0]), line), re.I | re.S)
    if not hit or re.search(rf"(?<![\w-])(?:{WOMAN}|{MAN})(?![\w-])", hit[1], re.I):
        return line
    first, more = line[:hit.end(1)], line[hit.end(1):]
    if (named := re.match(groups.NAME, first)) and not all(map(plain, named[0].split())) and not re.match(r"\s*:", first[named.end():]):
        return line if any(re.fullmatch(LADIES, word, re.I) for word in named[0].split()) else f"{named[0]}: a woman{' who' if first[named.end():].strip() else ''}{first[named.end():]}{more}"
    return f"{a_woman(first)}{more}"


def whom(lines):
    """"Before him", "behind them" in the lines of one text: the words for who that is, see groups.Told.whom"""
    return story().whom(lines) if len(lines) > 1 and any(groups.WHOM.search(line) for line in lines[1:]) else lines


def plain(word):
    """Whether a word with a capital letter is no name: a color, a trade, an age"""
    return word.lower() in shades() or word.lower() in NO_NAMES or bool(re.fullmatch(beings(), word, re.I))


def are_guards(first, rest):
    """"Two guards at the door", "Loyal guards stand there" and "City cooks work here" are about guards and cooks, and "Marta guards the door" and "Marta cooks" about Marta. rest: what stands behind the first words"""
    words = first.lower().split()
    if words[0] in {*HOW_MANY, *NUMBERS, *"every each those these most few more other no".split()}:
        return True
    deed = re.match(r"[\w'’-]+", rest)[0]
    if not re.fullmatch(beings(), deed, re.I) or re.match(rf"{re.escape(deed)}\s+(?:the|an?|his|her|its|their|this|that|each|every)\s", rest):
        return False
    return bool(re.fullmatch(CHARACTER, words[-1]) or re.fullmatch(beings(), f"{first} {deed}", re.I) or re.match(rf"{re.escape(deed)}\s+(?:who|are|have|carry|wear|{groups.DEEDS})(?![\w'’-])", rest))


def hers(line):
    """"A merchant and her daughter": she is a woman, and nothing would say so any more once each of them has a line of their own"""
    if named := re.match(r"[^:,.;\"“”]{2,40}:\s+(?=[a-zß-ÿ])", line):  # it is no part of the name: "female Captain Vesper"
        return named[0] + hers(line[named.end():])
    hit = re.match(r"([^.;\"“”]*?)(\s*,?\s+(?:and|with)\s+|\s*,\s+)her\s+(?=[\w'’-]+)", line)
    if not hit or not is_family(line[hit.end():]):
        return line
    if at := max((one.end() for one in re.finditer(rf"(?:\s*,\s+(?:and\s+)?|\s+and\s+)(?:{ONE_MORE}|(?=the\s|(?-i:[A-ZÀ-Þ])))", hit[1], re.I)), default=0):  # "a guard, a merchant and her daughter": whoever stands right before "her"
        return f"{line[:at]}{hers(line[at:]).replace(': a woman', ', a woman', 1)}"
    if re.search(rf"(?<![\w-])(?:{WOMAN}|{MAN})(?![\w-])", hit[1], re.I):
        return line
    who = hit[1]
    if re.fullmatch(rf"\s*(?:[^:]*:\s+)?{groups.NAME}\s*", who) and not all(map(plain, who.split())):
        return f"{who}{', ' if ':' in who else ': '}a woman{line[hit.end(1):]}"
    end = who_ends(f" {who} ") - 1
    those = [one for one in re.finditer(rf"(?<![\w-])(?:{beings()})(?![\w'’-])", who[:end], re.I)]
    before = re.sub(r"(?<![\w-])an\s+$", "a ", who[:those[0].start()]) if those else ""
    return f"{before}female {line[those[0].start():]}" if those else line


def is_family(words):
    """Whether "daughter Mira" or "two bodyguards", behind "her", are people, and no "golden crown" """
    return bool(re.match(rf"(?:[\w'’-]+\s+){{0,3}}?(?:{beings()}|{groups.COMPANIONS})(?:\s+(?-i:[A-ZÀ-Þ])|(?![\w'’-]))", words, re.I))


ONE_MORE = rf"(?=(?:an?|one|another|{'|'.join(sorted(NUMBERS, key=len, reverse=True))}|\d+)\s)"
INTRODUCED = re.compile(r"(?:^|\s*,?\s+and\s+|\s*,\s+)((?:his|her|their|my|our)\s+[a-z]+\s+)?((?:[A-ZÀ-Þ][\w'’-]*\s+){0,2}[A-ZÀ-Þ][\w'’-]+(?:\s+(?:the|of|von|van|de)\s+[\w'’-]+)?)\s*,\s+(?=(?:an?|the|our|my|his|her|their)\s)(?!(?:our|my|his|her|their)\s+(?:\d+|two|three|four|five|six|seven|eight|nine|ten|twelve|many|other)\s)")  # "Borga, her two apprentices": nobody is two of them
ANYBODY = "|".join((*RACES.values(), r"(?:wo)?m[ae]n|person|figure|fellow|noble|lady|lord|ruler"))  # what may be said of somebody with a title


@functools.cache
def do_all():
    """The first people of some words with what they do behind them, where that is said of several: "two guards sweep", but not "a guard sweeps" """
    return re.compile(rf"(?:(?!\b(?:with|who|that|which|{groups.AT}|of)\b)[^,.;:])*?(?<![\w'’-])(?:{beings()}|{groups.COMPANIONS})(?=\s*,?\s+(?:(?:both|all|each)\s+)?(?:{groups.DEEDS}){groups.END})", re.I)


def introduced(line):
    """"King Aldric, an old king with a white beard and a golden crown" is one, and "Mira, a young bard, and Tom, an old smith" are two -> [the sentences], each with its name before it: "Mira: a young bard".
    "King Aldric, a guard and two servants" are four, so it stays as it is"""
    start = re.match(ASKED, line, re.I)
    text = line[start.end():] if start else line
    if re.match(r"[^:,]{2,40}:\s", text):
        return [line]
    others = re.compile(rf"(?:his|her|their)\s+(?:[\w'’-]+\s+){{0,2}}?(?:{beings()})(?:\s+(?-i:[A-ZÀ-Þ])|\s+and\s|\s*,\s+(?:and\s+)?(?:his|her|their|{ONE_MORE}))", re.I)  # "Tom, his wife Marta and their sons": a list
    hits = [hit for hit in INTRODUCED.finditer(text) if hit[2].split()[0].lower() not in HOW_MANY and not all(map(plain, hit[2].split())) and not others.match(text, hit.end())]
    each = [listed_after(text[hit.end():after]) for hit, after in zip(hits, [*(hit.start() for hit in hits[1:]), len(text)])]
    if not hits or not all(others or told for told, others in each):
        return [line]
    out, sure = [text[:hits[0].start()].strip(" ,")], any(not others for _, others in each)
    *_, (told, others) = each
    if (len(hits) > 1 or others) and (all_ := do_all().match(others[-1] if others else told)):  # "Berta, a baker, and two guards sweep the floor": she does, too
        does, more = re.match(r"\s*,?\s*([^.;]*)(.*)$", (others[-1] if others else told)[all_.end():], re.S).groups()
        with_it = lambda one: f"{one.rstrip(' ,')}{groups.of_one(f' {does}') if groups.is_single(one) else f' {does}'}"
        each[-1] = (told, [*others[:-1], all_[0]]) if others else (all_[0], [])
        each = [(with_it(told), [*map(with_it, others)]) for told, others in each]
        told, others = each[-1]
        each[-1] = (told, [*others[:-1], others[-1] + more]) if others else (told + more, [])
    for hit, (told, others) in zip(hits, each):
        title, trade = (next((one[0].lower() for one in re.finditer(rf"(?<![\w-])(?:{beings()})(?!['’\w-])", words, re.I)), "") for words in (hit[2], re.split(r",|\s(?:with|in|who|that|which)\s", told)[0]))
        if others and not sure and title and trade and singular(trade) != singular(title) and not re.fullmatch(ANYBODY, trade, re.I):
            return [line]
        out += [f"{hit[2]}: {told}{f', {hit[1].strip()}' if hit[1] else ''}", *others]
    return [one for one in out if one]


def listed_after(text):
    """What is said of somebody after their name -> (what they are, [who else is told of behind it])"""
    text = text.strip(" ,")
    another = rf"(?={ONE_MORE}|(?:his|her|their)\s|(?-i:[A-ZÀ-Þ]))"
    told, *more = re.split(rf"(\s*,\s+(?:and\s+)?{another}|\s+and\s+{another})", text, flags=re.I)
    others, sure = [], False
    for joint, piece in zip(more[::2], more[1::2]):
        named = bool(re.match(rf"{groups.NAME}{groups.END}", piece)) and not all(map(plain, re.match(groups.NAME, piece)[0].split()))  # "and Queen Mira", "her husband Tom"
        whose = bool(re.match(rf"(?:his|her|their)\s+(?:[\w'’-]+\s+){{0,2}}?(?:{beings()})(?:\s+(?-i:[A-ZÀ-Þ])|(?![\w'’-]))", piece, re.I))
        if others or named or whose or somebody_in(piece):
            others.append(re.sub(r"^(?:his|her|their)\s+", "the ", piece, flags=re.I) if whose else piece)
            sure = sure or named or whose
        else:
            told += joint + piece  # what they have: "and a golden crown"
    if len(others) == 1 and not sure and "," in more[0] and " and " not in f"{more[0]} " and is_same(told, others[0]):  # "Tilda, a human woman, a knight in silver plate"
        return text, []
    apart = bool(others) and (do_all().match(others[0]) or "," in more[0] and re.search(rf"\s(?:{groups.AT})\s|{dialogs.MARK}", others[0]))  # "Hilda, a smith, and a guard on the bridge"
    if len(others) == 1 and not sure and not apart and number_in(others[0].lower())[0] < 2 and not re.search(r"\s(?:with|in|who|that|which|wearing|holding)\s|,", told):  # "Tom, a guard and a drunk"
        return text, []
    return told, others


def is_same(one, other):
    """Whether two sayings with a comma between them are about one person: one says no more than a race, a sex or an age, and the other what they do. A man is no "woman in red" """
    if any(re.search(rf"(?<![\w-])(?:{WOMAN})(?![\w-])", a, re.I) and re.search(rf"(?<![\w-])(?:{MAN})(?![\w-])", b, re.I) for a, b in ((one, other), (other, one))) or max(number_in(some.lower())[0] for some in (one, other)) > 1:
        return False
    trades = [[hit[0] for hit in re.finditer(rf"(?<![\w-])(?:{beings()})(?!['’\w-])", re.split(r",|\s(?:with|in|who|that|which|wearing|holding)\s", some)[0], re.I) if not re.fullmatch(ANYBODY, hit[0], re.I)] for some in (one, other)]
    return bool(trades[0]) != bool(trades[1])


def somebody_in(words):
    """Whether words begin with somebody: "two old servants with trays", but not "a golden crown" or "a king's crown" """
    head = re.split(r"[,.;:]|\s(?:with(?:out)?|in|on|of|at|by|for|from|next|near|beside|who|that|which|wearing|holding|carrying)\s", words, maxsplit=1)[0]
    return bool(re.search(rf"(?<![\w-])(?:{beings()})(?:$|\s+(?:{groups.DEEDS})(?:e?s)?{groups.END}|\s*{dialogs.MARK})", head.strip(), re.I))


def each_in(line):
    """"Two dwarf guards: in chainmail" are two and nobody of that name, and "3 guests who sit at the table: a poet, a priest in white, an old smith" are these three -> [the sentences]"""
    hit = re.match(r"([^:]+?)\s*:\s+(\S.*)$", line, re.S)
    many, label = number_in(hit[1][:1].lower() + hit[1][1:]) if hit else (1, "")
    who, does = (re.split(r",?\s+(?:who|that|which)\s+(?:are\s+)?|,\s+|\s+(?=(?:in|with|at|on|by|near)\s)", label, maxsplit=1) + [""])[:2]
    if many < 2 or not re.search(rf"(?<![\w-])(?:{beings()})$", who, re.I):
        return [line]
    each = re.split(r"\s*,\s+(?:and\s+)?(?=(?:an?|one|another)\s)|\s+and\s+(?=(?:an?|one|another)\s)", hit[2].rstrip(" ."))
    commas = re.split(r"\s*,\s+(?:and\s+)?(?=(?:an?|one|another)\s)", hit[2].rstrip(" ."))
    names = lambda one: re.match(rf"(?:an?|one|another)\s+(?:[\w'’-]+\s+){{0,3}}?(?:{beings()})(?![\w-])", one, re.I)
    each = next((some for some in (commas, each) if len(some) == many and all(re.match(r"(?:an?|one|another)\s", one, re.I) for one in some)), None) or \
        next(([*some, f"{many - len(some)} {who}" if many - len(some) > 1 else f"another {singular(who)}"] for some in (each, commas) if 1 < len(some) < many and all(map(names, some))), None)  # the others of nine guests
    return [f"{one}, {does}" if does else one for one in (one_of(one, singular(who)) for one in each)] if each else [f"{hit[1]}, {hit[2]}"]


def one_of(line, who):
    """Of two sisters "one old with a stick" is "an old sister with a stick". Whoever is somebody already stays so, as in "one smith with a beard" """
    hit = re.match(r"(?:one|another)\b\s*(.*?)(\s*(?:,|(?<![\w-])(?:with|without|in|who|that|which|at|on|by|near|has|is|wearing|holding|carrying)\s).*|$)$", line, re.I | re.S)
    if not hit or re.search(rf"(?<![\w-])(?:{beings()})$", hit[1], re.I):
        return line
    somebody = " ".join(filter(None, (hit[1], who)))
    return f"{'an' if somebody[0].lower() in 'aeiou' else 'a'} {somebody}{'' if hit[2][:1] in (',', ' ', '') else ' '}{hit[2]}"


NAMED = r"[\w'’-]+(?-i:(?:\s+(?:the\s+[A-Z][\w'’-]+|[IVX]+\b|(?:of|von|de)\s+[A-Z][\w'’-]+|[A-Z][\w'’-]+))*)"


WHERE_WORN = r"chest|breast|back|shoulders?|lap|necks?|sleeves?|front|sides?|belts?|top|lid|blade|handle|hilt|tabards?|surcoats?|banners?|flags?|shields?|armou?r|breastplate|collar|hem"
LIKENESS = "dummy|dummies|statue|statues|bust|figure|figurine|idol|doll|puppet|painting|portrait|picture|poster|tapestry|banner|sign|signpost|note|book|tattoo|grave|gravestone|tomb|scarecrow|carving|relief|mask"


def does_something(rest, article, one):
    """Whether what stands behind somebody is what they do: "an old woman | sells bread", "the queen | stands beside him", "guards | patrol the walls", but not "the guard | towers" or "a king | statue" """
    several, does = singular(one) != one, re.match(r"\s*([a-zà-þ'’-]+)", rest)
    if not does or re.search(rf"\b(?:{LIKENESS})\b", rest):
        return False
    base = re.sub(r"(?:(?<=sh)|(?<=ch)|(?<=ss)|(?<=x))es$|(?<=[a-rt-z])s$", "", does[1])
    return bool(re.fullmatch(groups.DEEDS, does[1] if several else base, re.I) or re.fullmatch(r"[a-z]{2,}(?<!paint)(?<!carv)(?<!draw)(?<!r)(?<!w)(?<!k)(?<!train)ing|(?:sitt|stand|danc|wear|work|look|cook|talk|walk|drink|bark|draw|follow|answer|wander|train)ing", does[1])
                or not several and article in ("a", "an", "one", "his", "her") and re.fullmatch(r"[a-z]{2,}[a-rt-z]s", does[1]))


def is_somebody(words, items, creatures, files, haks=()):
    """Whether words are about somebody: "an old guard with a spear", "two wolves", "King Aldric", "Tom: a smith", but not "a red cloak", "a wolf cloak" or "Statue: a king" """
    if (called := re.match(r"\s*[\"“]?([^\W\d_][^:,;.\"“”]{0,39})[\"”]?\s*:\s+(\S.*)$", str(words), re.S)) and called[1][0].isupper():  # what they are stands after the name
        return not re.search(rf"\b(?:{LIKENESS})$", called[1].strip(), re.I) and is_somebody(called[2], items, creatures, files, haks)
    if (named := name_first(str(words), haks)) and not re.search(rf"\b(?:{LIKENESS})$", named[0], re.I) and is_somebody(named[1], items, creatures, files, haks):  # "Marta, a stout cook in a green apron"
        return True
    if (hit := re.match(rf"\s*((?:[\w'’-]+\s+)*?(?:{beings(haks)}))\s+(?-i:(?=[A-Z])){NAMED}\s*(?:$|[,.;:]|\s(?:with|in|on|who|that|wear|hold|carry))", str(words), re.I)) and not Reader(
            items, creatures, files, haks).thing_in(lowered(spoken(words)).lower()):
        return True
    head = re.split(r"\s(?:with(?:out)?|in|on|of|at|by|for|from|next|near|beside|around|behind|before|under|over|across|facing|who|that|which|called|named|aged|(?:wear|hold|carry|wield|stand|sitt?|wait)\w*)\b|[,.;:\"“”]", lowered(spoken(words)))[0].strip()
    head, read = re.sub(r"\s*\b(?:level|lvl)?\s*\d+$", "", head), Reader(items, creatures, files, haks)
    upon = re.search(r"\b(?:on|over|across) (?:(?:his|her|its|their|the)\s+((?:[\w'’-]+\s+){0,2}[\w'’-]+)|(?:it|them|him|her)\b)", str(words).lower())  # "a crown on him"
    ends = bool(re.search(rf"(?<![\w-])(?:{beings(haks)})$", head))
    deeds = [(hit[0].split()[-1], head[hit.end():]) for hit in re.finditer(rf"(?<![\w-])(?:{beings(haks)})(?![\w'’-])", head)]
    if any((verb := re.match(rf"\s*[\w'’-]+\s+(?=(?:an?|the|his|her|its|their|some|{groups.NUMBER})\s)", rest)) and does_something(verb[0], head.split()[0], one) for one, rest in deeds):  # "a guard reads a book", though "a guard helmet" is a thing
        return True
    if not head or re.search(r"['’]s?\s", head) and not ends or read.thing_in(head) or upon and (not upon[1] and not (ends and upon[0].endswith(("him", "her"))) or upon[1] and re.search(rf"\b(?:{BODY}|{WHERE_WORN})\b", upon[1]) or upon[1] and read.thing_in(upon[1])):  # "a dragon on his robe", but "a king on his throne"
        return False
    if ends:
        return True
    article = head.split()[0]
    if any(does_something(rest, article, one) for one, rest in deeds):
        return True
    read.text = f" {head} "
    return bool(hit := read.monster()) and (not (rest := read.text[hit[0].end():]).strip() or does_something(rest, article, read.text[hit[0].start():hit[0].end()].split()[-1]))


def no_person(sentence, items, creatures, files, haks=()):
    """The furniture that a sentence is about, where it names nobody: "a barrel stands beside the bar" made a man called Barrel, and "a roast boar lies on the table" one called Roast. Else "" """
    if not (hit := re.match(r"\s*(?:(?:an?|the|some|another)\s+)(?P<what>(?-i:[a-z][\w'’-]*)(?:\s+(?-i:[a-z][\w'’-]*)){0,3}?)(?=\s+(?:(?:is|are|with|in|on|at|by|beside|behind|before|near|under|next|stands?|lies?|hangs?|burns?|turns?)\b)|\s*[,.;]|\s*$)", str(sentence), re.I)):
        return ""
    what, words = hit["what"], hit[0].strip()
    if re.search(rf"\s{nearest.THEIRS}$", what, re.I):  # "a cow bell hangs at the gate" made a cow
        return words
    roles = [(role, what[:start]) for start, end, role in furniture.spans(what) if end == len(what)]
    if not roles or re.match(r"(?:living|animated|enchanted|talking|haunted|cursed)\b", what, re.I) or re.search(rf"\b(?:{beings(haks)})\b", roles[0][1], re.I):
        return ""
    return words if roles[0][0] == "roast" or not is_somebody(words, items, creatures, files, haks) else ""


def understood(sentence, items, creatures, files, haks=(), given="", there=None, whole=None, meant=None):
    """-> Person. items and creatures: the rows of the palettes, files: those of the module, given: its name, there: the creatures of the module.
    The name of one of these means that one: it gets changed. whole: the sentence with what a library took out of it, which stands in their comment.
    meant: which of those made from the same words it is, see shelf.Folk"""
    there = of_module(files) if there is None else there
    one = Sentence(sentence, items, creatures, files, haks, given, there, meant=meant)
    one.sentence = " ".join(str(whole or sentence).split())
    if not one.old and not given and (thing := no_person(sentence, items, creatures, files, haks)):
        raise ValueError(f"{thing!r} is a thing and nobody: furnish(area=..., what=\"{' '.join(str(sentence).split())}\") puts it there, or make_thing makes it. If somebody is called so, say it: \"Barrel: a fat man\". Nothing was made")
    person = one.again() or one.settle()
    if person.unused and person.base and not given and not one.name:  # "King Aldric the Wise, in royal robes"
        odd, sentence = " ".join(person.unused).split(), str(sentence)
        for hit in re.finditer(rf"(?=(?<![\w-])({beings(haks)})\s+(?-i:(?=[A-Z]))({NAMED}))", sentence, re.I):
            if hit[2].split()[0].lower() in odd:
                return understood(sentence[:hit.end(1)] + sentence[hit.end(2):], items, creatures, files, haks, hit[2] if re.fullmatch(KIN, hit[1].split()[-1], re.I) else f"{titled(hit[1])} {hit[2]}", there, whole, meant)  # "her husband Tom" is Tom
    return person


def holds_unseen(fields, worn, rules):
    """Whether somebody has a weapon that the game never shows, as every troll has: MODELTYPE S in appearance.2da"""
    if not any("right hand" in wardrobe.kind_of(item, rules.haks)[2] for item in worn if item):
        return False
    looks, number = rules.rows("appearance"), int(fields.get("Appearance_Type", 6))
    return number < len(looks) and str(looks[number].get("MODELTYPE")).upper() == "S"


def told_of(person, fields, files, haks=(), first=""):
    """What it is now, for the answer. fields: of the saved creature. first: what the answer begins with, if not that it was made"""
    rules, values = levels.Rules(haks), person.values
    side = next((name for name, pair in rules.alignments([]).items() if pair == (int(fields["LawfulChaotic"]), int(fields["GoodEvil"]))), "")
    who = [f"{levels.race_name(int(fields['Race']), rules)}{'' if values.get('Appearance') is None else ' ' + ('woman' if int(fields.get('Gender', 0)) else 'man')}", str(fields.get("Subrace") or ""),
           ", ".join(f"{rules.name(int(c['Class']))} {c['ClassLevel']}" for c in fields["ClassList"]), side]
    look = [f"{name.lower()} {values[name]}" for name in ("Head", "Skin", "Hair", "Tattoo", "Wings", "Tail", "Faction", "Portrait", "Sound Set") if name in values and not (name == "Tail" and str(values.get("Phenotype")) in (riding.NORMAL, riding.LARGE))]
    lines = [f"{first or ('Made' if person.base else 'There already:' if person.ready else 'Changed')} {person.title!r}{'' if first else f', blueprint {person.code}'}: {', '.join(filter(None, who))}."]
    look += [f"{name.lower()} {values[name]}" for name in levels.SCORES.values() if name in values]
    lines += [f"Chosen or said: {'; '.join(look)}."] if look else []
    worn = [wardrobe.blueprint(str(i.get("EquippedRes") or i.get("TemplateResRef")).lower(), files, haks) for i in fields.get("Equip_ItemList", []) if i.struct_id < 1 << 14]
    names = [called({"FirstName": item.get("LocalizedName")}) for item in worn if item]
    lines += [f"Wears: {', '.join(names)}."] if names and not person.ready else []
    if names and not person.ready and holds_unseen(fields, worn, rules):
        lines.append("Nobody sees the weapon, for this body is a single model that shows nothing in its hands. Ogres, orcs and goblins show theirs.")
    lines += [f"{text[:1].upper()}{text[1:]}." for text in person.told]
    return " ".join([*lines, *([f"Not used: {', '.join(map(repr, person.unused))}."] if person.unused else [])])
