"""Which tools a local model has in front of it. All of the server's are there for it, as for any other agent: a few strong ones always, and the others in groups. A small model
chooses well among few tools and badly among a hundred, and every description takes room that the talk needs.

A group opens as soon as it is needed, and no model has to think of it: the user's words speak of it, a guide or an answer names one of its tools, or the model just calls one.
It can also ask for a group with more_tools.

A new tool of the server belongs into ALWAYS or into a group. Forget it, and test_agent.py fails, here and on GitHub.

A library that stands on the engine needs no line here: it sends its own sheet along with its tools, in what MCP calls their meta (see sheet_of), and is known as soon as the server has it:
    {"aurora": {"library": "spells", "what": "spells and feats of the user's own", "words": r"\\bspells?\\b", "guides": ["spells"], "always": False, "parts": [["a spell", r"\\bspells?\\b", "make_spell, one sentence for each"]]}}
library: its group, or one that is there already and grows. what: for the model's list. words: a pattern of what the user says who needs it. guides: who reads one needs the group, too.
always: this tool is always in front. parts: what a wish may ask for, the words for that, how it is done, and maybe further tools that also do it ("new_area edit_blueprint"); the program looks
at the end whether one of these or of the library's tools ran for it. rule: a line for what the model is told in each talk, only for tools that are always in front.
alive: [what it adds to a place that the user only named, how], such as ["a quest", "make_quest, one sentence"]; the program offers it before such a place is finished.
For this tool alone, if they are there: whole: it does a whole job, so no picture is needed after it. doing: what the user sees meanwhile, "Hangs up {what}". less: its arguments that a local
model doesn't need. without: why a local agent does without this tool; no model sees it.
However many libraries there are, a small model gets no more than it can read: see FRONT and the others below. What doesn't fit is one step further away, never gone.
"""
import difflib
import json
import re
import zlib
from typing import NamedTuple

from calls import kinds_of, slip, typed

ALWAYS = ("open_module", "new_area", "furnish", "make_person", "write_conversation", "place", "make_thing", "shape_terrain", "set_properties", "edit_blueprint", "link_areas",
          "make_script", "make_it", "look_at_tags", "find_blueprints", "where_fits", "area_map", "review_area", "list_tilesets", "describe_tileset", "inspect_module",
          "look", "save_module", "update_original", "guide", "look_up", "preview")


class Group(NamedTuple):
    what: str     # what for, in the model's list of groups
    tools: tuple
    words: str    # what the user says who needs it
    guides: tuple = ()  # who reads one of these needs it as well


GROUPS = {
    "windows": Group("the toolset's own windows, step by step, for what no other tool does; read guide('windows') first",
                     ("click", "drag", "scroll", "type_text", "press_key", "wait", "do_steps", "choose_menu", "choose_popup", "choose_item", "choose_tab", "choose_cell", "choose_file", "press_button",
                      "read_form", "read_lists", "read_table", "read_choices", "set_field", "set_parameters", "pick_color", "list_controls", "move_camera", "fit_view", "calibrate_view", "click_world"),
                     r"\b(?:wizards?|menus?|dialog box|click|press the|toolset'?s window|encounters?|merchants?|traders?|sells?|buys?|for sale|quests?|journals?|factions?|triggers?)\b",
                     ("windows", "encounters", "objects", "loot", "events")),
    "scripts": Group("read, search and change scripts, and check them", ("read_script", "change_script", "write_script", "compile_script", "store", "verify_script"),
                     r"\b(?:(?:other|another|old) module|(?:from|out of) (?:(?:my|the) (?:\w+ )?module|chapter ?\w+)|take [^.!?\n]{1,80} over|(?:the )?store|scripts?|scripted|nwscript|source code|on(?:enter|exit|death|heartbeat|used|open|spawn)|on (?:enter|exit|death|heartbeat|spawn)|(?:which|what|engine) (?:function|constant)s?)\b", ("scripts", "nwscript", "events")),
    "checks": Group("look closely at what was saved: fields, creatures, loot, links, ground, where doors can stand",
                    ("read_fields", "verify_field", "verify_object", "verify_creature", "verify_loot", "verify_terrain", "verify_transitions", "inspect_monsters", "list_door_slots"),
                    r"\b(?:verify|double[- ]check|check (?:that|whether|if|the)|is (?:it|everything|all) (?:right|there|correct|saved))\b", ("transitions", "loot", "monsters")),
    "broken": Group("a module, an area or a door is broken, got lost or can't be opened: what is wrong with it, and mending it", ("triage",),
                    r"\b(?:(?:modules?|mods?|areas?|maps?|files?|toolset|save)\b[^.!?\n]{0,40}\b(?:broken|broke|corrupt\w*|damaged|crash\w*|messed up|wrecked|disappeared|vanished|(?:is|are|went) (?:gone|missing|lost)|"
                    r"(?:won'?t|does ?n'?t|do not|does not|can'?t|cannot|can not|no longer) (?:be )?(?:open|load|start|work)\w*)|leads? (?:to )?no(?:where|thing)|"
                    r"(?:broke|wrecked|messed up|corrupted|lost|can'?t (?:open|load)|cannot (?:open|load)|repair|mend|rescue|recover|restore|fix)\b[^.!?\n]{0,25}\b(?:my|the|this|our) (?:\w+ )?(?:module|mod|area|map|file)\b|"
                    r"(?:something|everything|anything|what|it) (?:is |'?s |has |went |goes |has gone |got )(?:\w+ )?(?:wrong|broken|lost)|triage|moonglow|crash(?:es|ed|ing)?|(?:is|are) gone(?=\W*$))\b", ("pitfalls",)),
    "tilesets": Group("study tiles, set a building into a cliff, wall or water, change or make a tileset, use one of yours",
                      ("describe_tiles", "original_areas"), r"\btilesets?\b"),
    "looks": Group("the toolset's colors with their numbers, and single pieces of armor", ("color_chart", "armor_pieces", "change_armor"),
                   r"\b(?:shoulder\w*|pauldrons?|torso|biceps?|forearms?|shins?|thighs?|color chart|which colors?|pieces? of (?:the |his |her |their )?armor)\b", ("creatures",)),
    "models": Group("new shapes from 3D models: things, weapons, armor; how a model of the game moves, and repair",
                    ("make_placeable", "make_item", "make_armor", "model_for_blender", "study_movements", "repair_model"),
                    r"\b(?:3d|models?|blender|glb|gltf|mesh\w*|textures|(?:new|better|other|own|custom|change|change the|replace|replace the|find a) texture|animations?|(?:new|custom|own) (?:monster|creature|animal|beast)s?|monster that)\b", ("models", "monsters")),
    "haks": Group("haks and .2da tables: what they hold, changing, merging and checking them, custom content such as the CEP",
                  ("list_custom_content", "install_custom_content", "verify_custom_content", "add_haks", "make_hak", "look_in_hak", "check_haks", "read_2da", "study_2da", "change_2da", "merge_2da"),
                  r"\b(?:haks?|2das?|cep|tlk|erf|custom content|tables?\.2da)\b", ("haks", "custom_content")),
    "players": Group("pack a release for players, show haks in the running game, close the toolset", ("make_release", "show_in_game", "close_toolset"),
                     r"\b(?:releases?|publish\w*|pack (?:it|up|my|everything|the module|the haks?)|packaged?|zip|share (?:it|my|the module)|for (?:my|the|other) players|(?:in|to) (?:my|the) (?:running )?game|(?:close|shut|quit) (?:down )?(?:the toolset|aurora|the program))\b", ("module",)),
    "keep": Group("the user's world (its theme, colors, people, what never belongs there), what they like, notes, recipes: keep what was made and repeat it with other words, pictures and videos for the user",
                  ("world", "prefer", "save_note", "save_skill", "run_skill", "save_preview", "clear_previews", "start_recording", "stop_recording"),
                  r"\b(?:screenshots?|gifs?|(?:take|make|save|send me|give me) (?:a |an |some |the |me a )?(?:\w+ )?(?:pictures?|videos?)|film (?:it|this|the|me)|record (?:it|this|a|the|what|me)|recording|remember (?:that|this|my|it)|"
                  r"from now on|(?:always|never|don'?t) (?:open|show|ask|use|make|do|play)|any ?more|prefer\w*|my settings|replay|the same steps|recipes?|(?:save|keep) (?:this|that|it|these|those) (?:as|for)|(?:this|that|it|the same) (?:once )?again|(?:an?|another|the script) \w+_\w+|"
                  r"(?:my|our|the|this|whole) (?:\w+ )?(?:world|setting|theme|campaign|palette)|themed?|palette|everywhere|(?:all|every|each) (?:of )?(?:the |my |our )?(?:areas?|houses?|buildings?|rooms?|people|guards?|villagers?|npcs?|nobles?|peasants?)|"
                  r"(?:no|never any) (?:elves|dwarves|orcs|magic|undead|monsters|guns)|there (?:is|are) no)\b", ("world",)),
}
# These the program does itself, so no model has to decide them
PROGRAM = {"resume": "the user's next words go on after a stop", "fast_mode": "it is heard in the user's words, and ends with their request",
           "mobile_mode": "it is heard in the user's words, too, and its pictures go into the chat window"}
# And these are left out of a description: {tool: {parameter: why}}
LESS = {"make_it": {"user_said": "the program knows what the user typed, or asks"},
        "preview": {"wait": "the program hears the page by itself", "tool": "comes with the groups that need it", "values": "comes with the groups that need it"}}
SHOWS = {"models", "tilesets", "looks", "monsters"}  # with these groups preview has tool and values
META = "aurora"    # under this name a tool of a library brings its sheet
MOST = 2           # so many groups are open at once, then the one that was opened first closes. A tool of it still works, and opens it again
CHARS = 3.45       # a token of these descriptions has so many characters
FRONT = 31, 7650   # so many tools, and tokens, are always in front. A library's "always" beyond that waits in its group
WIDE = 4400        # so many tokens of one group. What is left out is told by name, and works when it is called
LIST = 1200        # so many characters for what all libraries together say about themselves in the list of groups
RULES = 800        # so many characters of rules from all libraries: they stand in every talk
PARTS, ALIVE = 4, 2  # so many lines of libraries in one check at the end: more isn't read, and not done
HANDLESS = "so there is nothing to click"  # so open_module says that the module is open in an editor without windows


def for_model(tool, more=False):
    """An MCP tool as Ollama wants it. more: with what only some groups need"""
    shape = getattr(tool, "input_schema", None) or getattr(tool, "inputSchema", None) or {"type": "object", "properties": {}}
    shape = json.loads(json.dumps(shape))
    shape.get("properties", {}).pop("use_real_mouse", None)  # never by a local model
    said = sheet_of(tool).get("text") or tool.description or ""  # the whole one, if the server sends a short one to those who see all tools at once
    for name in (*LESS.get(tool.name, ()), *sheet_of(tool).get("less", ())):
        if more and name in ("tool", "values"):
            continue
        shape.get("properties", {}).pop(name, None)
        said = re.sub(rf"(?m)^\s*{name}\b.*\n?", "", said)
    return {"type": "function", "function": {"name": tool.name, "description": said.strip(), "parameters": shape}}


def sheet_of(tool):
    """What a library says about itself, sent along with each of its tools, or {}. What isn't as it should be is left out: a fault there takes nothing from the others"""
    meta = getattr(tool, "meta", None)
    sheet = meta.get(META) if isinstance(meta, dict) else None
    if not isinstance(sheet, dict) or not re.fullmatch(r"\w{1,30}", str(sheet.get("library") or "")):
        return {}
    try:
        re.compile(words := str(sheet.get("words") or "(?!)"))
        parts = [(str(what), re.compile(said, re.I), str(how), {*" ".join(also).split()}) for what, said, how, *also in sheet.get("parts") or ()]
        alive = tuple(map(str, sheet.get("alive") or ()))
    except (re.error, TypeError, ValueError):
        words, parts, alive = "(?!)", [], ()
    return {"library": sheet["library"], "what": str(sheet.get("what") or ""), "words": words, "guides": tuple(map(str, sheet.get("guides") or ())), "always": sheet.get("always") is True, "parts": parts,
            "alive": alive if len(alive) == 2 else (), "whole": sheet.get("whole") is True, "doing": str(sheet.get("doing") or ""), "rule": str(sheet.get("rule") or ""),
            "less": tuple(map(str, sheet.get("less") or ())), "without": str(sheet.get("without") or ""), "text": str(sheet.get("text") or "")}


def with_sheets(tools):
    """-> (the groups with those of the libraries, [(part of a wish, pattern, tools, how)], [(what makes a place alive, tools, how)])"""
    groups, parts, alive = dict(GROUPS), {}, {}
    listed = {*ALWAYS, *PROGRAM, *(name for group in GROUPS.values() for name in group.tools)}
    for tool in tools:
        if not (sheet := sheet_of(tool)):
            continue
        name = sheet["library"]
        if tool.name not in listed and not sheet["always"]:  # what is in no group is always in front
            old = groups.get(name, Group("", (), "(?!)"))
            more = sheet["words"] if sheet["words"] not in old.words else ""
            groups[name] = Group(old.what or sheet["what"], (*old.tools, tool.name), f"{old.words}|{more}" if more else old.words, (*old.guides, *(g for g in sheet["guides"] if g not in old.guides)))
        for what, words, how, also in sheet["parts"]:
            parts.setdefault((name, what), (what, words, set(), how))[2].update({tool.name, *also})
        if sheet["alive"]:
            alive.setdefault(sheet["alive"], (sheet["alive"][0], set(), sheet["alive"][1]))[1].update({tool.name})
    alive = [(what, {name for name in some if name in how} or some, how) for what, some, how in alive.values()]  # to look for a sound makes no place alive: the tool it names does
    return groups, list(parts.values()), alive


def short(text, most):
    """The beginning of it, to the end of a word"""
    return text if len(text) <= most else text[:most].rsplit(" ", 1)[0].rstrip(",;:")


def undone(parts, said, did):
    """[(what, how)] that a wish speaks of and that wasn't done, for libraries. Where the same words call two of them, one that did it is enough, and only the closer one is told"""
    met = [(what, how, bool(tools & did), hit.span()) for what, words, tools, how in parts if (hit := words.search(said)) and hit[0]]
    met.sort(key=lambda one: (-one[2], one[3][0] - one[3][1]))
    out, taken = [], []
    for what, how, done, (start, end) in met:
        if not any(start < b and a < end for a, b in taken):
            taken.append((start, end))
            out += [] if done else [(start, what, how)]
    return [(what, how) for _, what, how in sorted(out)][:PARTS]


class Toolbox:
    def __init__(self, tools):
        self.known_names = {tool.name for tool in tools}  # also those the program calls itself
        self.every = {tool.name: tool for tool in tools if tool.name not in PROGRAM and not sheet_of(tool).get("without")}
        self.all, self.parts, self.alive = with_sheets(self.every.values())  # with what the libraries say about themselves
        sheets = {name: sheet_of(tool) for name, tool in self.every.items()}
        self.whole, self.doing = {name for name, sheet in sheets.items() if sheet.get("whole")}, {name: sheet["doing"] for name, sheet in sheets.items() if sheet.get("doing")}
        self.names, self.open, self.made, self.handless = set(self.every), [], {}, False
        self.groups = [name for name, group in self.all.items() if self.names & {*group.tools}]
        self.known = [self.one(name, False) for name in self.every]  # to read a call of one that isn't in front, too
        self.wanted = ""  # the tool that was called last from a closed group: of a large group it comes first
        self.lay_out()
        while len(self.shown) > FRONT[0] or self.tokens() > FRONT[1]:
            if not (late := next((name for name in reversed(self.every) if name not in ALWAYS and not self.group_of(name) and sheet_of(self.every[name])), None)):
                break
            sheet = sheet_of(self.every[late])
            old = self.all.get(sheet["library"], Group(sheet["what"], (), sheet["words"], sheet["guides"]))
            self.all[sheet["library"]] = old._replace(tools=(late, *old.tools))
            self.groups = [name for name, group in self.all.items() if self.names & {*group.tools}]
            self.lay_out()
        self.rules, left = [], RULES
        for rule in dict.fromkeys(sheet["rule"] for name, sheet in sheets.items() if sheet.get("rule") and name in self.offered):  # what is out of sight needs no rule
            if (left := left - len(rule)) >= 0:
                self.rules.append(rule)

    def size(self, name):
        return len(json.dumps(self.one(name, False))) / CHARS

    def fitting(self, group):
        """Those of a group's tools that a small model still reads"""
        out, left = [], WIDE
        for name in sorted((name for name in self.all[group].tools if name in self.every), key=lambda name: name != self.wanted):
            if group in GROUPS and not sheet_of(self.every[name]) or (left := left - self.size(name)) >= 0 or not out:
                out.append(name)
        return [name for name in self.all[group].tools if name in out]

    def about(self, group):
        """One line of the list of groups"""
        return self.all[group].what if group in GROUPS else short(self.all[group].what, max(24, LIST // len({*self.groups} - {*GROUPS})))

    def closest(self, words):
        """The groups that these words speak of, the closest first: more words of theirs, then a library before the engine's own, for it is made for that. One whose words catch nearly
        everything comes last"""
        met = []
        for name in self.groups:
            hits = {hit[0].lower() for hit in re.finditer(self.all[name].words, words, re.I) if hit[0]}
            if hits:
                greedy = len(words.split()) > 5 and sum(len(hit.split()) for hit in hits) > len(words.split()) / 2
                met.append((greedy, -len(hits), name in GROUPS, name))
        return [name for *_, name in sorted(met, key=lambda one: one[:3])]

    def livelier(self, words):
        """What libraries could add to a place that was only named: a few that fit the words, and else another few for another wish, so that each has its turn"""
        fits = lambda tools: any(group and re.search(self.all[group].words, words, re.I) for group in {self.group_of(name) for name in tools})
        return sorted(self.alive, key=lambda one: (not fits(one[1]), zlib.crc32(f"{words}|{one[0]}".encode())))[:ALIVE]

    def group_of(self, name):
        return next((group for group, one in self.all.items() if name in one.tools), None)

    def close(self):
        """A new talk begins with the few"""
        self.open = []
        self.lay_out()

    def lay_out(self):
        """The tools in front of the model. What opens comes last, for all that stands before a change needn't be read again"""
        front = [name for name in self.every if name in ALWAYS or not self.group_of(name)]
        front.sort(key=lambda name: ALWAYS.index(name) if name in ALWAYS else len(ALWAYS))
        more = bool(SHOWS & {*self.open})
        self.shown = [*map(lambda name: self.one(name, more), front), *([self.asks()] if self.groups else []), *(self.one(name, more) for group in self.open for name in self.fitting(group))]
        self.offered = {tool["function"]["name"] for tool in self.shown}

    def one(self, name, more):
        key = name, more and name == "preview"
        if key not in self.made:
            self.made[key] = for_model(self.every[name], more)
        return self.made[key]

    def asks(self):
        """The one tool that isn't the server's"""
        return {"type": "function", "function": {
            "name": "more_tools", "description": "Take out further tools, for what the others can't do. They stay. group is one of:\n" + "\n".join(f"{name}: {self.about(name)}" for name in self.groups),
            "parameters": {"type": "object", "properties": {"group": {"type": "string", "enum": self.groups}}, "required": ["group"]}}}

    def tokens(self):
        return round(len(json.dumps(self.shown)) / CHARS)

    def take_out(self, *groups):
        """-> the groups that are open now and weren't"""
        new = [group for group in dict.fromkeys(groups) if group in self.groups and group not in self.open]
        if new:
            self.open = [*self.open, *new][-MOST:]
            self.lay_out()
        return [group for group in new if group in self.open]

    def heard(self, words):
        """What the user says may need more than the usual tools"""
        return self.take_out(*self.closest(words)[:MOST][::-1])  # the closest last: it stays the longest

    def read(self, name, args, text):
        """So may what a tool answers: a guide, or "Then add_haks([hak])" """
        if name == "open_module" and self.handless != (HANDLESS in text):  # there the tools for windows would only be refused
            self.handless = not self.handless
            self.groups = [group for group, one in self.all.items() if self.names & {*one.tools} and not (self.handless and group == "windows")]
            self.open = [group for group in self.open if group in self.groups]
            self.lay_out()
        if name == "guide":
            topic = str(args.get("topic") or args.get("name") or "").strip().lower()
            return self.take_out(*([self.group_of(topic)] if self.group_of(topic) else [group for group in self.groups if topic in self.all[group].guides]))
        named = [word for word in re.findall(r"\b([a-z]+(?:_[a-z0-9]+)+)\(", text) if word in self.names and word not in self.offered]
        return self.take_out(*[self.group_of(word) for word in named][:1])

    def called(self, name, args):
        """The model just calls a tool of a closed group, for a guide or its own memory named it: the group opens. -> its arguments, as the tool wants them. Ollama leaves them words"""
        if name in self.offered:  # a small model puts a list into quotation marks now and then
            shapes = next((one["function"]["parameters"].get("properties", {}) for one in self.shown if one["function"]["name"] == name), {}) if any(isinstance(value, str) for value in args.values()) else {}
            return {key: typed(value, shapes[key]) if isinstance(value, str) and value.lstrip()[:1] in ("[", "{") and "string" not in kinds_of(shapes.get(key, {"type": "string"})) else value for key, value in args.items()}
        self.wanted = name
        if not self.take_out(self.group_of(name)):
            self.lay_out()
        shapes = self.one(name, False)["function"]["parameters"].get("properties", {})
        return {key: typed(value, shapes.get(key, {})) if isinstance(value, str) else value for key, value in args.items()}

    def slip(self, name, args):
        """What is wrong with a list that can't be read, or "\""""
        return slip(args, self.one(name, False)["function"]["parameters"].get("properties", {}))

    def asked(self, group):
        """What the model hears that asked for a group"""
        group = str(group or "").strip().lower()
        if group not in self.groups:
            group = self.group_of(group)
        if group not in self.groups:
            return "The groups are:\n" + "\n".join(f"{name}: {self.about(name)}" for name in self.groups)
        self.take_out(group)
        first = lambda name: re.split(r"(?<=[.:]) |\n", self.one(name, False)["function"]["description"] or name)[0]
        return f"You have these now, too. {self.all[group].what[:1].upper() + self.all[group].what[1:]}:\n" + "\n".join(f"- {name}: {first(name)}" for name in self.all[group].tools if name in self.every)

    def nearest(self, name):
        """What to say about a tool that isn't there"""
        close = difflib.get_close_matches(str(name), self.names, 3, 0.5)
        return f"There is no tool {name!r}." + (f" Do you mean {' or '.join(close)}?" if close else "") + " Use one of those you have, or more_tools(group) for others: " + ", ".join(self.groups)
