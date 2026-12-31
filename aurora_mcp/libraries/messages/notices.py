"""What somebody says about a text that appears for a moment: when it comes, where one reads it, for how long, in which color, and for whom. Library "messages".
read() takes the words apart, row() writes them down as the script au_show reads them, and told() says them back"""
import re
from typing import NamedTuple

import colortext

MOST_LINES, WIDE = 6, 60       # so many lines of so many letters stand at one place of the screen
SHORTEST, LONGEST = 3, 120     # seconds
HOLE, GAP = "\ue120", "\ue121"  # where a text stood that was taken out of the words, for what it says is no order, and where words stood that are understood already
HOLES = HOLE + GAP
QUOTE = re.compile(r"\"([^\"]+)\"|“([^”]+)”|«([^»]+)»|(?<!\w)'((?:[^']|(?<=\w)'(?=\w))+)'(?!\w)")
AFTER_COLON = re.compile(r":\s*(?P<text>[^:]+?)\s*$", re.S)
SAYS = re.compile(rf"\b(?:titled|entitled|called|named|title|heading|with\s+the\s+title)\s*:?\s*{HOLE}", re.I)
A_NUMBER = {word: n for n, word in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())} | {"a": 1, "an": 1, "fifteen": 15, "twenty": 20, "thirty": 30, "half a": 0.5, "a few": 4, "a couple of": 2}
_N = rf"(?:\d+(?:\.\d+)?|half\s+a|a\s+few|a\s+couple\s+of|{'|'.join(word for word in A_NUMBER if ' ' not in word)})"
N = rf"(?P<n>{_N})"
SPAN = rf"(?:about\s+|around\s+|some\s+)?{N}\s*-?\s*(?P<unit>s|secs?|seconds?|min|minutes?)\b(?:\s+long)?"
SOMEBODY = (r"(?:(?:the|a|any|some|each|every)\s+)?(?:players?|party|heroes|hero|characters?|adventurers?|visitors?|travell?ers?|pcs?|group|person|people|guests?|newcomers?|they|he|she|it|we|i|you|someone|somebody|anyone|anybody|everyone|everybody|one|whoever|who)")
WHENEVER = r"(?:when(?:ever)?|once|as\s+soon\s+as|each\s+time|every\s+time|if|after|the\s+moment(?:\s+that)?|the\s+first\s+time|upon|on)"
# (when, the word for it, whether what it is done to stands behind it or, "when the chest is opened", before it)
DOES = [("used", r"us(?:es?|ing)|pull(?:s|ing)?|push(?:es|ing)?|press(?:es|ing)?|touch(?:es|ing)?|click(?:s|ing)?(?:\s+on)?|read(?:s|ing)?|examin(?:es?|ing)|look(?:s|ing)?\s+at|activat(?:es?|ing)|ring(?:s|ing)?|turn(?:s|ing)?|pray(?:s|ing)?\s+at|drink(?:s|ing)?\s+from|sit(?:s|ting)?\s+(?:down\s+)?(?:on|in)"),
        ("opened", r"open(?:s|ing)?(?:\s+up)?"),
        ("broken", r"break(?:s|ing)?(?:\s+open)?|destroy(?:s|ing)?|smash(?:es|ing)?|shatter(?:s|ing)?"),
        ("dies", r"kill(?:s|ing)?|slay(?:s|ing)?|defeat(?:s|ing)?|beat(?:s|ing)?"),
        ("leave", r"leav(?:es?|ing)|exit(?:s|ing)?|go(?:es|ing)?\s+(?:out|away)(?:\s+(?:of|from))?|walk(?:s|ing)?\s+(?:out|away)(?:\s+(?:of|from))?|depart(?:s|ing)?(?:\s+from)?"),
        ("enter", r"enter(?:s|ing)?|arriv(?:es?|ing)(?:\s+(?:at|in))?|(?:com|walk|go|step|gett?|wander|run)(?:e?s|es|ing|e)?\s+(?:in(?:to|side)?|on(?:to)?|over|across|near|close\s+to|past|through|up\s+to|by|to)|cross(?:es|ing)?|pass(?:es|ing)?(?:\s+(?:by|through|over))?|approach(?:es|ing)?|reach(?:es|ing)?|"
                  r"near(?:s|ing)?|set(?:s|ting)?\s+foot\s+(?:in|on)(?:to)?|stand(?:s|ing)?\s+(?:on|in|at|before|in\s+front\s+of)|log(?:s|ging)?\s+in(?:to)?|join(?:s|ing)?|start(?:s|ing)?|begin(?:s|ning)?")]
PASSIVE = {"used": r"used|pulled|pushed|pressed|touched|clicked|read|examined|looked\s+at|activated|rung|turned", "opened": r"opened|open", "broken": r"broken|destroyed|smashed|shattered", "dies": r"killed|slain|defeated|beaten|dead", "enter": r"entered|crossed|approached|reached"}
ALONE = {"opened": r"opens?", "broken": r"breaks?|shatters?", "dies": r"dies?|falls?|is\s+dead"}  # "when the ogre dies": nobody else is named
STOPS = (rf"(?=\s*(?:$|[,.;:!?\n{HOLES}]|(?:and|then|but|show|shows|display|displays|a\s+(?:text|message|line|note|window|letter)|the\s+(?:text|message|line|words)|over|above|for\s+(?:the\s+)?(?:first|{_N})|for\s+about|for\s+half|"
         r"only|once|each|every|again|in\s+(?:red|the\s+chat)|at\s+night|at\s+the\s+(?:top|bottom)\s+of\s+the\s+screen|on\s+(?:the|their|his|her)\s+screen|to\s+(?:show|see|read|say)|there|a\s+voice|it\s+(?:says|reads|shows|should)|tell|write|float|flash|appear)\b))")
THING = rf"(?P<thing>(?:(?!\b(?:is|are|gets?|has|have|was)\b)[^,.;:!?\n{HOLES}])+?){STOPS}"
WHEN = [(when, re.compile(rf"\b(?:(?P<lead>{WHENEVER})\s+)?(?P<who>{SOMEBODY}|(?:the|each)\s+(?:first\s+)?\w+)\s+(?:first\s+|finally\s+|suddenly\s+|then\s+)?(?:{verb})(?:\s+{THING})?{STOPS}", re.I)) for when, verb in DOES]
WHEN += [(when, re.compile(rf"\b(?P<lead>{WHENEVER})\s+(?:{verb})(?:\s+{THING})?{STOPS}", re.I)) for when, verb in DOES]  # "on entering the crypt", "upon opening the chest"
IS_DONE = [(when, re.compile(rf"\b(?P<lead>{WHENEVER})\s+(?P<thing>(?:the|a|an|this|that|its|his|her|their)?\s*[^,.;:!?\n{HOLES}]+?)\s+(?:is|are|gets?|has\s+been|was)\s+(?:finally\s+|first\s+)?(?:{word})\b", re.I)) for when, word in PASSIVE.items()]
IS_DONE += [(when, re.compile(rf"\b(?P<lead>{WHENEVER})\s+(?!{SOMEBODY}\s)(?P<thing>[^,.;:!?\n{HOLES}]+?)\s+(?:{word}){STOPS}", re.I)) for when, word in ALONE.items()]
PLACE = re.compile(rf"\b(?P<at>at|on|by|near|beside|before|in\s+front\s+of|inside|in|over|under|behind)\s+(?P<thing>(?:the|a|an|this|that|room|\d)\b[^,.;:!?\n{HOLES}]*?|\d+(?:\.\d+)?\s*,\s*\d+(?:\.\d+)?){STOPS}", re.I)
SCREEN = r"(?:\s+(?:of|on)\s+(?:the|their|his|her|your|my|our)\s+(?:screen|display|monitor|window|view))"
AT = [("top left", rf"(?:in|at|on)?\s*(?:the\s+)?(?:top|upper)[\s-]+left(?:[\s-]+(?:hand\s+)?(?:corner|side))?{SCREEN}?"), ("top right", rf"(?:in|at|on)?\s*(?:the\s+)?(?:top|upper)[\s-]+right(?:[\s-]+(?:hand\s+)?(?:corner|side))?{SCREEN}?"),
      ("bottom left", rf"(?:in|at|on)?\s*(?:the\s+)?(?:bottom|lower)[\s-]+left(?:[\s-]+(?:hand\s+)?(?:corner|side))?{SCREEN}?"), ("bottom right", rf"(?:in|at|on)?\s*(?:the\s+)?(?:bottom|lower)[\s-]+right(?:[\s-]+(?:hand\s+)?(?:corner|side))?{SCREEN}?"),
      ("top", rf"(?:at|on|near|along)\s+(?:the\s+)?top(?:{SCREEN}|(?!\s+(?:of|floor|step|shelf|room)))"), ("bottom", rf"(?:at|on|near|along)\s+(?:the\s+)?bottom(?:{SCREEN}|(?!\s+(?:of|floor|step|shelf|room)))"),
      ("middle", rf"(?:in|at|on)\s+(?:the\s+)?(?:very\s+)?(?:middle|cent(?:er|re)){SCREEN}|(?:middle|cent(?:er|re)){SCREEN}|cent(?:er|re)d(?:{SCREEN}|\s+on\s+(?:the\s+)?screen)?")]
HOW = [("black", r"(?:on|over|with|to|behind\s+it)\s+(?:a\s+|the\s+)?(?:black|dark)\s+(?:screen|background)|(?:the\s+)?screen\s+(?:goes|turns|fades(?:\s+to)?|is|should\s+(?:go|be|turn|fade(?:\s+to)?))\s+(?:all\s+)?(?:black|dark)|fades?\s+to\s+black|black\s+screen|title\s+card|on\s+black|like\s+in\s+a\s+(?:movie|film)"),
       ("window", r"(?:in|as|with|on)?\s*(?:a|an|its\s+own|the)?\s*(?:small\s+|little\s+)?(?:pop-?\s?up\s+)?(?:window|dialog(?:ue)?\s+box|text\s*box|message\s+box|parchment|scroll)(?!\s*(?:shelf|rack))(?:\s+(?:that|which)\s+(?:one|they|the\s+players?|people)\s+(?:can\s+)?closes?|\s+to\s+close)?"),
       ("above", r"(?:float(?:s|ing)?\s+|hang(?:s|ing)?\s+|written\s+)?(?:above|over)\s+(?:(?:his|her|their|its|the|a|my|our|your|(?:every|some|any)(?:body|one)['’]s)\s+)?(?:own\s+)?(?:(?:player|hero|character|party)(?:'s|s'?)?\s+)?(?:own\s+)?heads?|(?:above|over)\s+(?:the\s+)?(?:player|hero|character)s?\b|float(?:s|ing)?(?:\s+(?:text|message|words))?(?:\s+(?:above|over)\s+(?:them|him|her|it|the\s+\w+))?|(?:as\s+)?(?:a|their|his|her)\s+thoughts?|(?:he|she|they|the\s+(?:player|hero)|somebody|everybody)\s+thinks?")]
# Over whom else: "over Marta's head", "above the head of the old smith". And "floats over the ghost", which can be a place as well: only the area knows what the bridge is
_PLAYER = r"(?:(?:the|a|an|my|our|your|each|every)\s+)?(?:own|players?|heroes|hero|characters?|party|pcs?|group|visitors?|somebody|someone|everybody|everyone|anybody|anyone|their|his|her|hers|its|them|him|it|one)(?:['’]s)?\b"
_ENDS = rf"(?=\s*(?:$|[,.;:!?\n{HOLES}]|(?:and|then|but|in|as|for|at|to|with|if|once|each|every|only|when|whenever|after|until|says?|saying|reads?|that|fading|by)\b))"
OVER = re.compile(rf"\b(?:(?:float|hang|hover|stand|appear)(?:s|ing)?\s+|written\s+)?(?:above|over)\s+(?:the\s+heads?\s+of\s+(?P<a>(?!{_PLAYER})[^,.;:!?\n{HOLES}]+?){_ENDS}|(?P<b>(?!{_PLAYER})[^,.;:!?\n{HOLES}]+?)(?:['’]s|(?<=s)['’])\s+(?:own\s+)?heads?\b)", re.I)
MAYBE_OVER = re.compile(rf"\b(?:(?:float|hang|hover)(?:s|ing)?|pop-?\s?up)(?:\s+(?:text|message|words))?\s+(?:above|over)\s+(?P<thing>(?!{_PLAYER})(?!(?:the\s+)?(?:whole\s+|entire\s+)?(?:heads?\b|screen\b|(?:top|bottom|middle)\b(?!\s+of\s+(?!(?:the|their)\s+screen))))[^,.;:!?\n{HOLES}]+?){_ENDS}", re.I)
CHAT = re.compile(r"(?P<no>\b(?:not|never|without|isn't|is\s+not|don't|doesn't|no)\s+(?:(?:also|be|show(?:n)?|appear|write|written|put|it|going|go|a\s+line)\s+)*)?(?P<only>\b(?:only|just)\s+)?\b(?:in|to|into)\s+(?:the|their)\s+(?:chat|combat|message|server)s?(?:\s*(?:box|boxes|log|window|messages?))?(?P<too>(?:\s+(?:only|too|also|as\s+well))?)\b", re.I)
SERVER = re.compile(r"\b(?:server\s+message|chat\s+message|line\s+in\s+the\s+chat)\b", re.I)
WHO = [("all", r"(?:everybody|everyone|all\s+(?:the\s+)?players?|players?)\s+(?:on\s+the\s+(?:whole\s+)?server|in\s+the\s+(?:whole\s+)?(?:module|game|world))|(?:the\s+)?whole\s+(?:server|module|world)|all\s+players|server-?wide"),
       ("area", r"(?:for\s+|to\s+)?(?:everybody|everyone|all(?:\s+(?:the\s+)?players?|\s+of\s+them)?)\s+(?:in\s+(?:the|this|that)\s+(?:same\s+)?area|there|here|who\s+(?:is|are)\s+(?:there|in\s+the\s+area)|nearby)|(?:for|to|tells?|shows?)\s+(?:everybody|everyone|all(?:\s+of\s+(?:them|you)|\s+(?:the\s+)?players)?)(?!\s+(?:who|that|in|on|of)\b)"),
       ("party", r"(?:for|to)\s+(?:the|their|his|her)\s+(?:whole\s+|entire\s+)?(?:party|group)|(?:the|their)\s+(?:whole|entire)\s+(?:party|group)|(?:the\s+|their\s+)?(?:party|group)\s+(?:sees|reads|members)|every(?:body|one)\s+in\s+(?:the|their)\s+(?:party|group)")]
OFTEN = [("ever", r"(?:only\s+)?once\s+(?:for\s+(?:ever|good|all)|and\s+(?:for\s+all|never\s+again)|per\s+character|ever)|never\s+again|(?:only\s+)?(?:the\s+)?(?:very\s+)?first\s+time\s+ever|even\s+after\s+(?:a\s+)?(?:reload|restart|reset|save|loading)"),
         ("always", r"(?:each|every)\s+(?:single\s+)?time|always|again\s+and\s+again|as\s+often\s+as\b|whenever"),
         ("once", r"(?:only\s+|just\s+)?(?:once|one\s+time)(?!\s+(?:the|a|an|they|he|she|it|we|you|i|some\w+|any\w+|everyone|everybody)\b)|only\s+(?:the\s+)?first\s+time|(?:for\s+)?the\s+first\s+time|not\s+(?:again|twice)|don't\s+repeat|no\s+repeat")]
ONLY = [("night", r"(?:only\s+)?(?:at|by|during)\s+(?:the\s+)?night(?:time)?"), ("day", r"(?:only\s+)?(?:by|during|at)\s+(?:the\s+)?day(?:time|light)?|(?:only\s+)?in\s+daylight")]
LASTS = re.compile(rf"\b(?:for|stays?(?:\s+for)?|lasts?(?:\s+for)?|(?:is\s+)?shown\s+for|visible\s+for|show\s+it(?:\s+for)?|during|make\s+it)\s+{SPAN}|\b{SPAN.replace('?P<n>', '?P<n2>').replace('?P<unit>', '?P<unit2>')}(?=\s*(?:$|[,.;]|and\b|in\b|at\b|text|message))", re.I)
WAITS = re.compile(rf"\b(?:after|waits?|wait\s+for|with\s+a\s+delay\s+of|delayed\s+by)\s+{SPAN}|\b{SPAN.replace('?P<n>', '?P<n2>').replace('?P<unit>', '?P<unit2>')}\s+(?:later|after(?:wards)?|delay)\b", re.I)
_COLOR = rf"(?:#[0-9a-f]{{6}}\b|(?:(?:dark|deep|light|bright|pale|blood|ghostly|glowing)[\s-]+)?(?:{'|'.join(sorted(colortext.KNOWN, key=len, reverse=True))}|white|black)\b)"
FADES = re.compile(rf"(?:\b(?P<first3>{_COLOR})\s+(?:and\s+|then\s+)*)?\b(?:fad(?:es?|ing)|turn(?:s|ing)?|chang(?:es?|ing)|go(?:es|ing)?|blend(?:s|ing)?)\s+(?:slowly\s+)?(?:from\s+(?P<first>{_COLOR})\s+)?(?:in)?to\s+(?P<last>{_COLOR})|\bfrom\s+(?P<first2>{_COLOR})\s+to\s+(?P<last2>{_COLOR})", re.I)
COLOR = re.compile(rf"\b(?:in|as|with|make\s+(?:it|them|the\s+(?:text|message|letters|words))|color(?:ed)?(?:\s+it)?|colou?r)\s+(?:big\s+|large\s+|old\s+)?(?P<a>{_COLOR})|(?P<b>{_COLOR})(?:\s+(?:floating|glowing|big|large|short))*\s+(?:letters|text|words|writing|message|line|font|note|warning)|(?<![\w#])(?P<c>#[0-9a-f]{{6}})\b", re.I)
SHADES = {"dark": 0.6, "deep": 0.7, "blood": 0.65, "light": 1.35, "bright": 1.2, "pale": 1.35, "ghostly": 1.35, "glowing": 1.2}
FILLS = re.compile(rf"\b(?:the\s+(?:first|second|third|fourth|fifth|last|newest)\s+(?:one|text|message)|(?:much\s+|far\s+)?too\s+(?:long|short|fast|quick|slow|bright|dark)|please|can\s+you|could\s+you|i\s+want|i'd\s+like|there\s+(?:should|shall|must)\s+be|let|show|shows?|shown|display(?:s|ed)?|print|write|written|put|add|make|have|has|appears?|pops?\s+up|pop-?up|comes?|flash(?:es)?|briefly|for\s+a\s+moment|for\s+a\s+(?:short\s+)?while|"
                   rf"a|an|the|some|text|texts|titled|entitled|named|heading|message|messages|line|lines|words?|letters?|notice|hint|warning|note|title|on|screen|in|of|at|to|it|its|that|this|which|with|says?|saying|reads?|reading|should|shall|will|be|is|are|and|then|there|also|too|but|only|just|big|large|small|over|"
                   rf"they|he|she|their|his|her|them|him|see|sees|stands?|stays?|new|another|one|more|where|as|by|for|from|when|whenever|if|player|players|native|so|like|visible|text|up|color|colour|colored|everybody|everyone|tells?|telling|gets?|called|who|you|we)\b|[{HOLE}\s,.;:!?()\"'“”-]+", re.I)


class Notice(NamedTuple):
    text: str = ""
    when: str = ""      # enter, leave, used, opened, broken, dies
    of: str = ""        # "the old bridge", "the chest". "" is the area itself
    how: str = ""       # screen, above, window, black, chat
    over: str = ""      # above whom else than the player: "Marta", and in a row the tag. "?the bridge" may be a place as well, and "?" is "her head": that of whoever they come to, if it is somebody
    at: str = ""        # top, middle, bottom, top left, ...
    seconds: float = 0
    color: str = ""     # rrggbb
    fades: str = ""
    who: str = ""       # one, party, area, all
    often: str = ""     # always, once, ever
    chat: str = ""      # "1", "0", or "" as it is usual
    after: float = -1
    only: str = ""      # night, day
    title: str = ""
    lost: tuple = ()    # what nobody understood
    mark: str = ""      # "003a1b2c3d": its number in the area, and what no other text of the module has


def number(word):
    word = " ".join(word.lower().split())
    return float(word) if re.fullmatch(r"[\d.]+", word) else float(A_NUMBER[word])


def seconds(hit):
    many, unit = (hit["n"], hit["unit"]) if hit["n"] else (hit["n2"], hit["unit2"])
    return number(many) * (60 if unit.lower().startswith("m") else 1)


def color(words):
    """"dark red" -> "982b2b" """
    words = words.lower().strip()
    if words.startswith("#"):
        return words[1:]
    how, _, name = words.replace("-", " ").rpartition(" ")
    red = {"white": (255, 255, 255), "black": (20, 20, 20)}.get(name) or colortext.rgb(name)
    return "".join(f"{min(255, round(one * SHADES.get(how.strip(), 1))):02x}" for one in red)


def split(what):
    """The words with each text that somebody shall read taken out -> (words with holes, [texts])"""
    texts = []

    def taken(hit):
        texts.append(next(filter(None, hit.groups())))
        return HOLE
    words = QUOTE.sub(taken, what)
    if not texts and (hit := AFTER_COLON.search(words)) and len(hit["text"].split()) > 1:
        texts.append(hit["text"])
        words = f"{words[:hit.start()]}: {HOLE}"
    return words, texts


def held(what):
    """The texts in quotes, as they stand there"""
    return [next(filter(None, hit.groups())) for hit in QUOTE.finditer(what)]


def parts(what):
    """A sentence for each text: "when they enter 'A', when they leave 'B', both in red" -> [(words, text or "", title)]"""
    words, texts = split(what)
    out, begin, given = [], 0, iter(texts)
    ends = [hit.end() for hit in re.finditer(HOLE, words)]
    for n, end in enumerate(ends):
        text = next(given)
        if SAYS.search(words[:end]) and SAYS.search(words[:end]).end() == end and (n + 1 < len(ends) or out):  # it is only the title of one
            if n + 1 < len(ends):
                titled, words = text, words[:end - 1] + " " + words[end:]
                out.append(("", None, titled))
            else:
                out[-1] = (*out[-1][:2], text)
            continue
        rest = words[end:ends[n + 1]] if n + 1 < len(ends) else words[end:]
        # what follows a text is still about it, until the next one begins: "... in red for 5 seconds. When they leave ..."
        cut = next((hit.start() for hit in re.finditer(rf"[.;\n]|,?\s*\b(?:and\s+)?(?={WHENEVER}\b\s+(?!{_N}))", rest, re.I) if n + 1 < len(ends)), len(rest))
        if n + 1 < len(ends) and not re.search(rf"\b{WHENEVER}\s", words[begin:end], re.I) and re.search(rf"\b{WHENEVER}\s", rest, re.I):  # "'A' when they enter, 'B' when they leave": when it comes is said behind it
            cut = max((hit.start() for hit in re.finditer(r"[.,;\n]|\band\b", rest)), default=len(rest))
        title = out.pop()[2] if out and out[-1][1] is None else ""
        out.append((words[begin:end] + rest[:cut], text, title))
        begin = end + cut
    return [one for one in out if one[1] is not None] or [(words, "", "")]


def read(what):
    """-> [Notice]: one for each text, or one without a text, which changes what is there"""
    return [one_of(words, text, title) for words, text, title in parts(what)]


def one_of(words, text, title=""):
    found, left = {"text": text.replace("\\n", "\n").strip(), "title": title}, f" {words} "

    def take(pattern):
        nonlocal left
        hit = pattern.search(left) if hasattr(pattern, "search") else re.search(rf"\b(?:{pattern})(?!\w)|(?<=\s)(?:{pattern})(?!\w)", left, re.I)
        if hit:
            left = f"{left[:hit.start()]} \ue121 {left[hit.end():]}"
        return hit
    for name, table in (("at", AT), ("how", HOW)):
        if name == "how" and (hit := take(OVER)):
            found |= {"how": "above", "over": thing_of(hit["a"] or hit["b"])}
            continue
        if name == "how" and (hit := take(MAYBE_OVER)):
            found |= {"how": "above", "over": f"?{thing_of(hit['thing'])}"}
            continue
        for value, pattern in table:
            if hit := take(pattern):
                found[name] = value
                if value == "above" and re.search(r"\b(?:his|her|its|him|it)\b", hit[0], re.I):
                    found["over"] = "?"
                break
    if hit := take(CHAT):
        found["chat"] = "0" if hit["no"] else "1"
        if not hit["no"] and (hit["only"] or "only" in hit["too"]) or not hit["no"] and not hit["too"].strip() and "how" not in found and "at" not in found and not re.search(r"\b(?:also|too|as\s+well)\b", left, re.I):
            found["how"] = "chat"
    elif take(SERVER):
        found["how"] = "chat"
    if hit := take(WAITS):
        found["after"] = seconds(hit)
    elif take(r"at\s+once|immediately|(?:right|straight)\s+away|instantly"):
        found["after"] = 0.0
    if hit := take(LASTS):
        found["seconds"] = seconds(hit)
    if hit := take(FADES):
        first, found["fades"] = hit["first"] or hit["first2"] or hit["first3"], color(hit["last"] or hit["last2"])
        if first:
            found["color"] = color(first)
    if hit := re.search(rf"\bmake\b[^.;\n]*?\s(?P<it>{_COLOR})(?=\s*(?:$|[,.;]|and\b))", left, re.I):  # "make the text at the chest gold"
        found.setdefault("color", color(hit["it"]))
        left = f"{left[:hit.start('it')]} \ue121 {left[hit.end('it'):]}"
    elif hit := take(COLOR):
        found.setdefault("color", color(hit["a"] or hit["b"] or hit["c"]))
    elif colortext.is_written(found["text"]) and (own := [one for _, one in colortext.pieces(found["text"]) if one]):  # "<gold>Chapter two</gold>": on the screen a text has one color
        found["first"] = "".join(f"{value:02x}" for value in own[0])
    whens = []
    for passive, table in ((True, IS_DONE), (False, WHEN)):
        for when, pattern in table:
            if hit := pattern.search(left):
                whens.append((hit.start(), passive, when, hit))
    if whens:
        _, _, when, hit = min(whens, key=lambda one: (one[0], not one[1]))
        lead = (hit.groupdict().get("lead") or "").lower()
        found |= {"when": when, "of": thing_of(hit["thing"] or "")}
        if re.search(r"first\s+time", f"{lead} {hit['thing']}", re.I):
            found["often"] = "once"
        elif re.search(r"each|every|whenever", lead):
            found["often"] = "always"
        left = f"{left[:hit.start()]} \ue121 {left[hit.end():]}"
    for name, table in (("who", WHO), ("often", OFTEN), ("only", ONLY)):
        for value, pattern in table:
            if hit := take(pattern):
                found.setdefault(name, value)
                break
    if "at" not in found and (hit := take(r"(?:right\s+|just\s+)?in\s+the\s+(?:very\s+)?(?:middle|cent(?:er|re))(?!\s+(?:of|room|chamber|hall|tile))")):  # of the screen, for no verb takes it: "when they step into the middle" is read by now
        found["at"] = "middle"
    if not found.get("of") and (hit := PLACE.search(left)) and not re.search(r"\bscreen\b", hit["thing"], re.I):
        found |= {"of": thing_of(hit["thing"]), "when": found.get("when", "")}
        left = f"{left[:hit.start()]} \ue121 {left[hit.end():]}"
    rest = [" ".join(piece.split()) for piece in re.split(r"[\ue121]+", FILLS.sub(" ", left))]
    if own := found.pop("first", ""):
        found |= {"color": own} if found.get("how", "screen") in ("screen", "black") else {}
    return Notice(**found, lost=tuple(piece for piece in rest if re.search(r"[a-z0-9]{2,}", piece, re.I)))


IT = re.compile(r"(?:it|them|him|her|that|that\s+one)", re.I)


def thing_of(words):
    """"the old bridge there" -> "the old bridge"; the area itself is "" """
    words = re.sub(r"(?:^|\s+)(?:there|here|again|for\s+the\s+first\s+time|together)$", "", " ".join(words.split()), flags=re.I)
    return "" if re.fullmatch(r"(?:(?:the|this|that)\s+)?(?:area|map|place|module|game|server|here|there|in|it|first\s+time|(?:very\s+)?(?:start|beginning))", words, re.I) else words


def long_enough(text):
    """Seconds in which one can read it: four words a second would be fast, and it takes a moment to notice it at all"""
    return min(20.0, max(4.0, round(2 + len(text.split()) / 2.5)))


def lines_of(text):
    """The text in lines as wide as the screen has room for them"""
    out = []
    for line in text.split("\n"):
        row = ""
        for word in line.split():
            if row and len(row) + 1 + len(word) > WIDE:
                out.append(row)
                row = ""
            row = f"{row} {word}".strip()
        out.append(row)
    return out


def whole(notice):
    """With all that nobody has said: over a head it stands in the chat, too, as the game has it; on entering it comes once and after a moment, for a new area fades in first"""
    how, when = notice.how or ("window" if notice.title else "screen"), notice.when or "enter"
    walks, drawn = when in ("enter", "leave"), how in ("screen", "black")
    return notice._replace(how=how, when=when, at=notice.at or ("top" if how == "screen" and not notice.of and walks else "middle") if drawn else "",
                           seconds=0.0 if not drawn else min(LONGEST, max(SHORTEST, notice.seconds)) if notice.seconds else long_enough(notice.text), color=notice.color or ("ffffff" if drawn else ""), who="area" if notice.over else notice.who or "one",
                           often=notice.often or ("once" if walks else "always"), chat="1" if notice.over else notice.chat or ("1" if how in ("above", "chat") else "0"), after=notice.after if notice.after >= 0 else 2.0 if when == "enter" and not notice.of else 0.0)


def on_top(old, new):
    """What is there with what somebody says about it now"""
    values = {name: value for name, value in new._asdict().items() if name not in ("lost", "when", "of", "mark") and (value >= 0 if name == "after" else value not in ("", 0))}
    if "how" in values and values["how"] != old.how:  # "in a window": where on the screen it stood says nothing then
        values = {"at": "", "chat": "", "over": ""} | values
    return old._replace(**values)


def short(text, most=60):
    """So much of a text as fits into a sentence about it"""
    text = " / ".join(colortext.plain(text).split("\n"))
    return text if len(text) <= most else f"{text[:most - 3].rstrip()}..."


def number_text(value):
    return f"{value:g}"


def row(notice):
    """As the script reads it. The text comes last, for it may hold anything. Over a head and in the chat the game's own signs give the color, on the screen a number does, and a window has none"""
    one = whole(notice)
    drawn = one.how in ("screen", "black")
    text = "\n".join(lines_of(colortext.plain(one.text))) if drawn else colortext.plain(one.text) if one.how == "window" else colortext.written(f"<#{one.color}>{colortext.plain(one.text)}</>" if one.color else one.text)
    values = {"when": one.when, "how": one.how, "over": one.over, "at": one.at, "for": number_text(one.seconds) if drawn else "", "color": "" if one.how == "window" else one.color, "fades": one.fades if drawn else "", "who": one.who, "often": one.often,
              "chat": "1" if one.chat == "1" else "", "after": number_text(one.after) if one.after else "", "only": one.only, "id": one.mark, "title": re.sub(r" \| |text=", " ", one.title)}
    return " | ".join([*(f"{name}={value}" for name, value in values.items() if value), f"text={text}"])


def of_row(line):
    """And back again"""
    head, _, text = line.partition("text=")
    values = dict(part.split("=", 1) for part in head.split(" | ") if "=" in part)
    if values.get("color") and values.get("how") in ("above", "chat"):  # it was written in that color as a whole, and can get another one
        text = colortext.plain(text)
    return Notice(text=text, mark=values.get("id", ""), seconds=float(values.get("for", 0)), after=float(values.get("after", 0)), chat=values.get("chat", "0"), **{name: values.get(name, "") for name in ("when", "how", "over", "at", "color", "fades", "who", "often", "only", "title")})


SPOKEN = {color(f"{how} {name}".strip()): f"{how} {name}".strip() for how in (*reversed(SHADES), "") for name in colortext.NAMED if how or name != "white"} | {"ffffff": "white"}  # of two with the same number the later one counts: "light" before "pale", and the plain names before all


def named(shade):
    """"f0c458" -> "gold": the name that a color was asked for by, or its number"""
    return SPOKEN.get(shade, f"#{shade}") if shade else ""


def told(notice, of="", over=""):
    """In a sentence: "when somebody enters: on the screen, at the top, for 5 seconds, once for each player" """
    one = whole(notice)
    when = {"enter": f"when somebody comes to {of}" if of else "when somebody enters", "leave": f"when somebody leaves {of or 'the area'}", "used": f"when somebody uses {of}", "opened": f"when somebody opens {of}",
            "broken": f"when somebody destroys {of}", "dies": f"when somebody kills {of}"}[one.when]
    where = {"screen": f"on the screen, {'in the ' if one.at == 'middle' or ' ' in one.at else 'at the '}{one.at}", "black": f"on a black screen, {'in the' if one.at == 'middle' or ' ' in one.at else 'at the'} {one.at}", "above": f"over {over or one.over}" if one.over else "over the head of the player",
             "window": f"in a window{f' named {one.title!r}' if one.title else ''}, until it is closed", "chat": "only as a line in the chat"}[one.how]
    drawn = one.how in ("screen", "black")
    shade = "" if one.how == "window" or one.color == "ffffff" and not one.fades else named(one.color)
    return ", ".join(filter(None, [when, f"after {number_text(one.after)} second{'s' * (one.after != 1)}" if one.after else "", where, f"in {shade}{f' fading to {named(one.fades)}' if one.fades and drawn else ''}" if shade else "", f"for {number_text(one.seconds)} seconds" if drawn else "", 
                                   "for everybody within 20 meters" if one.over else {"one": "", "party": "for the whole party", "area": "for everybody in the area", "all": "for all players"}[one.who], {"always": "each time", "once": "once for each player", "ever": "once for each character, for ever"}[one.often],
                                   f"only {'at night' if one.only == 'night' else 'by day'}" if one.only else "", ("" if one.how == "chat" else "also in the chat") if one.chat == "1" else "not in the chat"]))
