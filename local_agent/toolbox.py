"""Which tools a local model has in front of it. All of the server's are there for it, as for any other agent: a few strong ones always, and the others in groups. A small model
chooses well among few tools and badly among a hundred, and every description takes room that the talk needs.

A group opens as soon as it is needed, and no model has to think of it: the user's words speak of it, a guide or an answer names one of its tools, or the model just calls one.
It can also ask for a group with more_tools.

A new tool of the server belongs into ALWAYS or into a group. Forget it, and test_agent.py fails, here and on GitHub.
"""
import difflib
import json
import re
from typing import NamedTuple

from calls import typed

ALWAYS = ("open_module", "new_area", "furnish", "make_person", "write_conversation", "place", "make_thing", "shape_terrain", "set_properties", "edit_blueprint", "link_areas", "make_sound",
          "find_sounds", "make_script", "make_it", "look_at_tags", "find_blueprints", "where_fits", "area_map", "review_area", "list_tilesets", "describe_tileset", "inspect_module",
          "look", "save_module", "update_original", "guide", "preview")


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
    "scripts": Group("read, search and change scripts, and check them", ("read_script", "change_script", "write_script", "compile_script", "search_scripts", "verify_script"),
                     r"\b(?:scripts?|scripted|nwscript|source code|on(?:enter|exit|death|heartbeat|used|open|spawn)|on (?:enter|exit|death|heartbeat|spawn))\b", ("scripts", "nwscript", "events")),
    "checks": Group("look closely at what was saved: fields, creatures, loot, links, ground, where doors can stand",
                    ("read_fields", "verify_field", "verify_object", "verify_creature", "verify_loot", "verify_terrain", "verify_transitions", "inspect_monsters", "list_door_slots"),
                    r"\b(?:verify|double[- ]check|check (?:that|whether|if|the)|is (?:it|everything|all) (?:right|there|correct|saved))\b", ("transitions", "loot", "monsters")),
    "tilesets": Group("study tiles, set a building into a cliff, wall or water, change or make a tileset, use one of yours",
                      ("describe_tiles", "original_areas", "study_places", "build_into", "change_tileset", "make_tileset", "use_tileset"),
                      r"\b(?:tilesets?|in(?:to)? (?:a|the) (?:cliff|castle wall|city wall|mountain|hillside|water)|blend\w*)\b", ("tilesets",)),
    "looks": Group("the toolset's colors with their numbers, and single pieces of armor", ("color_chart", "armor_pieces", "change_armor"),
                   r"\b(?:shoulder\w*|pauldrons?|torso|biceps?|forearms?|shins?|thighs?|color chart|which colors?|pieces? of (?:the |his |her |their )?armor)\b", ("creatures",)),
    "models": Group("new shapes from 3D models: things, weapons, armor, monsters; their textures, movements and repair",
                    ("make_placeable", "make_item", "make_armor", "make_monster", "model_for_blender", "study_movements", "repair_model", "find_textures", "sharpen_textures"),
                    r"\b(?:3d|models?|blender|glb|gltf|mesh\w*|textures|(?:new|better|other|own|custom|change|change the|replace|replace the|find a) texture|sharpe\w*|upscal\w*|high(?:er)? res\w*|animations?|(?:new|custom|own) (?:monster|creature|animal|beast)s?|monster that)\b", ("models", "monsters")),
    "haks": Group("haks and .2da tables: what they hold, changing, merging and checking them, custom content such as the CEP",
                  ("list_custom_content", "install_custom_content", "verify_custom_content", "add_haks", "make_hak", "look_in_hak", "check_haks", "read_2da", "study_2da", "change_2da", "merge_2da"),
                  r"\b(?:haks?|2das?|cep|tlk|erf|custom content|tables?\.2da|(?:own|new|custom) (?:rules|spells?|feats?|class\w*|races?|subraces?))\b", ("haks", "custom_content")),
    "players": Group("pack a release for players, show haks in the running game, close the toolset", ("make_release", "show_in_game", "close_toolset"),
                     r"\b(?:releases?|publish\w*|pack (?:it|up|my|everything|the module|the haks?)|packaged?|zip|share (?:it|my|the module)|for (?:my|the|other) players|(?:in|to) (?:my|the) (?:running )?game|(?:close|shut|quit) (?:down )?(?:the toolset|aurora|the program))\b", ("module",)),
    "server": Group("a Linux server with NWNX: find its functions and events, get its include files, prepare, start and stop a server, read its log", ("nwnx_server",),
                    r"\b(?:nwnx\w*|(?:dedicated |linux |game |my |a )servers?|docker)\b", ("nwnx",)),
    "keep": Group("what the user likes, notes, steps to replay, pictures and videos for the user",
                  ("prefer", "save_note", "save_skill", "run_skill", "save_preview", "clear_previews", "start_recording", "stop_recording"),
                  r"\b(?:screenshots?|gifs?|(?:take|make|save|send me|give me) (?:a |an |some |the |me a )?(?:\w+ )?(?:pictures?|videos?)|film (?:it|this|the|me)|record (?:it|this|a|the|what|me)|recording|remember (?:that|this|my|it)|"
                  r"from now on|(?:always|never|don'?t) (?:open|show|ask|use|make|do|play)|any ?more|prefer\w*|my settings|replay|the same steps)\b"),
}
# These the program does itself, so no model has to decide them
PROGRAM = {"resume": "the user's next words go on after a stop", "fast_mode": "it is heard in the user's words, and ends with their request",
           "mobile_mode": "it is heard in the user's words, too, and its pictures go into the chat window"}
# And these are left out of a description: {tool: {parameter: why}}
LESS = {"find_sounds": {"wait": "the program hears the page by itself"}, "make_it": {"user_said": "the program knows what the user typed, or asks"},
        "preview": {"wait": "the program hears the page by itself", "tool": "comes with the groups that need it", "values": "comes with the groups that need it"}}
SHOWS = {"models", "tilesets", "looks"}  # with these groups preview has tool and values
MOST = 2           # so many groups are open at once, then the one that was opened first closes. A tool of it still works, and opens it again
CHARS = 3.45       # a token of these descriptions has so many characters


def for_model(tool, more=False):
    """An MCP tool as Ollama wants it. more: with what only some groups need"""
    shape = getattr(tool, "input_schema", None) or getattr(tool, "inputSchema", None) or {"type": "object", "properties": {}}
    shape = json.loads(json.dumps(shape))
    shape.get("properties", {}).pop("use_real_mouse", None)  # never by a local model
    said = tool.description or ""
    for name in LESS.get(tool.name, ()):
        if more and name in ("tool", "values"):
            continue
        shape["properties"].pop(name, None)
        said = re.sub(rf"(?m)^\s*{name}\b.*\n?", "", said)
    return {"type": "function", "function": {"name": tool.name, "description": said.strip(), "parameters": shape}}


def group_of(name):
    return next((group for group, one in GROUPS.items() if name in one.tools), None)


class Toolbox:
    def __init__(self, tools):
        self.known_names = {tool.name for tool in tools}  # also those the program calls itself
        self.every = {tool.name: tool for tool in tools if tool.name not in PROGRAM}
        self.names, self.open, self.made = set(self.every), [], {}
        self.groups = [name for name, group in GROUPS.items() if self.names & {*group.tools}]
        self.known = [self.one(name, False) for name in self.every]  # to read a call of one that isn't in front, too
        self.lay_out()

    def close(self):
        """A new talk begins with the few"""
        self.open = []
        self.lay_out()

    def lay_out(self):
        """The tools in front of the model. What opens comes last, for all that stands before a change needn't be read again"""
        front = [name for name in self.every if name in ALWAYS or not group_of(name)]
        front.sort(key=lambda name: ALWAYS.index(name) if name in ALWAYS else len(ALWAYS))
        more = bool(SHOWS & {*self.open})
        self.shown = [*map(lambda name: self.one(name, more), front), *([self.asks()] if self.groups else []), *(self.one(name, more) for group in self.open for name in GROUPS[group].tools if name in self.every)]
        self.offered = {tool["function"]["name"] for tool in self.shown}

    def one(self, name, more):
        key = name, more and name == "preview"
        if key not in self.made:
            self.made[key] = for_model(self.every[name], more)
        return self.made[key]

    def asks(self):
        """The one tool that isn't the server's"""
        return {"type": "function", "function": {
            "name": "more_tools", "description": "Take out further tools, for what the others can't do. They stay. group is one of:\n" + "\n".join(f"{name}: {GROUPS[name].what}" for name in self.groups),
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
        return self.take_out(*[name for name in self.groups if re.search(GROUPS[name].words, words, re.I)][:MOST])

    def read(self, name, args, text):
        """So may what a tool answers: a guide, or "Then add_haks([hak])" """
        if name == "guide":
            topic = str(args.get("topic") or args.get("name") or "").strip().lower()
            return self.take_out(*([group_of(topic)] if group_of(topic) else [group for group in self.groups if topic in GROUPS[group].guides]))
        named = [word for word in re.findall(r"\b([a-z]+(?:_[a-z0-9]+)+)\(", text) if word in self.names and word not in self.offered]
        return self.take_out(*[group_of(word) for word in named][:1])

    def called(self, name, args):
        """The model just calls a tool of a closed group, for a guide or its own memory named it: the group opens. -> its arguments, as the tool wants them. Ollama leaves them words"""
        if name in self.offered:
            return args
        self.take_out(group_of(name))
        shapes = self.one(name, False)["function"]["parameters"].get("properties", {})
        return {key: typed(value, shapes.get(key, {})) if isinstance(value, str) else value for key, value in args.items()}

    def asked(self, group):
        """What the model hears that asked for a group"""
        group = str(group or "").strip().lower()
        if group not in self.groups:
            group = group_of(group)
        if group not in self.groups:
            return "The groups are:\n" + "\n".join(f"{name}: {GROUPS[name].what}" for name in self.groups)
        self.take_out(group)
        first = lambda name: re.split(r"(?<=[.:]) |\n", (self.every[name].description or name).strip())[0]
        return f"You have these now, too. {GROUPS[group].what[:1].upper() + GROUPS[group].what[1:]}:\n" + "\n".join(f"- {name}: {first(name)}" for name in GROUPS[group].tools if name in self.every)

    def nearest(self, name):
        """What to say about a tool that isn't there"""
        close = difflib.get_close_matches(str(name), self.names, 3, 0.5)
        return f"There is no tool {name!r}." + (f" Do you mean {' or '.join(close)}?" if close else "") + " Use one of those you have, or more_tools(group) for others: " + ", ".join(self.groups)
