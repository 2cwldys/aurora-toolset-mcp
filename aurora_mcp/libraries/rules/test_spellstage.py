"""How a spell is played on the page: who stands where, and what comes when. The tables, the models and the script are made up"""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]
import spellstage  # noqa: E402

import shelf  # noqa: E402

BALL = {"CONJANIM": "hand", "CONJTIME": "1500", "CONJHANDVISUAL": "vco_hand", "CASTANIM": "area", "CASTTIME": "1000", "PROJMODEL": "vpr_ball", "RANGE": "M", "WIZ_SORC": "3", "HOSTILESETTING": "1", "TARGETSHAPE": "sphere", "TARGETSIZEX": "2.5"}
HURTS = "effect a = EffectVisualEffect(1); effect b = EffectVisualEffect(2); effect c = EffectAreaOfEffect(1); effect d = EffectDamage(5);"
TABLES = {"visualeffects": {1: {"LABEL": "VFX_IMP_FROST", "TYPE_FD": "F", "IMP_IMPACT_NODE": "vim_frost"}, 2: {"LABEL": "VFX_FNF_BURST", "TYPE_FD": "F", "IMP_ROOT_M_NODE": "vfn_burst"},
                            3: {"LABEL": "VFX_DUR_SHIELD", "TYPE_FD": "D", "IMP_ROOT_M_NODE": "vdu_shield"}, 4: {"LABEL": "VFX_DUR_CESSATE", "TYPE_FD": "D", "IMP_ROOT_M_NODE": "vdu_over"},
                            5: {"LABEL": "VFX_BEAM_COLD", "TYPE_FD": "B", "PROGFX_DURATION": "7"}, 6: {"LABEL": "VFX_IMP_LOST", "TYPE_FD": "F", "IMP_IMPACT_NODE": "missing"}},
          "vfx_persistent": {1: {"LABEL": "PER_FROST", "MODEL01": "VPS_Frost"}}, "progfx": {7: {"PARAM1": "VDU_Beam"}}}


class On:
    """As much of a scenes.Stage as is needed"""
    pictures = SimpleNamespace(find=lambda name: name != "missing.mdl")

    def row(self, table, number):
        return TABLES[table].get(number, {})

    def creature(self, fields, name="", moves=None, start=""):
        return SimpleNamespace(thing={"model": f"creature {fields['Appearance_Type']}", "moves": moves})

    def effect(self, name, title=""):
        return SimpleNamespace(thing={"model": name, "name": title, "start": "impact"})


class Played(unittest.TestCase):
    def setUp(self):
        people = lambda who, name, hak, moves: ([SimpleNamespace(thing={"model": who, "moves": moves})], [])
        self.enterContext(mock.patch.object(spellstage, "bench", SimpleNamespace(seen_people=people)))

    def of(self, script="", **cells):
        return spellstage.played(On(), {k: v for k, v in (BALL | cells).items() if v}, [script])

    def test_the_numbers_of_a_script_are_those_of_two_tables(self):
        """A field on the ground was looked for among the lights of the other table, so any light at all came for it"""
        every = "".join(f"EffectVisualEffect({n});" for n in (1, 2, 3, 4, 6, 99)) + "EffectAreaOfEffect(1); EffectBeam(5, OBJECT_SELF, BODY_NODE_HAND);"
        self.assertEqual([(one.model, one.place, one.kind) for one in spellstage.lights(On(), [every])],
                         [("vim_frost", "Impact", "hit"), ("vfn_burst", "", "burst"), ("vdu_shield", "", "stays"), ("vps_frost", "", "field"), ("vdu_beam", "Impact", "beam")])

    def test_a_ball_flies_and_whoever_stands_there_falls(self):
        things, long, best, box = self.of(HURTS)
        caster, *foes = things[:4]
        self.assertIn("wizard", caster["model"])
        self.assertEqual([move for _, move in caster["acts"]], ["pause1", "conjure1", "castarea", "pause1"])
        self.assertTrue(all(foe["model"] == "creature 86" and foe["acts"][-1][1] == "deadbck" for foe in foes))
        lit = {thing["model"]: thing for thing in things[4:]}
        self.assertEqual(set(lit), {"vco_hand", "vpr_ball", "vim_frost", "vfn_burst", "vps_frost"})
        ball, begins = lit["vpr_ball"], caster["acts"][2][0]
        self.assertEqual(ball["flies"][0], [0, "handconjure"])
        self.assertLess(begins, ball["seen"][0])  # first the arm, then the ball, then the burst and what stays
        self.assertEqual(ball["seen"][1], lit["vfn_burst"]["seen"][0])
        self.assertLess(ball["seen"][1], lit["vps_frost"]["seen"][0])
        self.assertAlmostEqual(foes[0]["acts"][1][0], ball["seen"][1], 1)
        self.assertEqual(sum(thing["model"] == "vim_frost" for thing in things), 3)  # one on each of them
        self.assertTrue(all(seen[1] <= long for thing in things if (seen := thing.get("seen"))))
        self.assertTrue(ball["seen"][1] < best < long)
        self.assertTrue(all(box[0][k] <= thing["at"][k] <= box[1][k] for thing in things[:4] for k in (0, 1)))

    def test_what_helps_is_cast_on_a_friend_and_nobody_falls(self):
        things, *_ = self.of("EffectVisualEffect(1); EffectHeal(8);", HOSTILESETTING=None, WIZ_SORC=None, CLERIC="2", PROJMODEL=None, RANGE="T", TARGETSHAPE=None, CASTANIM="touch")
        self.assertIn("cleric", things[0]["model"])
        self.assertIn("guard", things[1]["model"])
        self.assertEqual([thing["model"] for thing in things[2:]], ["vco_hand", "vim_frost"])
        self.assertEqual(things[-1]["on"], [1, "Impact"])
        self.assertNotIn("kdbckdie", str(things))

    def test_what_is_only_for_oneself_needs_nobody_else(self):
        things, *_ = self.of("EffectVisualEffect(3); EffectVisualEffect(4);", HOSTILESETTING=None, RANGE="P", CASTANIM="self")
        self.assertEqual([thing["model"] for thing in things[1:]], ["vco_hand", "vdu_shield"])
        self.assertEqual(things[-1]["at"], things[0]["at"])

    def test_a_cone_comes_from_the_hand_and_a_beam_reaches_for_the_target(self):
        things, *_ = self.of("EffectDamage(3);", PROJMODEL=None, CASTHANDVISUAL="vca_cone", TARGETSHAPE="cone", RANGE="S")
        self.assertEqual((things[-1]["model"], things[-1]["on"], len(things)), ("vca_cone", [0, "handconjure"], 6))
        beam = self.of("EffectBeam(5, OBJECT_SELF, BODY_NODE_HAND); EffectDamage(3);", PROJMODEL=None, TARGETSHAPE=None)[0][-1]
        self.assertEqual((beam["model"], beam["on"], beam["to"]), ("vdu_beam", [0, "handconjure"], [1, "Impact"]))

    def test_a_spell_without_movements_is_not_played(self):
        self.assertIsNone(self.of(HURTS, CASTANIM=None))

    def test_what_stays_is_right_in_the_list_of_own_spells_too(self):
        """The list showed any light at all for what stays on the ground"""
        import spelllist
        on, shown = On(), []
        on.data_of = lambda name: HURTS.encode() if name == "x_ball.nss" else None
        on.together = lambda name, title, pieces, **more: shown.extend(piece.thing["model"] for piece in pieces)
        with mock.patch.object(spelllist, "own_rows", lambda find: [(9, {"ProjModel": "vpr_ball", "ImpactScript": "X_BALL"})]):
            spelllist.drawn(on, "9", "Ball")
        self.assertEqual(shown, ["vpr_ball", "vim_frost", "vfn_burst", "vps_frost"])


class Shown(unittest.TestCase):
    def test_the_scene_says_how_long_a_round_is(self):
        import scenes
        scene = {}
        with mock.patch.object(scenes.Stage, "written", lambda on, name, about: scene.update(about) or name):
            scenes.Stage.acted(SimpleNamespace(written=lambda name, about: scene.update(about) or name), "a", "A", [{"model": "x"}], 8.4, 3.2, [[0, 0, 0], [1, 1, 1]], magic=True, view=[1, 2])
        self.assertEqual((scene["round"], scene["magic"], scene["view"], scene["things"]), (8.4, 3.2, [1, 2], [{"model": "x"}]))  # the small picture is of the best moment


shelf.load()
if __name__ == "__main__":
    unittest.main()
