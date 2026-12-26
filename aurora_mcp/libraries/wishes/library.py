"""What a wish names and nobody made yet: review_area tells it, and local agents hear it before they call something finished"""
import air
import asked
import demands
import jobs
import proof
import tasks
import titles
import wanted
from shelf import Library

here = Library(__file__, "1.0", "compares the user's words with what stands in the saved area", needs=("people",))
jobs.LACKS += [wanted.told, wanted.filled]
demands.HEARS += [asked.hears, air.hears, titles.hears, tasks.hears]
demands.MEANT.append(proof.meant_by)
demands.CHECKS += [titles.checks, proof.checks, air.checks, tasks.checks]
