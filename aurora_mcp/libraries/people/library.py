"""People from a sentence: what this library brings along. It has no tool of its own: make_person, preview, place and whatever wants to know whether words are about somebody ask it. people.py knows the
races, trades and what fits to them, one more is one more entry there; faces.py knows the game's heads, portraits and voices by how they look and sound"""
import hakbox
import people
from shelf import FOLK, Folk, Library

here = Library(__file__, "1.0", "people and monsters from one sentence: race, class, trade, looks, clothes and weapons, and what fits where nothing was said")
FOLK.append(Folk(people.understood, people.is_somebody, people.lines_of, people.told_of, people.beings))
hakbox.after.append(lambda path: (people.class_names.cache_clear(), people.beings.cache_clear()))  # a hak may have brought a class
