"""The game's own scripts by what they do and where they hang. gamebook/ holds the notes that were written by hand, gamerules.py reads the others from their code (nssreader.py), gameindex.py keeps what is known of all of them,
gamesearch.py finds the one that a sentence means (gamewords.py has the words), and gameanswers.py says it: in look_up and in read_script"""
import compiler
import enacting
import gameanswers
import gametwins
import lookup
import oneself
import playsteps
import playthrough
import reference
import talking
from shelf import Library

here = Library(__file__, "1.0", "the game's own scripts by what they do: which of its thousands fits a wish, where it hangs, and what it needs there",
               start='Something shall happen in the game? Ask before you write a script: `look_up("the merchant opens his shop in the talk")`. The game has thousands that are tried, and the answer holds the call that hangs the right one up.')
lookup.MEETS.append(gameanswers.meets)
reference.ALSO.append(gameanswers.also)
reference.MEANT.append(gameanswers.meant)
compiler.AFTER.append(gametwins.written)
compiler.READS.append(oneself.told)
compiler.TRIES.append(enacting.played)
compiler.CASTS.append((enacting.spells, enacting.cast))
compiler.TALKS.append((talking.played, talking.tour))
compiler.PLAYS.append((playthrough.played, playsteps.told))
