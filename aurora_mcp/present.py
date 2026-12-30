"""Who is there to hear the user. Each server that works for an agent says so in a small file of its own: what the agent is called, which module it has open and what it does just now. And each has a box of its
own beside the one for whoever comes first (inbox.py), so the user can tell something to just this one. Our own toolset reads the files and fills the boxes: toolset/agents.mjs. Engine.

    here = Here(data)                     the box: here.box, a folder
    here.says(name="Claude", does="Makes a shop in Hall")     what is new. A thread writes it down, so no step waits for that
    in_words(tool, what it is called with, {tool: words})     a step as a person would say it

The file is written anew every few seconds, so one that is old belongs to a program that fell."""
import atexit
import json
import os
import re
import threading
import time
from pathlib import Path

OFTEN = 5     # seconds between two signs of life. toolset/agents.mjs takes one that is silent for GONE of them for gone
SOON = 0.05   # and so long it waits for more, before it writes down what is new: steps can come quickly
TRIES = 40    # so often it tries again at once what was refused, before it waits for the next sign of life

WORDS = {"more_tools": "Takes out more tools: {group}", "furnish": "Furnishes {area}: {what}", "guide": "Reads the guide: {topic}", "look_up": "Looks up: {question}", "open_module": "Opens the module {module}", "look": "Looks at the toolset",
         "choose_menu": "Menu: {command}", "choose_popup": "Right-click menu: {command}", "choose_item": "Chooses {path}",
         "read_form": "Reads the window", "read_lists": "Reads the lists", "read_table": "Reads the table",
         "set_field": "Sets {id} to {value}", "press_button": "Presses {text}", "choose_tab": "Opens the tab {name}",
         "choose_cell": "Table: {row} {value}", "type_text": "Types: {text}", "press_key": "Presses {keys}", "wait": "Waits",
         "click_world": "Places it in the area", "fit_view": "Brings {area} into view", "move_camera": "Moves the camera: {move}",
         "place": "Places things in {area}", "make_thing": "Makes {what}", "make_person": "Makes {name} {who}", "preview": "Shows {what} {area} in the browser", "make_it": "Makes what the preview showed", "look_at_tags": "Looks at your tags",
         "show_in_game": "Neverwinter Nights: {how} {haks}", "make_release": "Packs the module for others {version}",
         "prefer": "Keeps in mind: {what} {choice}", "world": "The palette of your world: {says}", "color_chart": "Looks at the colors for {what}", "set_properties": "Settings of {what}", "new_area": "New area {name} {rooms} {inside_of}",
         "shape_terrain": "Shapes the ground of {area}", "where_fits": "Looks where {what} fits in {area}", "area_map": "Reads the map of {area}",
         "list_tilesets": "Looks through the tilesets", "review_area": "Looks over the finished area {area}", "describe_tiles": "Looks at what tiles show", "describe_tileset": "Looks at the tileset {tileset}",
         "link_areas": "Links {tag} with {to_tag}", "find_blueprints": "Looks for {contains}",
         "edit_blueprint": "Edits the {kind} {name}", "write_conversation": "Writes the conversation {name}", "make_script": "Writes and compiles {name}",
         "write_script": "Writes the script {name}", "compile_script": "Compiles {name}",
         "read_script": "Reads the script {name}", "change_script": "Changes the script {name}", "save_module": "Saves the module",
         "update_original": "Your own module: {module}", "add_haks": "Adds {haks}",
         "set_parameters": "Sets the script's parameters: {values}", "close_toolset": "Closes the toolset"}


def in_words(name, args, doing=None):
    """A step as a person would say it. doing: what the libraries say of their tools"""
    says = WORDS | (doing or {})
    class Known(dict):
        def __missing__(self, key):
            return ""
    plain = {k: " > ".join(map(str, v)) if isinstance(v, list) else v for k, v in args.items()}
    text = says[name].format_map(Known(plain)) if name in says else f"{name.replace('_', ' ')} {plain.get('name') or plain.get('area') or ''}"
    return " ".join(text.split())[:160]


def called(client):
    """What a client calls itself, as a person would say it: claude-code -> Claude"""
    words = " ".join(re.sub(r"[-_/]+", " ", str(client)).split())
    return "Claude" if "claude" in words.lower() else "Local agent" if words.lower() == "local agent" else words[:1].upper() + words[1:40] or "An agent"


class Here:
    def __init__(self, data, box=None):
        self.file, self.box = Path(data) / "agents" / f"{os.getpid()}.json", Path(box or Path(data) / "inbox" / f"agent-{os.getpid()}")
        self.about, self.new, self.thread, self.gone, self.serves = {}, threading.Event(), None, False, False

    def says(self, **what):
        """what: name, model, module, does ("": it thinks, or waits for its user), wakes: it hears its box also while it does nothing"""
        about = {**self.about, **what}
        if "does" in what:
            about["at"] = time.time()
        self.about = about
        if about.get("name"):
            self.new.set()
            if not self.thread:
                self.thread = threading.Thread(target=self.goes_on, daemon=True, name="here")
                self.thread.start()
                atexit.register(self.leaves)

    def goes_on(self):
        again = 0
        while not self.gone:
            if not again:
                self.new.wait(OFTEN)
            time.sleep(SOON)
            self.new.clear()
            again = 0 if self.writes() or again == TRIES else again + 1

    def writes(self):
        """Whether it stands there now"""
        part = self.file.with_suffix(".partial")
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            part.write_text(json.dumps({**self.about, "box": str(self.box)}), "utf-8")
            if not self.gone:
                part.replace(self.file)
        except OSError:  # somebody reads it just now, or the disk is full
            return False
        return True

    def leaves(self):
        self.gone = True
        for file in (self.file, self.file.with_suffix(".partial")):
            try:
                file.unlink(missing_ok=True)
            except OSError:  # it is old soon
                pass
