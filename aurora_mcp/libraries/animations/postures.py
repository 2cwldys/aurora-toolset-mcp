"""A pose in words, as one would tell it to an actor: "right hand at the mouth, left hand on the hip, bends 10, looks down". What isn't said stays as it was at the moment before.
A movement is a few such moments with their times. The file of one is read by gestures.py, how the joints follow finds puppet.py"""
import re

from gamemodels import rotated
from puppet import SIDES, Body, Pose, plus, unit

NUMBER = r"[-+]?\d+(?:\.\d+)?"
# where a hand can be: the part of the body with which the place moves, and its middle, right, ahead and up of the feet of somebody who stands upright. For the left hand the first number is turned around
SPOTS = {
    r"(?:on |at )?(?:the |its |their )?hips?": ("torso_g", (0.24, 0.06, 1.08)), r"(?:on |at |before )?(?:the |its |their )?(?:belly|stomach)": ("torso_g", (0.09, 0.27, 1.14)),
    r"(?:on |at |before )?(?:the |its |their )?(?:chest|heart)": ("torso_g", (0.05, 0.25, 1.42)), r"(?:on |at )?(?:the |its |their )?(?:other |left |right )?elbow": ("torso_g", (-0.19, 0.22, 1.24)),
    r"(?:on |at )?(?:the |its |their )?(?:other |left |right )?shoulder": ("torso_g", (-0.17, 0.14, 1.56)), r"behind (?:the |its |their )?back": ("torso_g", (0.05, -0.2, 1.1)),
    r"(?:at |before |to )?(?:the |its |their )?(?:mouth|lips)": ("head_g", (0.05, 0.22, 1.66)), r"(?:at |on |under )?(?:the |its |their )?chin": ("head_g", (0.04, 0.19, 1.6)),
    r"(?:at |before |over |to )?(?:the |its |their )?(?:eyes|face)": ("head_g", (0.08, 0.2, 1.76)), r"(?:at |on |to )?(?:the |its |their )?(?:forehead|brow)": ("head_g", (0.11, 0.16, 1.84)),
    r"(?:at |behind |to )?(?:the |its |their )?ear": ("head_g", (0.19, 0.06, 1.74)), r"(?:above|over) (?:the |its |their )?head": ("torso_g", (0.16, 0.08, 2.12)),
    r"(?:straight )?ahead|(?:out )?(?:in front|before it|before them)": ("torso_g", (0.14, 0.56, 1.42)), r"(?:out )?to the side": ("torso_g", (0.74, 0.08, 1.45)),
    r"(?:hangs? )?down|at (?:the |its |their )?sides?": ("torso_g", (0.33, 0.1, 0.9)), r"(?:on |at |above )?(?:the |a )?(?:table|bench|counter|bar|anvil|desk)": ("", (0.18, 0.5, 1.06)),
    r"(?:on |at )?(?:the |its |their )?knees?": ("knee", (0.0, 0.07, 0.05)), r"(?:on |at |to )?(?:the )?(?:ground|floor)": ("", (0.18, 0.42, 0.09)),
}
WAYS = {"up": (0, 0, 1), "down": (0, 0, -1), "ahead": (0, 1, 0), "forward": (0, 1, 0), "back": (0, -1, 0), "right": (1, 0, 0), "left": (-1, 0, 0), "higher": (0, 0, 1), "lower": (0, 0, -1)}
STANDS = {  # legs and hips
    r"stands?(?: up| upright| still)?": {"hips": (0.0, 0.0, 0.0), "feet": Pose().feet, "toes": (0.0, 0.0)},
    r"(?:with )?(?:the |its )?(?:feet|legs) apart": {"feet": ((0.22, 0.0, 0.0, -20.0), (-0.22, 0.0, 0.0, 20.0)), "hips": (0.0, 0.0, -0.03)},
    r"(?:with )?(?:the |its )?(?:feet|legs) together": {"feet": ((0.07, 0.0, 0.0, -8.0), (-0.07, 0.0, 0.0, 8.0))},
    r"left foot (?:ahead|forward|first)": {"feet": ((0.2, -0.1, 0.0, -25.0), (-0.14, 0.18, 0.0, 6.0)), "hips": (0.0, 0.02, -0.03)},
    r"right foot (?:ahead|forward|first)": {"feet": ((0.14, 0.18, 0.0, -6.0), (-0.2, -0.1, 0.0, 25.0)), "hips": (0.0, 0.02, -0.03)},
    r"kneels?(?: on (?:one|the right) knee)?": {"feet": ((0.13, -0.42, 0.02, -6.0), (-0.13, 0.3, 0.0, 6.0)), "toes": (68.0, 0.0), "hips": (0.02, -0.08, -0.52)},
    r"kneels? on both knees": {"feet": ((0.13, -0.42, 0.02, -4.0), (-0.13, -0.42, 0.02, 4.0)), "toes": (68.0, 68.0), "hips": (0.0, 0.02, -0.5)},
    r"crouch(?:es)?": {"feet": ((0.2, -0.08, 0.0, -24.0), (-0.18, 0.14, 0.0, 14.0)), "toes": (30.0, 0.0), "hips": (0.0, -0.1, -0.5)},
}
TURNS = {"bends": ("bend", 1.0), "leans right": ("lean", 1.0), "leans left": ("lean", -1.0), "twists left": ("twist", 1.0), "twists right": ("twist", -1.0), "leans back": ("bend", -1.0), "hips tilt": ("tilt", 1.0), "turns left": ("turn", 1.0),
         "turns right": ("turn", -1.0)}
LOOKS = {"left": (0, 1.0), "right": (0, -1.0), "down": (1, 1.0), "up": (1, -1.0)}
THUMB = r"(?:the |its )?(?:thing|tool|weapon|hammer|staff|broom|sword|spoon|cup|mug|book|pen|lute|flute|bow|axe|shovel|rod|torch|pipe|saw|brush|quill|stick)"


class Unsaid(ValueError):
    """Words that say nothing of a pose"""


def way_of(words):
    """"ahead and a little down" -> a direction"""
    out, much = [0.0, 0.0, 0.0], 1.0
    for word in re.findall(r"[a-z]+", words):
        if word in WAYS:
            out = [a + b * much for a, b in zip(out, WAYS[word])]
            much = 1.0
        elif word in ("little", "slightly", "bit"):
            much = 0.35
        elif word not in ("and", "a", "the", "to"):
            raise Unsaid(words)
    if not any(out):
        raise Unsaid(words)
    return unit(tuple(out))


def shift_of(words):
    """"0.1 higher and 0.05 left" -> meters right, ahead, up"""
    out, rest = (0.0, 0.0, 0.0), words
    for much, way in re.findall(rf"({NUMBER}) (?:m |meters? )?({'|'.join(WAYS)})", words):
        out = plus(out, tuple(float(much) * one for one in WAYS[way]))
        rest = re.sub(rf"{re.escape(much)} (?:m |meters? )?{way}", " ", rest, count=1)
    if re.search(r"[a-z\d]", re.sub(r"\band\b", " ", rest)):
        raise Unsaid(words)
    return out


class Actor:
    """Somebody who is told one moment after the other"""
    def __init__(self, bones):
        self.body, self.pose, self.hands, self.shaft = Body(bones), Pose(), {}, False

    def told(self, words):
        """The next moment -> its Pose"""
        self.shaft = False if re.search(r"\bhands?\b", words) else self.shaft
        for part in filter(None, (" ".join(one.lower().split()) for one in re.split(r"[;,]", words))):
            self.does(part)
        goals = {side: self.spot(side, *where) for side, where in self.hands.items()}
        pose = self.pose._replace(**goals)
        if self.shaft:  # what both hands hold goes from the right one through the left one
            along = unit(tuple(b - a for a, b in zip(pose.right, pose.left)))
            pose = pose._replace(holds=along, guides=along)
        return pose

    def does(self, part):
        pose = self.pose
        for pattern, values in STANDS.items():
            if re.fullmatch(pattern, part):
                self.pose = pose._replace(**values)
                return
        if hit := re.fullmatch(r"(?:(?P<which>right|left|both) )?hands? points? (?P<way>.+)", part):
            way = () if hit["way"] in ("as the arm", "as the arm does") else way_of(hit["way"])
            names = {"left": ("other",), "both": ("fist", "other")}.get(hit["which"], ("fist",))
            self.pose = pose._replace(**{name: way for name in names}, **{{"fist": "holds", "other": "guides"}[name]: () for name in names})
        elif hit := re.fullmatch(rf"(?P<whose>left |right )?{THUMB} points (?P<way>.+)", part):
            self.pose = pose._replace(**{"guides" if hit["whose"] == "left " else "holds": way_of(hit["way"])})
        elif hit := re.fullmatch(rf"(?P<which>right|left|both) hands? (?P<where>.+?)(?: (?P<more>{NUMBER} .+))?", part):
            sides = ("right", "left") if hit["which"] == "both" else (hit["which"],)
            for side in sides:
                self.hands[side] = self.where(side, hit["where"], hit["more"] or "", part)
        elif re.fullmatch(r"(?:both hands )?(?:hold (?:it|the shaft|the same)|on one shaft)", part):
            self.shaft = True
        elif hit := re.fullmatch(rf"(?P<what>{'|'.join(TURNS)})(?: by)? (?P<much>{NUMBER})", part):
            name, sign = TURNS[hit["what"]]
            self.pose = pose._replace(**{name: sign * float(hit["much"])})
        elif hit := re.fullmatch(rf"looks (?P<ways>(?:(?:{'|'.join(LOOKS)}) {NUMBER}(?: and )?)+)", part):
            look = [0.0, 0.0]
            for way, much in re.findall(rf"({'|'.join(LOOKS)}) ({NUMBER})", hit["ways"]):
                look[LOOKS[way][0]] = LOOKS[way][1] * float(much)
            self.pose = pose._replace(look=tuple(look))
        elif part == "looks ahead":
            self.pose = pose._replace(look=(0.0, 0.0))
        elif hit := re.fullmatch(rf"(?:(?P<which>right|left) elbow|elbows) out (?P<much>{NUMBER})", part):
            much = float(hit["much"])
            self.pose = pose._replace(elbows=(much if hit["which"] != "left" else pose.elbows[0], much if hit["which"] != "right" else pose.elbows[1]))
        elif hit := re.fullmatch(rf"(?:(?P<which>right|left) elbow|elbows) ahead (?P<much>{NUMBER})", part):
            much = float(hit["much"])
            self.pose = pose._replace(fore=(much if hit["which"] != "left" else pose.fore[0], much if hit["which"] != "right" else pose.fore[1]))
        elif hit := re.fullmatch(rf"(?:(?P<which>right|left) heel|heels) (?:up )?(?P<much>{NUMBER})(?: up)?", part):
            much = float(hit["much"])
            self.pose = pose._replace(toes=(much if hit["which"] != "left" else pose.toes[0], much if hit["which"] != "right" else pose.toes[1]))
        elif hit := re.fullmatch(rf"(?P<which>right|left) foot (?P<more>{NUMBER} .+)", part):
            n = 0 if hit["which"] == "right" else 1
            foot = (*shift_of(hit["more"]), pose.feet[n][3])
            self.pose = pose._replace(feet=tuple(foot if k == n else one for k, one in enumerate(pose.feet)))
        elif hit := re.fullmatch(rf"hips (?P<more>{NUMBER} .+)", part):
            self.pose = pose._replace(hips=shift_of(hit["more"]))
        else:
            raise Unsaid(part)

    def where(self, side, words, more, part):
        """-> (the bone with which it goes, its place on somebody upright, how far beside it)"""
        shift = shift_of(more) if more else (0.0, 0.0, 0.0)
        if re.fullmatch(rf"{NUMBER} .+", f"{words} {more}".strip()):
            return "", shift_of(f"{words} {more}".strip()), (0.0, 0.0, 0.0)
        for pattern, (bone, spot) in SPOTS.items():
            if re.fullmatch(pattern, words):
                return bone, (spot[0] * SIDES[side][1], *spot[1:]), shift
        raise Unsaid(part)

    def spot(self, side, bone, spot, shift):
        """Where that is while the body stands as it does now"""
        if not bone:
            return plus(spot, shift)
        turns, places = self.body.stands(self.pose)
        if bone == "knee":
            return plus(plus(places[f"{SIDES[side][0]}shin_g"], spot), shift)
        return plus(plus(places[bone], rotated(tuple(a - b for a, b in zip(spot, self.body.usual[bone])), turns[bone])), shift)
