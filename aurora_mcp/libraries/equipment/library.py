"""Everything that somebody wears: what this library brings along. It has no tool of its own: make_thing, make_person, edit_blueprint and preview ask it. Two ways lead to a look: tailor.py, cloaks.py
and plainwear.py put it together from what the game has, in colors of its own, and armory.py with armorforms.py, shells.py, relief.py and robes.py, and mantles.py with capes.py, make new models around
the body. outfits.py with ornaments.py makes all that goes with a suit, from the helmet to the ring, and dressing.py puts it on somebody.
inventory.py lays all of it out beside them on the preview page. A form, a cut, a garment or an ornament more is one more entry in their tables"""
import armory
import cloaks
import dressing
import forge
import inventory
import mantles
import plainwear
import tailor
from modelbox import STARTS
from scenes import PLANS
from shelf import GIVERS, MAKERS, Giver, Library, Maker
from wardrobe import CUTS, FINE, TELLS

here = Library(__file__, "2.0", "armor, robes, helmets, clothes and cloaks from a sentence: the game's in colors of their own, or of an own shape, and whole sets",
               ahead_of=("bodies",),  # of "a helmet with horns" the horns belong to the helmet, and are no horns that grow on a head
               tries=[("a castle room with an old knight in spiked black plate armor and a horned helmet", {
                       "the knight": lambda old, new: bool(new.who(".*knight")),
                       "in armor": lambda old, new: any(2 in one["worn"] for one in new.who(".*knight")),
                       "with a helmet": lambda old, new: any(1 in one["worn"] for one in new.who(".*knight"))}),
                      ("a shop with a merchant in a dark green robe with a red cloak", {
                       "the merchant": lambda old, new: bool(new.who(".*merchant")),
                       "in a robe": lambda old, new: any(2 in one["worn"] for one in new.who(".*merchant")),
                       "with a cloak": lambda old, new: any(64 in one["worn"] for one in new.who(".*merchant"))})])


FINE += tailor.FINE
CUTS += [cloaks.CUT, plainwear.CUT]
TELLS.append(dressing.known)
PLANS.append(inventory.plan)
MAKERS.append(Maker(mantles.claims, mantles.made, behind=forge.behind))
MAKERS.append(Maker(armory.claims, armory.made, behind=forge.behind))
STARTS.append(forge.begun)
MAKERS.append(tailor.MAKER)  # behind them: what gets a shape of its own is no thing of the game in another color
GIVERS.append(Giver(dressing.cloaked, lambda fields, gift, files, haks, title: [], lambda gift: "", None, dressing.put_on))
GIVERS.append(Giver(dressing.heard, lambda fields, gift, files, haks, title: [], lambda gift: "", None, dressing.before))
GIVERS.append(Giver(dressing.shielded, lambda fields, gift, files, haks, title: [], lambda gift: "", None, dressing.put_on))
