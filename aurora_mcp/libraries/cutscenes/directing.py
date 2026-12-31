"""What somebody says about a cutscene, taken apart into what happens in it, one moment after the other: where the camera is and how it moves, who says and does what, when the screen gets dark. Library "cutscenes".
"The screen fades in. The camera circles the altar, then it looks at the priest, who says 'You are too late.'" No place is known here: filming.py looks for the altar and the priest, and says when each moment begins"""
import re
from typing import NamedTuple

import notices
from notices import HOLE, QUOTE, WHENEVER

_N = notices._N
SPAN = re.compile(rf"\b(?:for|during|over|within|lasting|takes?|in)\s+(?:about\s+|around\s+|some\s+)?(?P<n>{_N})\s*-?\s*(?P<unit>s|secs?|seconds?|min|minutes?)\b(?:\s+long)?", re.I)
SCENE = r"(?:cut-?\s?scenes?|cinematics?|(?:short\s+|little\s+)?(?:film|movie)|(?:opening|intro(?:ductory|duction)?|closing|final)\s+scene|intro\s+(?:film|movie))"
IS_SCENE = re.compile(rf"\b{SCENE}\b", re.I)
HEAD = re.compile(rf"^\W*(?:(?:please|now|then|there\s+is|there's|i\s+want|i'd\s+like|let\s+there\s+be|make|makes|play|plays|show|shows|create|write|add|put|have|start|starts|begin|begins|gets?|a|an|the|this|that|new|short|small|little|long|nice|dramatic|epic|quick|it|me|us|them|they|see|sees|watch|with|as)\s+)*{SCENE}(?!\w)"
                  rf"(?:\s*,?\s*(?:(?:is\s+)?(?:named|called|titled|entitled)\s+(?P<name>{HOLE}|(?:the\s+)?[A-Z][\w'’-]*(?:\s+(?:of|the|and|in|[A-Z][\w'’-]*))*)))?(?:\s+(?:plays?|starts?|begins?|is\s+(?:shown|played)|runs?))?(?:\s+(?:in\s+which|where|that\s+shows|which\s+shows|showing|there))?(?:\s*[:,-])?\s*", re.I)
BEGINS = re.compile(rf"\b(?:{WHENEVER})\s+(?!that\b|then\b)[^,:;.\n{HOLE}]+?(?=\s*(?:[,:;.\n{HOLE}]|$)|\s+(?:show|shows|play|plays|start|starts|begin|begins|run|make|there\s+is|we\s+see|they\s+see)\b|\s+(?:an?|the)\s+(?:[\w-]+\s+)?{SCENE}|\s+the\s+(?:camera|screen)\b)", re.I)
JOINTS = re.compile(r"\s*(?:[.;:!?\n]+(?=\s|$)|(?<=\ue120)(?=\s+(?-i:[A-Z]))|,?\s*\b(?:and\s+)?(?:then|afterwards?|after\s+that|next|finally|at\s+last|in\s+the\s+end|at\s+the\s+end|meanwhile|at\s+the\s+same\s+time|while|as)\b\s*,?|,\s*(?:and\s+|but\s+)?|\s+(?:and|but)\s+(?=\S)|\s+before\s+(?=(?:he|she|it|they|the\s+(?:camera|screen))\s)|(?:\s*,)?\s+(?=who\s))\s*", re.I)

SLOW, FAST = re.compile(r"\b(?:very\s+)?(?:slow(?:ly)?|gently|gradually|calmly|softly)\b", re.I), re.compile(r"\b(?:very\s+)?(?:quick(?:ly)?|fast|swiftly|suddenly|rapidly|abruptly)\b", re.I)
HIGH = [("top", r"(?:from\s+)?(?:straight|directly|right|exactly)\s+(?:from\s+)?above|(?:from\s+)?(?:a\s+)?bird'?s?[- ]eye(?:\s+view)?|(?:from\s+)?the\s+(?:ceiling|sky)"),
        ("above", r"(?:from\s+)?(?:high\s+)?(?:up\s+)?above(?!\s+(?:the|an?|his|her|their|its?|them|him)\b)|from\s+(?:high\s+up|up\s+high|on\s+high)|from\s+over\s+(?:it|them|him|her)"), ("below", r"from\s+(?:down\s+)?(?:below|beneath|the\s+(?:ground|floor))|(?:from\s+)?low\s+(?:on|over|above)\s+the\s+(?:ground|floor)|from\s+(?:low\s+)?down")]
NEAR = [("very close", r"(?:from\s+)?very\s+(?:near|close(?:\s+up)?)|(?:an?\s+)?extreme\s+close-?\s?up(?!\s+(?:of|on)\b)|only\s+(?:his|her|their|the)\s+face|(?:on\s+)?(?:his|her|their)\s+face"), ("close", r"(?:in\s+(?:a\s+)?|as\s+a\s+|a\s+|from\s+)?close(?:-?\s?up)?(?:\s+to\s+(?:it|him|her|them))?|(?:from\s+)?near(?:by)?|from\s+up\s+close"),
        ("far", r"from\s+(?:very\s+)?(?:far(?:\s+away)?|a\s+(?:great\s+)?distance|afar)|(?:in\s+|as\s+)?a\s+(?:wide|long)\s+shot(?!\s+(?:of|on|over)\b)|from\s+(?:the\s+)?far")]
SIDE = [("behind", r"from\s+(?:behind|the\s+back)|over\s+(?:his|her|their)\s+shoulders?"), ("front", r"from\s+(?:in\s+front|the\s+front|before)|into\s+(?:his|her|their)\s+face"), ("left", r"from\s+(?:the|his|her|their|its)\s+left(?:\s+side)?"), ("right", r"from\s+(?:the|his|her|their|its)\s+right(?:\s+side)?"),
        ("side", r"from\s+(?:the|one)\s+side|in\s+profile"), *((way, rf"from\s+the\s+{way}") for way in ("northeast", "northwest", "southeast", "southwest", "north", "east", "south", "west"))]
METERS = re.compile(r"\bfrom\s+(?:about\s+)?(?P<far>\d+(?:\.\d+)?)\s*(?:m|meters?|metres?)\b(?:\s+away)?", re.I)
PART = [(180, r"half(?:[- ]?way)?(?:\s+a(?:\s+circle)?)?(?=\s+(?:around|round)\b)|half\s+a\s+(?:circle|turn)"), (90, r"a\s+quarter(?:\s+(?:of\s+the\s+way|circle|turn))?"), (720, r"twice|two\s+times")]

CAMERA = r"(?:the\s+)?(?:camera|view|picture|shot|lens|eye\s+of\s+the\s+camera)|we"
_GOES = r"fl(?:y|ies)|flying|move[sd]?|moving|glides?|gliding|goes|go|going|travels?|pans?|panning|sweeps?|sweeping|drifts?|floats?|rides?|swings?|swoops?|comes?|runs?|dives?|wanders?|turns?|slides?|sails?|walks?"
_ON = r"(?:from\s+(?P<start>[^.;]+?)\s+)?(?:(?:over|along|through|down|up|across|past)\s+(?P<over>[^.;]+?)\s+)?(?:back\s+)?(?:to(?:wards?)?|into|up\s+to|down\s+to|over\s+to|onto|at)\s+(?P<on>.+)"
SHOTS = [("circle", r"(?:circl(?:es?|ing)|orbits?|orbiting)(?:\s+(?:around|round|over|above))?\s+(?P<on>.+)"), ("circle", rf"(?:{_GOES})\s+(?:slowly\s+)?(?:once\s+|all\s+the\s+way\s+|in\s+a\s+circle\s+)?(?:around|round)\s+(?P<on>.+)"),
         ("in", r"zooms?\s+in(?:\s*(?:on|to|at|onto)\s+(?P<on>.+))?|(?:comes?|moves?|goes|gets?|draws?)\s+(?:closer|nearer|in)(?:\s+to\s+(?P<on2>.+))?"),
         ("out", r"zooms?\s+out(?:\s+(?:from|of|to)\s+(?P<on>.+))?|(?:pulls?|moves?|goes|draws?|flies|backs?)\s+(?:back|away|out)(?:\s+from\s+(?P<on2>.+))?"),
         ("up", r"(?:(?:ris(?:es?|ing)|climbs?|ascends?|lifts?)(?:\s+up(?:wards?)?)?|(?:goes|moves?|flies)\s+(?:up|upwards?))(?:\s+(?:above|over|from)\s+(?P<on>.+))?"), ("down", r"(?:(?:sinks?|descends?|lowers?)(?:\s+down(?:wards?)?)?|(?:comes?|goes|moves?|flies)\s+down(?:wards?)?)(?:\s+(?:to|on|onto|over)\s+(?P<on>.+))?"),
         ("follow", r"(?:follows?|following|tracks?|goes\s+with|stays?\s+with|accompan(?:y|ies))\s+(?P<on>.+)"),
         ("look", r"(?:looks?|looking|gaz(?:es?|ing)|peers?|stares?)\s+(?:down\s+|up\s+|back\s+|out\s+)?(?:at|on|onto|over|into|to(?:wards?)?)\s+(?P<on>.+)|(?:shows?|showing|sees?|seeing|watch(?:es)?|frames?|captures?|focus(?:es)?\s+on|focusing\s+on|rests?\s+on|stays?\s+(?:on|at)|remains?\s+(?:on|at)|lingers?\s+on|is\s+(?:on|at)|cuts?\s+(?:back\s+)?to|jumps?\s+(?:back\s+)?to|switch(?:es)?\s+(?:back\s+)?to|begins?\s+(?:at|on|with)|starts?\s+(?:at|on|with)|opens?\s+(?:at|on|with)|ends?\s+(?:at|on|with))\s+(?P<on2>.+)"),
         ("travel", rf"(?:{_GOES})\s+{_ON}"), ("travel", rf"(?:{_GOES})\s+(?:over|along|through|down|across|past)\s+(?P<on>.+)")]
SHOTS = [(kind, re.compile(rf"^(?:{pattern})$", re.I)) for kind, pattern in SHOTS]
BARE = re.compile(r"^(?:an?\s+|the\s+)?(?:(?P<very>extreme\s+close-?\s?up)|(?P<close>close-?\s?up)|(?P<far>(?:wide|long)\s+shot)|view|shot|look)\s+(?:of|on|at|over)\s+(?P<on>.+)$", re.I)  # "a close-up of the altar"

DARK = re.compile(r"\bfad(?:es?|ing)\s+(?:slowly\s+|quickly\s+)?(?:out|(?:in)?to\s+(?:black|dark(?:ness)?))\b|\b(?:screen|picture|everything|it|all)\s+(?:goes|gets|turns|becomes|is|stays|grows)\s+(?:slowly\s+|all\s+)?(?:black|dark)\b|^(?:an?\s+)?black\s+screen$|^(?:it\s+)?(?:begins|starts|ends)\s+(?:in|with)\s+(?:the\s+)?(?:black|dark(?:ness)?|a\s+black\s+screen)$", re.I)
BRIGHT = re.compile(r"\bfad(?:es?|ing)\s+(?:slowly\s+|quickly\s+)?(?:back\s+)?(?:in|(?:in\s+)?from\s+(?:black|(?:the\s+)?dark(?:ness)?))\b(?!\s*to\b)|\b(?:screen|picture|everything|it|all)\s+(?:goes|gets|turns|becomes|grows)\s+(?:slowly\s+)?(?:bright|light)(?:\s+again)?\b|\bthe\s+(?:screen|picture)\s+(?:comes\s+back|clears)\b", re.I)
SHOWN = re.compile(rf"\b(?:text|words?|title|line|letters?|message|caption|appears?|stands?|shows?|is\s+(?:shown|written)|written|on\s+(?:the|a\s+black)\s+screen|fades?\s+in|floats?)\b", re.I)
VOICE = re.compile(r"^(?:an?|the)\s+(?:[\w-]+\s+)*(?:voice|narrator|storyteller)(?:\s+from\s+.+)?$", re.I)
SAYS = r"(?:says?|said|saying|speaks?|shouts?|yells?|whispers?|asks?|cr(?:y|ies)(?:\s+out)?|calls?(?:\s+out)?|answers?|repl(?:y|ies)|mutters?|murmurs?|growls?|hisses|laughs?|tells?|adds?|continues?|exclaims?|announces?|begs?|warns?|commands?|orders?|greets?|roars?|chants?|sings?)"
SAID = re.compile(rf"^(?:(?P<who>[^{HOLE}]{{1,60}}?)\s+)?(?P<how>{SAYS})\b(?P<to>[^{HOLE}]{{0,60}}?)\s*[:,]?\s*{HOLE}\W*$", re.I)
SAID_FIRST = re.compile(rf"^{HOLE}\W*\s*(?P<how>{SAYS})\s+(?P<who>[^{HOLE}]{{1,60}}?)$", re.I)
WALKS = re.compile(r"^(?:(?P<who>.{1,60}?)\s+)?(?P<how>walks?|walking|goes|go|runs?|running|steps?|hurr(?:y|ies)|comes?|marche?s?|strides?|creeps?|sneaks?|staggers?|flees?|rush(?:es)?|charges?|approach(?:es)?|moves?|returns?|limps?|wanders?)\s+(?:(?:slowly|quickly|up|down|over|back|away|forward|out)\s+)*(?:from\s+[^.;]+?\s+)?(?:to(?:wards?)?|into|onto|up\s+to|at|before|in\s+front\s+of|behind|beside|through|out\s+of|(?<=approach)|(?<=approaches))\s*(?P<to>.+)$", re.I)
RUNS = re.compile(r"^(?:runs?|running|hurr|flees?|rush|charge)", re.I)
FACES = re.compile(r"^(?:(?P<who>.{1,60}?)\s+)?(?:turns?(?:\s+(?:around|round))?|looks?|faces?|gaz(?:e|es)|stares?|points?)\s+(?:(?:to(?:wards?)?|at|up\s+at|down\s+at)\s+)?(?P<to>(?:the|an?|his|her|their|him|them|each)\b.*|[A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*)*)$")
# what somebody does -> (the words, the number of the movement in the game, seconds, 0 for one that ends by itself, how the movement is called in a model)
DOES = {"bows": (r"bows?(?:\s+(?:deeply|low|down))?|curts(?:y|ies|eys?)", 105, 0, "bow"), "kneels": (r"kneels?(?:\s+down)?|(?:falls?|goes|drops?|sinks?)\s+(?:down\s+)?(?:to|on|onto)\s+(?:his|her|their|its)\s+knees?|meditates?", 3, 4, "meditate"), "prays": (r"prays?|worships?|begs?\s+the\s+gods?", 4, 5, "worship"),
        "laughs": (r"laughs?(?:\s+(?:loudly|out\s+loud|madly))?|giggles?|chuckles?", 11, 3, "tlklaugh"), "cheers": (r"cheers?|celebrates?|rejoices?", 109, 0, "victoryfr"), "salutes": (r"salutes?", 104, 0, "salute"), "waves": (r"waves?|beckons?|greets?", 107, 0, "greeting"), "mocks": (r"mocks?|taunts?|threatens?|shakes?\s+(?:his|her|their)\s+fists?", 108, 0, "taunt"),
        "drinks": (r"drinks?|(?:empties|raises?)\s+(?:his|her|their|a|the)\s+(?:cup|mug|goblet|glass)", 113, 0, "drink"), "reads": (r"reads?(?:\s+(?:in\s+)?(?:a|the|his|her|their)\s+(?:book|scroll|letter|paper)s?)?", 112, 0, "read"),
        "casts": (r"casts?(?:\s+(?:a|the|his|her|their|an)\s+(?:\w+\s+)?spells?)?|conjures?|chants?|raises?\s+(?:his|her|their|both)\s+(?:hands?|arms?|staff)|works?\s+magic|performs?\s+(?:a|the|his|her|their)\s+(?:\w+\s+)?ritual", 18, 4, "conjure1"), "looks around": (r"looks?\s+(?:around|about|into\s+the\s+distance|far\s+away|out)", 5, 4, "lookfar"),
        "falls": (r"falls?(?:\s+(?:down|over|dead|to\s+the\s+(?:ground|floor)))?|collapses?|drops?\s+(?:dead|to\s+the\s+(?:ground|floor))|lies\s+(?:down|dead)|dies", 17, 6, "deadbck"), "trembles": (r"trembles?|shakes?|shivers?|convulses?|writhes?|twitch(?:es)?", 20, 3, "spasm"), "bends down": (r"bends?\s+down|(?:picks?|lifts?)\s+(?:something|it|them)\s+up|picks?\s+up\s+.+|reach(?:es)?\s+(?:down|for\s+.+)|searches\s+the\s+(?:ground|floor)", 12, 3, "getlow"),
        "opens": (r"(?:pulls?|opens?|pushes|touch(?:es)?|uses?)\s+(?:the|a|an|it)\b.*", 13, 2, "getmid"), "sits down": (r"sits?(?:\s+down)?(?:\s+on\s+the\s+(?:ground|floor))?", 7, 6, "sitcross"), "pleads": (r"pleads?|begs?|implores?", 9, 4, "tlkplead"), "dances": (r"dances?|jumps?(?:\s+for\s+joy)?", 110, 0, "victorymg"),
        "scratches the head": (r"scratch(?:es)?\s+(?:his|her|their|its)\s+(?:head|chin|beard)|wonders?|thinks?", 102, 0, "pausesh"), "shakes the head": (r"shakes?\s+(?:his|her|their|its)\s+heads?|(?:turns?|looks?)\s+away", 100, 0, "hturnl"), "yawns": (r"yawns?|stretches", 103, 0, "pausebrd"), "sways": (r"sways?|is\s+drunk", 15, 4, "pausepsn"), "talks": (r"talks?|speaks?|argues?|explains?", 8, 4, "tlknorm"), "shouts": (r"shouts?|yells?|screams?|rages?", 10, 3, "tlkforce")}
# what the game has no movement for: it stands over their head, as players write it, and the body does what comes nearest
SHOWS = {"weeps": (r"weeps?|cr(?:y|ies)|sobs?|sheds?\s+(?:a\s+tear|tears)|(?:is|are)\s+in\s+tears", 14, 4, "pausetrd"), "sighs": (r"sighs?(?:\s+(?:deeply|heavily))?", 14, 3, "pausetrd"), "nods": (r"nods?(?:\s+(?:slowly|sadly))?", 8, 3, "tlknorm"),
         "smiles": (r"smiles?|grins?", 8, 3, "tlknorm"), "frowns": (r"frowns?|scowls?", 10, 3, "tlkforce"), "whistles": (r"whistles?", 8, 3, "tlknorm"), "applauds": (r"applauds?|claps?(?:\s+(?:his|her|their)\s+hands)?", 109, 3, "victoryfr")}
DOES |= SHOWS
DOING = [(name, re.compile(rf"^(?:(?P<who>.{{1,60}}?)\s+)?(?:{pattern})(?:\s+(?:to|before|at|towards?|in\s+front\s+of)\s+(?P<to>.+))?$", re.I)) for name, (pattern, *_) in DOES.items()]
# what is seen without anybody doing it -> (the words, the number of the effect in the game)
EFFECTS = {"lightning": (r"(?:a\s+)?(?:flash\s+of\s+|bolt\s+of\s+)?lightning(?:\s+bolt)?\s+(?:strikes?|hits?|flash(?:es)?)", 75), "the ground shakes": (r"(?:the\s+)?(?:ground|earth|floor|whole\s+\w+|walls?|room|hall|screen)\s+(?:shakes?|trembles?|quakes?)|an?\s+earthquake(?:\s+shakes)?", 286),
           "fire": (r"(?:an?\s+|the\s+)?(?:fire\s?balls?|flames?|fire|explosions?|blast)\s+(?:bursts?|explodes?|erupts?|strikes?|hits?|goes\s+off|shoots?)(?:\s+up|\s+out)?", 260), "smoke": (r"(?:an?\s+)?(?:puff\s+of\s+|cloud\s+of\s+)?smoke\s+(?:rises|appears|puffs|covers|swallows|billows)", 263),
           "holy light": (r"(?:an?\s+|the\s+)?(?:holy|bright|golden|white|divine)\s+light\s+(?:falls|shines|strikes|appears|comes\s+down)", 184), "dark magic": (r"(?:an?\s+|the\s+)?(?:dark|evil|unholy|black)\s+(?:magic|light|power|energy)\s+(?:rises|bursts|appears|shines|strikes|flows)", 187), "magic": (r"(?:an?\s+|the\s+)?(?:magic|spell|arcane\s+\w+)\s+(?:bursts|explodes|flares|appears|strikes)", 477)}
SEEN = [(name, re.compile(rf"^(?:{pattern})(?:\s+(?:into|on|onto|at|from|around|over|before|behind|beside|near|out\s+of|to|of)\b)?(?:\s+(?P<on>.+))?$", re.I)) for name, (pattern, _) in EFFECTS.items()]
# what is heard -> (the words, the sound of the game). Whoever makes it is where it comes from, if they are there
NOISES = {"a bell": (r"(?:an?\s+|the\s+)?(?:\w+\s+)?bells?\s+(?:rings?|tolls?|chimes?|sounds?)", "as_cv_belltower1"), "thunder": (r"(?:the\s+)?thunder(?:\s+(?:rolls|rumbles|roars|crashes|is\s+heard))?", "as_wt_thundercl1"), "a gong": (r"(?:an?\s+|the\s+)?gong\s+(?:sounds|rings)", "as_cv_gongring1"),
          "a howl": (r"(?P<who>.{1,40}?)\s+howls?(?:\s+at\s+the\s+moon)?", "as_an_wolfhowl1"), "barking": (r"(?P<who>.{1,40}?)\s+barks?", "as_an_dogbark1"), "a growl": (r"(?P<who>.{1,40}?)\s+(?:growls?|snarls?|roars?)", "as_an_bearwolf1"), "crows": (r"(?:the\s+|some\s+)?(?:crows?|ravens?)\s+(?:caws?|cries|cry|croaks?)", "as_an_crows1"),
          "an owl": (r"(?:an?\s+|the\s+)?owl\s+(?:hoots|calls|cries)", "as_an_owlhoot1"), "a scream": (r"(?:an?\s+)?(?:woman|girl|lady)(?:'s)?\s+scream(?:s|\s+is\s+heard)?", "as_pl_screamf1"), "a man's scream": (r"(?:an?\s+)?(?:man\s+screams|(?:scream|man's\s+scream)\s+is\s+heard)", "as_pl_screamm1"), "glass": (r"(?:some\s+|the\s+)?glass\s+(?:breaks|shatters)", "as_cv_glasbreak1")}
HEARD = [(name, re.compile(rf"^(?:{pattern})$", re.I)) for name, (pattern, _) in NOISES.items()]
MUSIC = [("stop", re.compile(r"^(?:the\s+)?music\s+(?:stops|ends|falls\s+silent|fades(?:\s+out)?|is\s+silent)$|^(?:no|without)\s+music$|^silence$", re.I)), ("battle", re.compile(r"^(?:the\s+)?(?:battle|fight(?:ing)?|combat)\s+music\s+(?:plays|starts|begins|sounds|sets\s+in)$|^(?:with\s+)?battle\s+music$", re.I)),
         ("play", re.compile(r"^(?:the\s+)?music\s+(?:plays|starts|begins|sounds|comes\s+back|sets\s+in)(?:\s+again)?$", re.I))]
WAITS = re.compile(rf"^(?:nothing\s+happens|(?:it\s+)?waits?|a\s+(?:short\s+)?pause|pauses?|silence|everything\s+is\s+(?:still|quiet))(?:\s+(?:of\s+)?(?P<n>{_N})\s*-?\s*(?P<unit>s|secs?|seconds?))?$", re.I)
STAYS = re.compile(r"^(?:stays?|remains?|rests?|waits?|holds?|lingers?|stands?)(?:\s+(?:there|here|still|on\s+it))*$", re.I)
OWNER = re.compile(r"\b(?:he|she|they|it|him|her|them|who)\b", re.I)
HERO = re.compile(r"^(?:(?:the|our|your|my|a)\s+)?(?:players?|heroes|hero|party|adventurers?|player\s+characters?|pcs?|you)$", re.I)
FILLS = re.compile(r"^(?:(?:and|then|now|there|also|but|so|first(?:ly)?|here|please|slowly|once|again|too|a\s+moment|the\s+end|both|of\s+it|it|with\s+it)\W*)*$", re.I)
TITLES = re.compile(r"\bwith(?:\s+the)?\s+(?:subtitles?|lines?\s+(?:below|at\s+the\s+bottom))\b|\bsubtitled?\b", re.I)
PLAIN = re.compile(r"\b(?:in|with)\s+(?:the\s+)?(?:(?:game'?s\s+)?(?:plain|small|normal|usual)\s+(?:letters|texts?)|speech\s+bubbles)\b|\b(?:the\s+)?(?:lines|words|texts?)\s+(?:stand\s+|float\s+)?(?:over|above)\s+their\s+heads?\b|\bwithout\s+(?:a\s+)?hak\b", re.I)
NO_BARS = re.compile(r"\b(?:without|no)\s+(?:the\s+|any\s+)?(?:black\s+)?(?:bars?|stripes?|letterbox(?:es|ing)?)\b", re.I)
NO_SKIP = re.compile(r"\b(?:(?:it\s+)?(?:can'?t|cannot|can\s+not|must\s+not|may\s+not|should\s+not)\s+be\s+(?:skipped|broken\s+off|cancell?ed)|(?:not|no)\s+(?:skippable|skipping)|nobody\s+can\s+skip(?:\s+it)?)\b", re.I)


class Moment(NamedTuple):
    do: str            # shot, says, walks, faces, does, dark, bright, text, effect, sound, music, waits
    who: str = ""      # who says or does it, as the user names them
    on: str = ""       # what the camera looks at, where somebody walks to or looks at, where an effect is seen. "" of a shot: what it looked at before
    how: str = "look"  # of a shot: look, circle, travel, in, out, up, down, follow. Of all others which movement, effect, music
    start: str = ""    # where a travelling camera begins
    text: str = ""     # what is said, or stands on the screen
    row: object = None  # of a text on the screen: the notices.Notice
    lasts: float = 0.0  # seconds, 0: nobody said it
    pace: str = ""     # slow, fast
    high: str = ""     # top, above, below
    near: str = ""     # very close, close, far
    far: float = 0.0   # meters
    side: str = ""     # behind, front, left, right, side, north ...
    turns: int = 360   # of a circle
    run: bool = False
    then: bool = False  # only once all before it is done


class Script(NamedTuple):
    name: str
    starts: object     # a notices.Notice with when, of, often, only. when "": nobody said it
    moments: list
    lost: list
    plain: bool        # the game's own small letters over their heads, and no hak. Else titles and lines are large ones as in a film, see filmtype.py
    bars: bool         # black bars above and below
    fixed: bool        # nobody can skip it


def held(what):
    """The words with each text as a HOLE -> (words, [texts])"""
    texts = []

    def taken(hit):
        texts.append(next(filter(None, hit.groups())))
        return HOLE
    return QUOTE.sub(taken, what), texts


def filled(words, texts):
    """And back again, for what is told"""
    left = iter(texts)
    return re.sub(HOLE, lambda _: f"\"{next(left, '')}\"", words)


def about(piece):
    """What a piece says about how, taken out of it -> (what is left, {field: value})"""
    given = {}

    def take(pattern):
        nonlocal piece
        if hit := (pattern if hasattr(pattern, "search") else re.compile(rf"(?<![\w-])(?:{pattern})(?![\w-])", re.I)).search(piece):
            piece = " ".join(f"{piece[:hit.start()]} {piece[hit.end():]}".split()).strip(" ,")
        return hit
    if hit := take(SPAN):
        given["lasts"] = notices.number(hit["n"]) * (60 if hit["unit"].lower().startswith("m") else 1)
    if hit := take(METERS):
        given["far"] = float(hit["far"])
    for name, table in (("high", HIGH), ("near", NEAR), ("side", SIDE), ("turns", PART)):
        for value, pattern in table:
            if name == "near" and value == "close" and re.search(r"\bclose(?:-?\s?up)\s+(?:of|on)\b|\b(?:close|near)\s+(?!to\s+(?:it|him|her|them)\b)(?:to\s+)?(?:the|an?|his|her)\b", piece, re.I):
                continue
            if take(pattern):
                given[name] = value
                break
    for value, pattern in (("slow", SLOW), ("fast", FAST)):
        if take(pattern):
            given["pace"] = value
    return piece, given


NAMED = re.compile(rf"^\W*(?!(?:{CAMERA})\b)(?:(?:the|an?|then|and)\s+)*(?!.*(?:{SHOWN.pattern}|\b(?:scene|title|screen|says?|asks?|bright|dark)\b))[\w'-]+(?:\s+[\w'-]+){{0,3}}$", re.I)


TITLED = re.compile(r"^\W*(?:(?:and|then)\s+)*(?:(?:the|a|an)\s+)?(?:[\w-]+\s+)?(?:words?|texts?|title|line|caption|letters)\W*$", re.I)


def cut(words):
    """The words in pieces that say one thing each -> [(what joins it to the one before, the piece)]"""
    out, at, joint = [], 0, ""
    for hit in JOINTS.finditer(words):
        if hit.end() == hit.start() or words[at:hit.start()].endswith(HOLE) and re.match(rf"{SAYS}\s", words[hit.end():], re.I):  # "'Peace at last', says Tom"
            continue
        if hit[0].strip() == ":" and words[hit.end():hit.end() + 1] == HOLE and (NAMED.match(words[at:hit.start()]) or TITLED.match(words[at:hit.start()])):  # Aldric: "Come nearer."
            continue
        out.append((joint, words[at:hit.start()]))
        at, joint = hit.end(), " ".join(hit[0].lower().split())
    return [(joint, piece.strip(" ,.;:!?-")) for joint, piece in [*out, (joint, words[at:])] if piece.strip(" ,.;:!?-")]


class Director:
    """Goes through the pieces and remembers of whom was spoken last, for "then she bows" says no name"""
    def __init__(self, texts):
        self.texts, self.at, self.out, self.lost = texts, 0, [], []
        self.then = False
        self.one = ""  # the last single one: after "the guards salute" a "he" is still the king
        self.camera, self.last, self.waiting = True, "", []  # whether the camera was spoken of last, who was, and who stands there without a verb yet: "the king and the queen walk"

    def text(self, many):
        those = self.texts[self.at:self.at + many]
        self.at += many
        return those

    def named(self, who):
        """Whoever "he", "she" and "who" are -> their names in the user's words"""
        who = re.sub(r"^(?:both|all|and|now|there)\s+", "", (who or "").strip(), flags=re.I)
        if not who or OWNER.fullmatch(who):
            return self.one if re.fullmatch(r"he|she|him|her", who, re.I) and self.one else self.last
        self.remember(who)
        return who

    def remember(self, who):
        self.last = who
        if not re.search(r"(?<!s)s$|\b(?:and|all|both|two|three|people|men|women|children|everybody|everyone)\b", who, re.I) or re.match(r"[A-Z]\w*$", who) and not re.match(r"(?:Every|All|Both)", who):
            self.one = who

    def add(self, moment, given=None):
        fields = {name: value for name, value in (given or {}).items() if moment.do == "shot" or name in ("lasts", "pace")}
        self.out.append(moment._replace(then=self.then, **fields))
        self.camera = moment.do == "shot"
        return True

    def shot(self, piece, given, told):
        """told: whether the camera itself was named"""
        if hit := BARE.match(piece):
            return self.add(Moment("shot", on=self.target(hit["on"])), ({"near": "very close"} if hit["very"] else {"near": "close"} if hit["close"] else {"near": "far"} if hit["far"] else {}) | given)
        for how, pattern in SHOTS:
            if not (hit := pattern.match(piece)):
                continue
            its = hit.groupdict()
            on = its.get("on") or its.get("on2") or ""
            if how == "travel" and its.get("start") and not on:
                continue
            if how == "look" and re.match(r"(?:up|down|back|out)$", on, re.I):
                continue
            return self.add(Moment("shot", on=self.target(on), how=how, start=its.get("start") or its.get("over") or ""), given)
        return False

    def target(self, words):
        words = re.sub(r"\s+(?:again|there|here)$", "", (words or "").strip(), flags=re.I)
        if not words or OWNER.fullmatch(words):
            return "" if not words or words.lower() == "it" else self.one if re.fullmatch(r"he|she|him|her", words, re.I) and self.one else self.last
        self.remember(words)
        return words

    def take(self, joint, piece, after):
        """One piece -> whether it was understood"""
        many, self.then = piece.count(HOLE), bool(re.search(r"\b(?:then|after\w*|next|finally|last|end)\b", joint))
        plain = re.sub(r"^(?:and|then|now|but|so|first(?:ly)?|there|please|again|while|as|in\s+which|where|with)\s+(?=\S)", "", piece, flags=re.I)
        if hit := WAITS.match(plain):
            return self.add(Moment("waits", lasts=notices.number(hit["n"]) if hit["n"] else 2.0))
        if not many and (DARK.search(plain) or BRIGHT.search(plain)):
            _, given = about(plain)
            return self.add(Moment("bright" if BRIGHT.search(plain) and not DARK.search(plain) else "dark", how=""), given)
        for how, pattern in MUSIC:
            if pattern.match(plain):
                return self.add(Moment("music", how=how))
        if many:
            return self.spoken(plain, many)
        rest, given = about(plain)
        named = re.match(rf"^(?:{CAMERA})\s+(?:(?:now|then|slowly|also)\s+)*(?=\S)", rest, re.I)
        verb = rest[named.end():] if named else re.sub(r"^it\s+", "", rest, flags=re.I) if self.camera else rest
        if (named or self.camera or BARE.match(rest) or re.match(r"(?:zoom|close-?\s?up|cut\s+to)", rest, re.I)) and self.shot(verb, given, bool(named)):
            return True
        if (named or self.camera) and STAYS.match(verb):
            return self.add(Moment("waits", lasts=given.get("lasts", 2.0)))
        if not rest and given:  # "from above", "for five seconds": that is about the moment before
            if self.out:
                self.out[-1] = self.out[-1]._replace(**{name: value for name, value in given.items() if self.out[-1].do == "shot" or name in ("lasts", "pace")})
            return True
        for name, pattern in SEEN:
            if hit := pattern.match(rest):
                return self.add(Moment("effect", on=self.target(hit["on"]), how=name), given)
        for name, pattern in HEARD:
            if hit := pattern.match(rest):
                return self.add(Moment("sound", on=self.named(hit.groupdict().get("who")) if hit.groupdict().get("who") else "", how=name))
        if self.acted(plain, given):
            return True
        if FILLS.match(rest):
            return True
        if re.match(rf"^(?:(?i:the|an?|his|her|their|its|both)|[A-Z][\w'-]*)\b[^{HOLE}]*$", rest) and len(rest.split()) < 9:  # a name without a verb
            if after and after[0].endswith("and") and re.match(r".*\b(?:walk|go|run|bow|kneel|pray|laugh|cheer|salute|wave|fall|come|dance|turn|look|stand|say|shout)\b", after[1], re.I):
                self.waiting.append(rest)
                return True
            if self.out and self.out[-1].do == "shot" and (self.then or not re.search(r"[.;!?\n]", joint)) and not re.search(r"(?-i:^(?!(?i:the|an?|his|her|their|its|both)\b)\S+\s+(?!(?:of|the|and)\b)[a-z])", rest):  # "looks at the altar and the statue"
                self.last = rest
                return self.add(self.out[-1]._replace(on=rest, how="travel" if self.out[-1].how == "travel" else self.out[-1].how, lasts=0.0, start=""), given)
        return False

    def spoken(self, piece, many):
        texts = self.text(many)
        if many == 1 and (hit := re.fullmatch(rf"(?P<who>[^{HOLE}:]+?)\s*:\s*{HOLE}\W*", piece)) and NAMED.match(hit["who"]):
            return self.add(Moment("says", who=self.named(hit["who"]), how="says", text=texts[0]))
        if many == 1 and (hit := SAID.match(piece) or SAID_FIRST.match(piece)):
            who = (hit["who"] or "").strip()
            if VOICE.match(who):
                return self.add(Moment("text", text=texts[0], row=notices.Notice(text=texts[0], how="screen", at="bottom")))
            who, given = about(who)
            if re.fullmatch(rf"(?:{CAMERA})", who, re.I) or SHOWN.fullmatch(who):
                who = ""
            manner = re.sub(r"\s.*", "", hit["how"].lower())
            to = re.sub(r"^\s*(?:to|at)\s+", "", hit.groupdict().get("to") or "").strip()
            to, more = about(to)
            for name in self.together(who):
                self.add(Moment("says", who=name, on=to if re.match(r"(?:the|an?|his|her|him|them|[A-Z])", to) else "", how=manner, text=texts[0]), given | more)
            return True
        if many == 1 and (SHOWN.search(piece) or not re.search(r"\w{3}", piece.replace(HOLE, ""))):
            row = notices.one_of(re.sub(r"\b(?:the\s+screen|screen)\s+(?:shows?|says?)\b", "on the screen", piece, flags=re.I), texts[0])
            return self.add(Moment("text", text=texts[0], row=row._replace(when="", of="", over=""), lasts=row.seconds))
        self.lost.append(filled(piece, texts))
        return True

    def together(self, who):
        """The names of all who do it: those that still wait for a verb as well"""
        those, self.waiting = self.waiting, []
        who = self.named(who)
        return [*those, who] if who and who not in those else those or [""]

    def acted(self, piece, given):
        """Somebody walks, turns or does something"""
        bare, _ = about(piece)
        for one in dict.fromkeys((bare, piece)):
            if hit := FACES.match(one):
                if not re.fullmatch(rf"(?:{CAMERA})", hit["who"] or "", re.I) and not re.match(r"(?:around|about)", hit["to"]):
                    for name in self.together(hit["who"]):
                        self.add(Moment("faces", who=name, on=hit["to"]), given)
                    return True
            for name, pattern in DOING:
                if (hit := pattern.match(one)) and not re.fullmatch(rf"(?:{CAMERA})", hit["who"] or "", re.I):
                    for who in self.together(hit["who"]):
                        self.add(Moment("does", who=who, on=hit["to"] or "", how=name), given)
                    return True
            if (hit := WALKS.match(one)) and not re.fullmatch(rf"(?:{CAMERA})", hit["who"] or "", re.I):
                for who in self.together(hit["who"]):
                    self.add(Moment("walks", who=who, on=hit["to"], run=bool(RUNS.match(hit["how"])) or given.get("pace") == "fast"), given)
                return True
        return False


def read(what):
    """-> Script"""
    words, texts = held(" ".join(what.replace("’", "'").split(" ")))
    plain, open_, fixed = (bool(one.search(words)) for one in (PLAIN, NO_BARS, NO_SKIP))
    for one in (PLAIN, NO_BARS, NO_SKIP, TITLES):
        words = one.sub("", words)
    words, starts = begins(words)
    name, words, texts = headed(words, texts)
    director, pieces = Director(texts), cut(words)
    for n, (joint, piece) in enumerate(pieces):
        if not director.take(joint, piece, pieces[n + 1] if n + 1 < len(pieces) else None):
            director.lost.append(filled(piece, []))
            director.at += piece.count(HOLE)
    return Script(name, starts, director.out, director.lost, plain, not (plain or open_), fixed)


def begins(words):
    """What starts the scene, taken out of the words: "when they enter the crypt for the first time" -> (what is left, a Notice)"""
    for hit in BEGINS.finditer(words):
        one = notices.one_of(hit[0], "x")
        if not one.when:
            continue
        first = next(iter(re.finditer(r"[.;\n]", words)), None)
        if hit.start() > (first.start() if first else len(words)) and not IS_SCENE.search(words[max(0, hit.start() - 60):hit.end() + 60]):
            break  # "... The king falls. When he dies, ...": the scene has long begun
        end = hit.end()
        often = one.often
        if more := re.match(r"\s*,?\s*(?:but\s+)?(?:(?P<once>(?:only\s+|just\s+)?(?:once|the\s+first\s+time))|(?P<ever>(?:only\s+)?once\s+(?:for\s+ever|per\s+character)|never\s+again)|(?P<always>(?:every|each)\s+time|always))\b", words[end:], re.I):
            end += more.end()
            often = "ever" if more["ever"] else "always" if more["always"] else "once"
        return f"{words[:hit.start()].rstrip(' ,')} {words[end:].lstrip(' ,:')}".strip(), one._replace(text="", often=often)
    return words, notices.Notice()


def headed(words, texts):
    """"A cutscene named 'The dead king':" taken away -> (name, what is left, [texts])"""
    if not (hit := HEAD.match(words)):
        return "", words, texts
    name, before = hit["name"] or "", hit[0].count(HOLE)
    if name == HOLE:
        name, texts = texts[0], texts[1:]
    elif before:
        texts = texts[before:]
    return name.strip(), words[hit.end():], texts
