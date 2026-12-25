"""People from a sentence: what this library brings along. It has no tool of its own: make_person, preview, place and whatever wants to know whether words are about somebody ask it. people.py knows the
races, trades and what fits to them, one more is one more entry there; faces.py knows the game's heads, portraits and voices by how they look and sound"""
import hakbox
import people
from shelf import FOLK, Folk, Library

here = Library(__file__, "1.0", "people and monsters from one sentence: race, class, trade, looks, clothes and weapons, and what fits where nothing was said",
               tries=[("a camp in the forest with an old dwarf smith with a gray beard and a young elf ranger with a bow", {
                       "a dwarf": lambda old, new: any(int(one["fields"]["Race"]) == 0 for one in new.people),
                       "an elf": lambda old, new: any(int(one["fields"]["Race"]) == 1 for one in new.people),
                       "with a bow": lambda old, new: any("bow" in " ".join(one["worn"].values()) for one in new.people),
                       "both dressed": lambda old, new: len(new.people) > 1 and all(2 in one["worn"] for one in new.people)})])
FOLK.append(Folk(people.understood, people.is_somebody, people.lines_of, people.told_of, people.beings, people.another))
hakbox.after.append(lambda path: (people.class_names.cache_clear(), people.beings.cache_clear()))  # a hak may have brought a class
