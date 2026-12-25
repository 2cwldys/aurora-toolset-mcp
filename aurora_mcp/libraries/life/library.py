"""Life in an area: what this library brings along. It has no tool of its own: make_person asks it what people do, and each area that is made or changed whether its doors lead somewhere.
doing.py knows what people do and the words for it, one more is one more entry there; company.py finds everybody a place that fits; living.py puts them there; scripts/ is what they run in the game"""
import jobs
import living
import scenes
from shelf import LIVES, Library, Life

here = Library(__file__, "1.0", "where people sit, stand and walk, what they do by day and at night, and doors that lead nowhere yet")
LIVES.append(Life(living.heard, living.without, living.lived, living.unbarred))
jobs.FINISHES.append(living.finish)
scenes.POSERS.append(living.pose_of)
