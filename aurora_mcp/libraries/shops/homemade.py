"""Plain goods that people like to name and the game has none of: bread, honey, candles, toys. Each is a small thing of its own with a picture that the game has for such things, so no hak is needed. It does nothing but
lie in a bag. The pictures were chosen by eye. Library "shops"."""
import re
from typing import NamedTuple

from nwn import gff
from nwn.types import FileMagic

from creatures import text
from module_check import packed

MARK = "au_g_"  # so begins the blueprint of each of them
FOLDER = "Homemade"
SMALL, WIDE, TALL = 24, 29, 79  # rows of baseitems.2da: things of 1 x 1, 2 x 2 and 1 x 2 fields. Each has pictures of its own


class Plain(NamedTuple):
    kind: str    # as an answer names what people ask for: several things may be of one kind
    said: str    # a pattern for it
    name: str
    base: int
    icon: int
    price: int
    about: str
    own: str = ""      # the code of its blueprint, if another library makes it
    made: bytes = b""  # and that blueprint

    @property
    def code(self):
        return self.own or MARK + re.sub(r"[^a-z]+", "_", re.sub(r"\b(?:of|in|a|an|the)\b ", "", self.name.lower()))[:11]


THINGS = tuple(Plain(*row) for row in (
    ("bread", r"(?:fresh |warm )?breads?|loa(?:f|ves)(?: of bread)?|buns?|rolls", "Loaf of Bread", WIDE, 13, 1, "It is round, with a dark crust."),
    ("pies", r"(?:sweet |fruit |fresh )?(?:pies?|tarts?)", "Sweet Pie", WIDE, 99, 3, "It is still warm."),
    ("apple pies", r"(?:sweet |fresh )?apple (?:pies?|tarts?)", "Apple Pie", WIDE, 99, 3, "It is still warm, and smells of apples."),
    ("meat pies", r"meat pies?|past(?:y|ies)", "Meat Pie", WIDE, 99, 3, "Its crust is brown, and what is in it is hot."),
    ("cakes", r"(?:sweet |fresh )?cakes?", "Cake", WIDE, 99, 3, "It is soft and sweet."),
    ("honey cakes", r"(?:sweet |fresh )?honey[- ]?cakes?", "Honey Cake", WIDE, 99, 3, "It is brown and sticks to the fingers."),
    ("cheese", r"cheeses?", "Cheese in a Cloth", WIDE, 108, 3, "A whole small cheese, bound into a cloth."),
    ("butter", r"butter", "Butter in a Cloth", WIDE, 108, 2, "A piece of butter, bound into a wet cloth."),
    ("milk", r"milk", "Bottle of Milk", TALL, 4, 1, "It was filled this morning."),
    ("eggs", r"eggs?", "Egg", SMALL, 33, 1, "The egg of a hen."),
    ("honey", r"honey|(?:jars?|pots?) of honey", "Jar of Honey", SMALL, 88, 5, "A clay jar, closed with wax."),
    ("fruit", r"(?:fresh )?fruits?|apples?|pears?|plums?", "Apples", SMALL, 66, 1, "Two of them on one twig."),
    ("berries", r"(?:straw|rasp|blue|black)?berr(?:y|ies)", "Pouch of Berries", TALL, 22, 1, "They were picked in the woods."),
    ("vegetables", r"(?:fresh )?vegetables?|cabbages?|carrots?|turnips?|potato(?:es)?|onions?|beans?|pumpkins?", "Bag of Vegetables", WIDE, 108, 2, "Cabbages, carrots and turnips."),
    ("soup", r"(?:hot )?(?:soups?|stews?|porridge)", "Bowl of Soup", SMALL, 11, 2, "It is thick and hot."),
    ("sausages", r"sausages?", "Sausage", TALL, 2, 2, "It was smoked for a long time."),
    ("salt", r"salt", "Pouch of Salt", TALL, 22, 5, "It came a long way."),
    ("spices", r"spices?|pepper|cinnamon|saffron", "Pouch of Spices", TALL, 23, 15, "One smells them through the leather."),
    ("sugar", r"sugar", "Pouch of Sugar", TALL, 22, 6, "It is brown and coarse."),
    ("tea", r"teas?", "Pouch of Tea", TALL, 23, 4, "Dried leaves."),
    ("tobacco", r"(?:pipe ?weed|tobacco)", "Pouch of Tobacco", TALL, 23, 4, "Dried and cut leaves for a pipe."),
    ("flour", r"flour|grain", "Bag of Flour", WIDE, 108, 1, "It dusts a little."),
    ("sweets", r"sweets?|cand(?:y|ies)|lollipops?", "Lollipop", SMALL, 75, 1, "It has rings of many colors."),
    ("mead", r"mead", "Mug of Mead", TALL, 3, 2, "It is made of honey."),
    ("cider", r"(?:apple )?cider", "Mug of Cider", TALL, 3, 1, "It is made of apples."),
    ("juice", r"(?:fruit |apple |berry )?juices?", "Bottle of Juice", TALL, 5, 2, "It is red and sweet."),
    ("water", r"(?:fresh |drinking |spring )?water", "Bottle of Water", TALL, 37, 1, "It is clear and cold."),
    ("flowers", r"(?:fresh |cut |wild )?flowers?|roses?|bouquets?", "Flower", SMALL, 3, 1, "It was cut this morning."),
    ("candles", r"(?:beeswax |wax |tallow )?candles?", "Candle", TALL, 32, 1, "It stands on a small plate."),
    ("lanterns", r"lanterns?|lamps?", "Lantern", TALL, 36, 8, "It is made of brass. It gives no light as long as it lies in a bag."),
    ("bells", r"(?:(?:cow|goat|sheep|hand|dinner|sleigh|small|little|brass|silver) )?bells?", "Small Bell", SMALL, 48, 3, "It has a clear sound."),
    ("ropes", r"(?:hemp |linen )?ropes?", "Coil of Rope", WIDE, 103, 1, "Fifty feet of it."),
    ("firewood", r"(?:fire ?)?wood|logs?", "Bundle of Firewood", TALL, 31, 1, "Dry sticks, bound together."),
    ("coal", r"(?:char)?coal", "Piece of Coal", SMALL, 36, 1, "It makes black fingers."),
    ("iron", r"(?:raw )?iron|(?:iron )?(?:bars?|ingots?)", "Bar of Iron", WIDE, 105, 5, "A smith can make something of it."),
    ("toys", r"(?:(?:wooden|carved|painted|children's|small) )*(?:toys?|dolls?|playthings?)", "Rag Doll", SMALL, 6, 2, "Somebody has sewn a blue shirt for it."),
    ("toys", "", "Painted Ball", SMALL, 21, 1, "It is made of wood, blue and yellow."),
    ("silk", r"silks?", "Bale of Silk", WIDE, 155, 60, "It is thin, soft and purple."),
    ("cloth", r"fabrics?|cloth|bales? of cloth", "Bale of Cloth", WIDE, 165, 8, "It is white and not yet dyed."),
    ("wool", r"(?:sheep's )?wools?|bales? of wool", "Bale of Wool", WIDE, 165, 6, "It is white and soft."),
    ("linen", r"linens?|bales? of linen", "Bale of Linen", WIDE, 165, 9, "It is white and cool to the touch."),
    ("carpets", r"carpets?|rugs?|blankets?", "Folded Carpet", WIDE, 159, 30, "It is woven in red and black."),
    ("carpets", "", "Folded Green Carpet", WIDE, 160, 30, "It is woven in green with yellow spots, and red below."),
    ("furs", r"furs?|pelts?|hides?", "Fur", WIDE, 5, 12, "The fur of a large animal."),
    ("leather", r"leathers?", "Piece of Leather", SMALL, 89, 4, "It is tanned and ready to be cut."),
    ("pottery", r"potter(?:y|ies)|(?:clay )?(?:pots?|jars?|jugs?)|earthenware", "Clay Pot", SMALL, 88, 2, "Its pattern was pressed into the wet clay."),
    ("perfume", r"perfumes?|scents?", "Bottle of Perfume", TALL, 50, 25, "It smells of flowers."),
    ("ink", r"inks?", "Ink and Quills", WIDE, 22, 6, "A small pot of ink and what one needs to write with it."),
    ("quills", r"quills?", "Quill", TALL, 29, 1, "The feather of a goose, cut to write with it."),
    ("paper", r"papers?|parchments?", "Sheet of Paper", WIDE, 15, 1, "Nothing is written on it yet."),
))


def kinds():
    """[(its title, what people say, a pattern for its folder)], for goods.KINDS"""
    return [(one.kind, one.said, rf"^{FOLDER} > {re.escape(one.kind)} >") for one in THINGS if one.said]


def blueprint(one):
    return one.made or packed(gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef(one.code), BaseItem=gff.Int(one.base), LocalizedName=text(one.name), Description=text(one.about), DescIdentified=text(one.about), Tag=gff.CExoString(one.code.upper()),
                             Charges=gff.Byte(0), Cost=gff.Dword(0), Stolen=gff.Byte(0), StackSize=gff.Word(1), Plot=gff.Byte(0), AddCost=gff.Dword(one.price), Identified=gff.Byte(1), Cursed=gff.Byte(0),
                             ModelPart1=gff.Byte(one.icon), PropertiesList=gff.List(), PaletteID=gff.Byte(23), Comment=gff.CExoString("The library shops made it: plain goods to be sold")), FileMagic(b"UTI "))


def files(codes, had=()):
    """{name: bytes} of those of them that a shop sells. had: the files of the module: what lies there already belongs to the user, who may have changed it"""
    return {f"{one.code}.uti": blueprint(one) for one in THINGS if one.code in codes and f"{one.code}.uti" not in had}
