"""The last words of a wish, written by the program from what the steps answered. Small models end with "Everything is exactly as you wished!" before anything was made, and with a king on
his throne though the answer said that there is none. So whoever built something doesn't say himself how it went."""
import re

NOTE = re.compile(r"^(?:- )?(NOT as said|Not placed|NOT FINISHED|LEFT OUT|NOBODY HAS IT YET|NOT POSSIBLE)\b(?:, it doesn't work any more)?:? *(.+)$", re.M)  # how the tools say what isn't as it was wished
CALL = re.compile(r"\b[a-z]+(?:_[a-z0-9]+)*\(")  # what follows is meant for the model
SOMEBODY = re.compile(r"^(?:Shown: |Made |Changed )['\"]([^\n]+?)['\"], blueprint [^:\n]+: [^\n]*?\b(?:Good|Neutral|Evil)\b", re.M)  # and not the axe that was made for him, for only people have an alignment
OFFERS = re.compile(r"\b(?:would you like|do you want|shall i|should i|want me to|anything else|let me know)\b", re.I)  # the program asks that itself
FILLS = r"(?:(?:now|first|so|then|next|also|okay|ok|alright|hmm+|wait|actually|but|and|great|good|since\b[^,]*|as\b[^,]*|because\b[^,]*|before\b[^,]*)\b[,.!]?\s+)*"
ALOUD = re.compile(rf"^[\W_]*{FILLS}(?:the user\b|(?:i|we)(?:['’]ll| will)? (?:still |also |now |just )*(?:need|have|ought) to\b|(?:i|we) (?:still |also |now |just |probably )*(?:should|must)\b(?!.*\?)"  # what a model says to itself
                   r"|(?:based on|according to|looking at|from) (?:the |my |this )?(?:guide|answer|tools?|result|instructions?|rules?|context)\b|let me (?:first )?(?:think|check|re-?read|look at the (?:guide|tools?|answer))\b|my (?:task|instructions?)\b)", re.I)
NAMED, TOLD = 6, 4  # so many people are named, and so many things that went wrong


def plain(note):
    """The part of a note that is meant for people"""
    note = " ".join(note.split())
    if call := CALL.search(note):
        note = note[:max(note.rfind(". ", 0, call.start()), 0)]
    return note.strip(" .")


def spoken(text, tools=()):
    """What of a model's words is said to the user. Small ones think aloud: "The user has taken the second picture. Now I need to build it", and tell which tool they will call with which words"""
    calls = re.compile(rf"\b(?:{'|'.join(map(re.escape, tools))})\b") if tools else None
    all_of_it = re.split(r"(?<=[.!?:])\s+(?=[\"'“(*]*[A-Z])", text)
    left = [one for one in all_of_it if not ALOUD.match(one) and not (calls and calls.search(one))]
    return text if len(left) == len(all_of_it) else " ".join(left)


def question(answer):
    """The question with which the model ends, if only the user can answer it"""
    last = re.split(r"(?<=[.!?:])\s+", answer.strip())[-1]
    return last if last.endswith("?") and not OFFERS.search(last) else ""


class Truth:
    """What the steps of one wish answered"""
    def __init__(self):
        self.areas, self.people, self.talks, self.changed, self.others, self.notes, self.lost = {}, {}, set(), {}, {}, [], {}

    def heard(self, name, args, text, words, fine):
        """words: the step in words, as the user saw it. Only whole jobs come here"""
        args = args if isinstance(args, dict) else {}
        own, notes = list(dict.fromkeys(SOMEBODY.findall(text))) if name == "make_person" else [], [short for hit in NOTE.finditer(text) if (short := plain(hit[2]))]
        self.notes = [note for note in self.notes if note not in notes and not (fine and any(one in note for one in own))] + notes  # who was made anew stands otherwise now
        if not fine:
            return
        said = str(args).lower()
        self.lost = {word: whose for word, whose in self.lost.items() if word.lower() not in said}
        if name == "new_area":
            self.areas[str(args.get("name") or args.get("area") or "an area")] = True
        elif name == "make_person" and own:
            self.people.update(dict.fromkeys(own))
        elif name == "write_conversation":
            self.talks.add(str(args.get("speaker") or args.get("name")))
        elif name in ("edit_blueprint", "set_properties"):
            values = [*map(str, args["wears"] if isinstance(args.get("wears"), list) else ()), *(f"{key} {value}" for one in args.values() if isinstance(one, dict) for key, value in one.items())]
            whose = re.match(r"(?:SHOWN ONLY.*\n)?([A-Z][^\n(:]{1,40}) \(", text)
            self.changed[(whose[1] if whose else str(args.get("name") or args.get("what") or "")).replace("_", " ")] = ", ".join(values)[:120]
        elif name not in ("open_module", "save_module", "make_it"):
            self.others[words[:80]] = True

    def nothing_came_of(self, word, whose):
        self.lost[word] = whose

    def wrong(self, missing=()):
        """What isn't as it was wished, in one sentence, or \"\" """
        notes = list(dict.fromkeys(self.notes))
        told = notes[:TOLD] + ([f"{len(notes) - TOLD} more of that kind"] if len(notes) > TOLD else [])
        told += [f"nothing came of {', '.join(f'{word!r} for {whose}' for word, whose in list(self.lost.items())[:TOLD])}"] if self.lost else []
        told += [f"nobody has done this yet: {', '.join(missing)}"] if missing else []
        return f"Not as you wished: {'; '.join(told)}." if told else ""

    def told(self, shown, missing=()):
        """The end of a wish, or "" if nothing was built. shown: it is only a preview yet"""
        there = [f"the area {area}" for area in self.areas]
        if self.people:
            names = [*self.people]
            there.append((f"{len(names)} people: " if len(names) > 1 else "") + ", ".join(names[:NAMED]) + (f" and {len(names) - NAMED} more" if len(names) > NAMED else ""))
        there += [f"a conversation for {len(self.talks)} of them" if self.people else f"a conversation for {', '.join(sorted(self.talks))}"] if self.talks else []
        there += [f"{who} changed" + (f" ({what})" if what else "") for who, what in self.changed.items()]
        if self.others:
            steps = [step[:1].lower() + step[1:] for step in self.others]
            there.append(("besides: " if there else "") + ", ".join(steps[:3]) + (f" and {len(steps) - 3} more steps" if len(steps) > 3 else ""))
        return " ".join(filter(None, ((("In the preview, and not made yet: " if shown else "Done: ") + "; ".join(there) + ".") if there else "", self.wrong(missing)))) if there else ""
