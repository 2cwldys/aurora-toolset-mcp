"""Buildings from everyday words: "three cottages around a well" in the words for a new area, and a house for a house that the tileset has no such name for"""
import hamlet
import jobs
from shelf import Library

here = Library(__file__, "1.0", "buildings from everyday words, in new areas outside and with place", needs=("people", "rooms"))
jobs.ALIKE.append(hamlet.alike)
jobs.LACKS.append(hamlet.lacking)
jobs.MORE.append(hamlet.built)
