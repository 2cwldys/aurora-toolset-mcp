"""What somebody has on, laid out as the window of the game shows it: a place for each slot, with the picture of what lies there, its name and what it does. The page draws that beside the figure, see scenes.PLANS"""
import re

import doll
import palette
import slots
import wardrobe

WISH = {"right ring": "a gold ring with a ruby", "left ring": "a signet ring with a lion", "arrows": "blue arrows", "head": "a winged helmet", "chest": "a green coat with gold trim", "boots": "boots with spurs", "arms": "clawed gauntlets", "right hand": "a longsword with a red glow", "left hand": "a shield with a lion",
        "cloak": "a blue cloak with a white edge", "neck": "an amulet like a sun", "belt": "a belt with pouches"}  # what an empty place could hold. The others say "bolts"
AROUND = ("head", "neck", "chest", "belt", "right hand", "right ring", "boots"), ("cloak", "arms", "left hand", "left ring", "arrows", "bolts", "bullets")  # left and right of the figure, from above. It looks at us, so its right hand is on the left
KNOWN = {}  # {what a picture shows: its file}


def filed(item, on, sex="m"):
    """The file with its picture for the page, or "" """
    looks = sorted((key, str(value)) for key, value in item.items() if re.match(r"BaseItem$|x?ModelPart|x?ArmorPart_|APart_|\w+Color$", key))
    key = on.print, repr((looks, sex))
    if key not in KNOWN or KNOWN[key] and not (on.folder / KNOWN[key]).is_file():
        look = doll.lying(item, on, sex)
        KNOWN[key] = on.flat(look, clear=True) if look else ""
    return KNOWN[key]


def told(place, item, haks=()):
    """[what it does, what others see of it, from which words it was made]"""
    return [", ".join(wardrobe.magic_of(item, haks)) or "Without magic", *(words for tells in wardrobe.TELLS if (words := tells(place, item, haks)))]


def plan(on, fields):
    """All places of somebody for the page, or None for whoever has none, such as a wolf"""
    worn = wardrobe.worn_by(fields, on.item)[0]
    try:
        person = "P" in str(on.row("appearance", int(fields.get("Appearance_Type", 6))).get("MODELTYPE") or "").upper()
    except ValueError:  # a small game has no such table
        person = True
    if not person and not any(wardrobe.SLOTS[place][1] in worn for place, slot in slots.SLOTS.items() if slot.spot):
        return None
    out, codes = [], {entry.struct_id: str(entry.get("EquippedRes") or entry.get("TemplateResRef") or "").lower() for entry in fields.get("Equip_ItemList", [])}
    for place, slot in slots.SLOTS.items():
        if not slot.spot:
            continue
        side = place in AROUND[1]
        one, number = {"at": slot.spot, "beside": [side * 2 - 1, AROUND[side].index(place)], "name": slot.title}, wardrobe.SLOTS[place][1]
        if item := worn.get(number):
            one |= {"what": palette.spoken(item.get("LocalizedName")) or codes.get(number) or "Something", "told": told(place, item, on.haks), "picture": filed(item, on, "f" if int(fields.get("Gender", 0)) == 1 else "m")}
            one |= {"key": f"thing:{codes[number]}.uti"} if codes.get(number) else {}
        else:
            one["told"] = [f"Nothing is here. Say to your agent: \"{WISH.get(place, place)}\"."]
        out.append(one)
    return {"title": "What they wear", "wide": slots.WINDOW[0], "high": slots.WINDOW[1], "places": out}
