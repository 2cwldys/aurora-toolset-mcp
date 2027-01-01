"""What a wish names and nobody made yet: review_area tells it, and local agents hear it before they call something finished"""
import air
import asked
import demands
import jobs
import occasions
import proof
import props
import tasks
import telling
import titles
import trimmings
import wanted
import wares
from shelf import Library

here = Library(__file__, "1.0", "compares the user's words with what stands in the saved area", needs=("people", "bodies", "things", "life", "rooms"))
jobs.LACKS += [wanted.told, wanted.filled]
demands.HEARS += [asked.hears, air.hears, titles.hears, tasks.hears, occasions.hears]
demands.PLACED += [props.settles, telling.settles, wares.settles, trimmings.settles]
demands.MEANT.append(proof.meant_by)
demands.CHECKS[:0] = [occasions.checks, props.checks, wares.checks, trimmings.checks]  # before those who only look for a thing of this name
demands.CHECKS += [titles.checks, proof.checks, air.checks, tasks.checks]
