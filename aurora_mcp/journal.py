"""The journal of a module: a talk says what is to stand in it, in words, and here these words get their quest and their number. The toolset's own editor can only choose what is in the journal already."""
import io
import re

from nwn import gff

import colortext
import dialogs
import gfftree
from creatures import text
from module_check import load_gff

FILE = "module.jrl"
STEP = re.compile(r"\s*(?P<number>\d{1,5})\s*(?P<end>,?\s*(?:the )?(?:end|done|last|finished))?\s*(?:[:.)]\s*(?P<words>\S.*))?$", re.I | re.S)  # "2: The trader is found", "3 end: She has him back", or only "2"


def tag_of(quest):
    return re.sub(r"\W+", "_", str(quest).strip().lower()).strip("_")[:32]


def named(one):
    return colortext.title(one["Name"]).strip().lower()


def entered(data, lines):
    """Enters what the lines of a talk want to have in the journal. data: the file as it is, or None -> (the file, or None if nothing is new, the lines with tags and numbers, [what was done])"""
    lines = [dict(line) for line in lines]
    root, kind = load_gff(data) if data else (gff.Struct(0xFFFFFFFF, Categories=gff.List()), b"JRL ")
    quests, said, new = list(root.get("Categories", ())), [], False

    def go(rows):
        nonlocal new
        for n, line in enumerate(rows):
            line = rows[n] = dict(line)
            line["replies"] = [dict(one) for one in line.get("replies") or []]
            if line.get("quest"):
                asked, tag = str(line["quest"]).strip(), tag_of(line["quest"])
                step = STEP.fullmatch(str(line.get("quest_entry") or "").strip())
                words = " ".join((step["words"] or "" if step else str(line.get("quest_entry") or "")).split())
                quest = next((one for one in quests if str(one["Tag"]).lower() in (tag, asked.lower()) or named(one) == asked.lower()), None)
                if not quest:
                    if not words:
                        raise ValueError(f"The journal has no quest {asked!r}. Say in \"quest_entry\" what it shall tell the player: \"1: ...\". Nothing was written.")
                    quest = gff.Struct(len(quests), Name=text(asked), Priority=gff.Dword(4), Comment=gff.CExoString(""), Tag=gff.CExoString(tag), XP=gff.Dword(0), Picture=gff.Word(0xFFFF), EntryList=gff.List())
                    quests.append(quest)
                    new = True
                have = {int(one["ID"]): one for one in quest.get("EntryList", ())}
                same = next((number for number, one in have.items() if words and colortext.title(one["Text"]) == colortext.plain(words)), None)
                number = int(step["number"]) if step else same or max(have, default=0) + 1
                if number not in have and not words:
                    raise ValueError(f"The quest {asked!r} has the entries {', '.join(map(str, sorted(have))) or 'none'}, not {number}. Say what it tells the player: \"{number}: ...\". Nothing was written.")
                if words and number != same:
                    have[number] = gff.Struct(0, ID=gff.Dword(number), End=gff.Word(bool(step and step["end"])), Text=text(words))
                    quest["EntryList"] = gff.List([gff.Struct(n, **{key: value for key, value in have[each].items()}) for n, each in enumerate(sorted(have))])
                    new = True
                    said.append(f"In the journal, quest {quest['Tag']}, entry {number}: {words[:60]}")
                line["quest"], line["quest_entry"] = str(quest["Tag"]), number
            go(line["replies"])
    go(lines)
    if not new:
        return None, lines, said
    root["Categories"], out = gff.List(quests), io.BytesIO()
    gfftree.write(out, root, kind)
    return out.getvalue(), lines, said
