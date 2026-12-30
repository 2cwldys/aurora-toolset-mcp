"""People from a sentence: what this library brings along. It has no tool of its own: make_person, preview, place and whatever wants to know whether words are about somebody ask it. people.py knows the
races, trades and what fits to them, one more is one more entry there; faces.py knows the game's heads, portraits and voices by how they look and sound; ghosts.py lets one see through a ghost"""
import faces
import ghosts
import groups
import hakbox
import people
import scenes
from module_check import CHAINS
from shelf import FOLK, GIVERS, Folk, Giver, Library

here = Library(__file__, "1.0", "people and monsters from one sentence: race, class, trade, looks, clothes and weapons, and what fits where nothing was said",
               needs=("bodies",),
               tries=[("a camp in the forest with an old dwarf smith with a gray beard and a young elf ranger with a bow", {
                       "a dwarf": lambda old, new: any(int(one["fields"]["Race"]) == 0 for one in new.people),
                       "an elf": lambda old, new: any(int(one["fields"]["Race"]) == 1 for one in new.people),
                       "with a bow": lambda old, new: any("bow" in " ".join(one["worn"].values()) for one in new.people),
                       "both dressed": lambda old, new: len(new.people) > 1 and all(2 in one["worn"] for one in new.people)}),
                      ("a village square with eight villagers", {
                       "eight of them": lambda old, new: len(new.people) >= 8,
                       "men and women": lambda old, new: {int(one["fields"].get("Gender", 0)) for one in new.people} == {0, 1},
                       "each with a face": lambda old, new: len({tuple(int(one["fields"].get(field, 0)) for field in ("Gender", "Appearance_Head", "Color_Hair")) for one in new.people}) > 5,
                       "clothes of their own": lambda old, new: len({tuple(int(item.get(f"{layer}Color", 0)) for item in one["fields"].get("Equip_ItemList", []) for layer in ("Cloth1", "Cloth2", "Leather1")) for one in new.people}) > 3})])
CHAINS.append({ghosts.SCRIPT: ghosts.KEEPS})
GIVERS.append(Giver(lambda line, haks: (line, None), ghosts.give, lambda gift: "", seen=lambda fields, gift, on: ghosts.give(fields), needs=ghosts.needed))
scenes.SEE_THROUGH.append(ghosts.clear)
FOLK.append(Folk(people.understood, people.is_somebody, people.lines_of, people.told_of, people.beings, people.another, groups.beside, people.whom))
hakbox.after.append(lambda path: (people.class_names.cache_clear(), people.beings.cache_clear(), people.heads_there.cache_clear(), faces.forget()))  # a hak may have brought a class, heads, portraits and voices
