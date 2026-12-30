"""Faces of our own: the words for them, and whether they are faces: lit from above, not all the same, and nobody fat who didn't ask for it. Without the game."""
import itertools
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and this library
import facewords
import growths
import heads
import visages
from visages import Face, Surface


class Words(unittest.TestCase):
    def keys(self, sentence):
        return set((facewords.heard(sentence) or ("",))[0].split())

    def test_each_is_found_by_its_words(self):
        for said, wanted in {"a guard with a gaunt face, a hooked nose and thin lips": "gaunt hookednose thinlips", "a woman with a heart-shaped face and full lips": "heart fulllips", "a square-jawed knight": "strongjaw",
                             "an old man with a wrinkled face": "old wrinkled", "an elf with high cheekbones and almond-shaped eyes": "cheekbones slantedeyes", "a man with a friendly round face": "smiling round",
                             "a dwarf with deep-set eyes, bushy brows and freckles": "deepeyes thickbrows freckles", "a guard with a face of his own": "own", "a face that nobody has ever seen": "own", "a guard with a realistic face": "realistic", "a queen with lifelike features": "realistic", "fuller lips": "fulllips"}.items():
            self.assertEqual(self.keys(said), set(wanted.split()), said)

    def test_a_mood_or_a_person_is_no_face(self):
        """Else every grim guard had a new head, and the game has fine ones"""
        for said in ("a realistic guard", "a grim guard", "a gaunt old man with glowing red eyes", "a kind innkeeper", "a warm cave with a friendly bear", "a man with a long black coat and a broad belt", "a guard with a scar across the face", "a weathered statue",
                     "blue war paint across his face", "a rugged sailor with a short beard", "a big ear of corn", "an eye patch over the right eye"):
            self.assertIsNone(facewords.heard(said), said)

    def test_every_word_is_found_by_its_own_title(self):
        for key, word in facewords.WORDS.items():
            if word.title and not key.startswith("child"):  # nobody asks for that one: growths.py gives it to children
                self.assertIn(key, self.keys(f"somebody with {word.title} and a face of their own" if word.title.split()[0] in ("a", "an") or word.title.endswith("s") or key == "stubble" else f"a {word.title} face"), word.title)

    def test_every_measure_is_there(self):
        for some in (*(word.sets for word in facewords.WORDS.values()), *facewords.PEOPLES.values()):
            self.assertLessEqual(set(some), set(Face._fields))
        self.assertLessEqual({one for some in facewords.HAIR.values() for one in some}, set(heads.TABLES["hair"]))

    def test_what_is_said_later_changes_only_that(self):
        self.assertEqual(facewords.joined("gaunt thinlips bignose", "fulllips"), ("gaunt bignose fulllips", True))
        self.assertEqual(facewords.joined("gaunt thinlips", "own"), ("gaunt thinlips", False))
        one, other = (facewords.face_of(words, "pmh0", 3) for words in ("gaunt thinlips", "gaunt fulllips"))
        self.assertEqual({name for name in Face._fields if getattr(one, name) != getattr(other, name)}, {"lips"})

    def test_each_measure_can_be_said_in_percent(self):
        for said, wanted in {"a guard with a gaunt face, jaw +70%, nose -30%": "gaunt jaw=70 nose=-30", "a nose width of 40 %, a chin of 20 percent and lips at -50%": "nostrils=40 chin=20 lips=-50",
                             "eye size 300%, freckles -20%": "eyes=120 freckles=0", "cheekbones 60%": "bones=60"}.items():
            self.assertEqual(self.keys(said), set(wanted.split()), said)
        for said in ("a shop with a 50% discount", "a sword that does 20% more damage", "he pays 30% of the nose"):
            self.assertIsNone(facewords.heard(said), said)
        self.assertEqual({*facewords.MEASURES}, {*Face._fields} - {"woman", "child"})  # nobody makes a child of a grown man
        for name, (*_, words) in facewords.MEASURES.items():  # its own words mean it and no other one
            for one in words.replace(" ?", " ").replace("?", "").split("|"):
                self.assertEqual(self.keys(f"{one} 40%"), {f"{name}=40"}, one)
        self.assertEqual(facewords.joined("gaunt jaw=70 nose=-30", "strongjaw"), ("gaunt nose=-30 strongjaw", True))
        self.assertEqual(facewords.joined("strongjaw nose=-30", "nose=10 jaw=20"), ("strongjaw nose=10 jaw=20", True))
        self.assertEqual(facewords.face_of("strongjaw jaw=20", "pmh0", 3).jaw, 0.2)
        self.assertEqual(facewords.told_of("gaunt jaw=70 nose=-30"), "a gaunt face of its own with jaw +70 % and length of the nose -30 %")

    def test_one_wish_changes_one_thing(self):
        """Chance was drawn only for what nobody had asked for, so fuller lips brought another jaw and other brows along"""
        for body, seed in itertools.product(("pmh0", "pfe0", "pmd0"), range(1, 6)):
            before = facewords.face_of("", body, seed)
            for words, those in (("fulllips", {"lips"}), ("jaw=70", {"jaw"}), ("gaunt", {"wide", "hollow", "soft"})):
                after = facewords.face_of(words, body, seed)
                self.assertLessEqual({name for name, a, b in zip(Face._fields, before, after) if a != b}, those, (words, body, seed))

    def test_the_answer_tells_it_in_words(self):
        self.assertEqual(facewords.told_of("gaunt hookednose thinlips"), "a gaunt face of its own with a hooked nose and thin lips")
        self.assertEqual(facewords.told_of(""), "a face of its own")

    def test_a_sentence_brings_it_with_hair_and_scars(self):
        found = heads.heard("a woman with a gaunt face, a big nose, a scar over the left eye and short red hair", growths.SIZES, growths.wanted_color)
        self.assertEqual({what: wish.form for what, wish in found.items() if what != "said"}, {"face": "gaunt bignose", "scar": "eye", "hair": "cropped"})  # the nose belongs to the face


class Shapes(unittest.TestCase):
    ALL = [facewords.face_of("", f"p{sex}{race}0", seed) for sex in "mf" for race in facewords.PEOPLES for seed in range(1, 13)]

    def test_a_child_has_the_face_of_a_child(self):
        """The body of a halfling came with the face of a halfling who is thirty: small eyes high up, a long nose and a hard jaw"""
        for body in ("pma0", "pfa0"):
            some = [facewords.face_of("child", body, seed) for seed in range(1, 9)]
            for n, one in enumerate(some):
                kid, grown = Surface(one), Surface(facewords.face_of("", body, n + 1))
                self.assertLess(kid.eye_at / kid.eye, 1.6, (body, n))
                self.assertGreater(kid.eye_wide, grown.eye_wide, (body, n))
                self.assertGreater(kid.nose_low, grown.nose_low, (body, n))  # a short nose
                self.assertLessEqual(max(one.bones, one.square, one.frown), 0.5, (body, n))
            for one, other in itertools.combinations(some, 2):
                self.assertGreater(sum(abs(getattr(one, name) - getattr(other, name)) for name in visages.TRAITS), 1.5, body)

    def test_a_child_looks_calm(self):
        """The brows of nearly all children went down toward the nose, and they looked cross. Those of the game's own two lie level"""
        for word, body, seed in itertools.product(facewords.CHILD_OF.values(), ("pma0", "pfa0"), range(1, 13)):
            line = [Surface(facewords.face_of(word, body, seed)).brow(n / 10) for n in range(11)]
            self.assertGreater(line[0], line[-1] + 0.004, (word, body, seed))
            self.assertLess(line[0], line[-1] + 0.03, (word, body, seed))  # nor sad
            self.assertLess(max(line) - line[0], 0.013, (word, body, seed))

    def test_a_child_of_each_people_is_a_child_of_that_people(self):
        """An elf girl and a dwarf boy had the face of a grown halfling. Now theirs are a child's, with the ears and the nose of their own"""
        def mean(word, name):
            return sum(getattr(facewords.face_of(word, "pfa0", seed), name) for seed in range(1, 13)) / 12
        for word in facewords.CHILD_OF.values():
            for seed in range(1, 9):
                one = facewords.face_of(word, "pma0", seed)
                self.assertEqual((one.child, one.age, one.stubble), (1, 0, 0), word)
                self.assertGreater(Surface(one).eye_wide, Surface(facewords.face_of("", "pma0", seed)).eye_wide, word)
                self.assertLessEqual(max(one.bones, one.square), 0.5, word)
        for word, name in (("childelf", "point"), ("childhalfelf", "point"), ("childdwarf", "wide"), ("childgnome", "nose"), ("childorc", "nostrils"), ("childhalfling", "point")):
            self.assertGreater(mean(word, name), mean("child", name) + 0.25, word)
        self.assertGreater(mean("childelf", "point"), 0.8)
        self.assertGreater(mean("childgnome big", "nose"), 0.8)
        self.assertEqual(facewords.joined("childgnome", "big")[0].split()[0], "childgnome")  # with another nose it is a child still
        for seed in range(12):
            self.assertNotIn(facewords.hair_for("pfa0", seed, "childelf"), ("long", "bob", "fringe"))  # one shall see its ears

    def test_everybody_is_somebody_else(self):
        """All had the same skull and the same eyes at first, and only the paint differed"""
        for sex, race in itertools.product("mf", facewords.PEOPLES):
            some = [facewords.face_of("", f"p{sex}{race}0", seed) for seed in range(1, 9)]
            for one, other in itertools.combinations(some, 2):
                self.assertGreater(sum(abs(getattr(one, name) - getattr(other, name)) for name in visages.TRAITS), 5, (sex, race))
        self.assertEqual(facewords.face_of("gaunt", "pmh0", 4), facewords.face_of("gaunt", "pmh0", 4))

    def test_twelve_in_a_row_are_twelve_sorts_and_nobody_has_a_twin(self):
        """Measures by chance were as far apart as these when added up, and yet looked like cousins: the strong ones didn't belong together, and the third man had the face of the third woman"""
        def nearest(face, woman):
            return max(range(len(facewords.SORTS)), key=lambda n: sum(much * getattr(face, name) for name, much in facewords.SORTS[n].items() if not woman or name not in facewords.GENTLE) / sum(much * much for much in facewords.SORTS[n].values()) ** 0.5)
        for sex in "mf":
            found = {nearest(facewords.face_of("", f"p{sex}h0", seed), sex == "f") for seed in range(1, 13)}
            self.assertGreater(len(found), 9, sex)
        for seed in range(1, 13):
            man, woman = (facewords.face_of("", body, seed) for body in ("pmh0", "pfh0"))
            alike = sum(getattr(man, name) * getattr(woman, name) > 0 for name in visages.TRAITS) / len(visages.TRAITS)
            self.assertLess(alike, 0.8, seed)

    def test_somebody_gaunt_is_no_sort_with_round_cheeks(self):
        """The type of a face was chosen by its number alone: a gaunt guard had a broad jaw and full cheeks"""
        for words, against in (("gaunt", {"wide": 0.3, "jaw": 0.35, "soft": 0.3}), ("gaunt hookednose thinlips", {"wide": 0.3, "jaw": 0.35, "soft": 0.3})):
            for body in ("pmh0", "pfh0", "pmd0"):
                taken, sorts = set(), set()
                for _ in range(12):
                    taken.add(new := facewords.number_for(words, body, taken))
                    sorts.add(id(sort := facewords.sort_of(body, new)))
                    for name, most in against.items():
                        self.assertLess(sort.get(name, 0), most, (words, body, new))
                self.assertEqual((len(taken), len(sorts)), (12, 4))  # nobody twice, and not all of them are one
        self.assertEqual([facewords.number_for("", "pmh0", set(range(1, n))) for n in range(1, 5)], [1, 2, 3, 4])

    def test_what_life_leaves_is_not_the_same_for_all(self):
        some = [facewords.face_of("", "pmh0", seed) for seed in range(1, 25)]
        for name in ("age", "stubble", "rough", "freckles"):
            self.assertTrue(0 < sum(getattr(face, name) > 0 for face in some) < 24, name)
        self.assertFalse(any(facewords.face_of("", "pfh0", seed).stubble for seed in range(1, 25)))
        self.assertTrue(all(facewords.face_of("young", "pmh0", seed).age == 0 for seed in range(1, 25)))

    def test_whoever_gains_weight_keeps_their_face(self):
        """The head of the heavy body got a face of its own, which took as long again"""
        for one, other in (("pmh0", "pmh2"), ("pfe0", "pfe2")):
            self.assertEqual(facewords.face_of("gaunt", one, 4), facewords.face_of("gaunt", other, 4))

    def test_what_was_asked_for_is_as_it_was_asked(self):
        for seed in range(1, 20):
            face = facewords.face_of("thinlips bignose", "pfd0", seed)
            self.assertEqual((face.lips, face.nose), (-1, 1))

    def test_nobody_is_fat_who_did_not_ask_for_it(self):
        """The jaw was that of the widest head of the game at first, and all of them looked fat"""
        for face in self.ALL:
            its = Surface(face)
            eyes, jaw = (max(its.place(turn, t)[0] for turn in range(60, 100, 4)) for t in (0.5, 0.05))
            self.assertLess(eyes, 0.37, face)
            self.assertLess(jaw, eyes * (1.02 if face.woman else 1.25 if face.muzzle else 1.12), face)  # an orc has a jaw

    def test_the_fast_way_to_the_skin_is_the_plain_one(self):
        turns, rows = [visages.turned((n + 0.5) / 32) for n in range(32)], [n / 40 for n in range(40)]
        for face in (visages.Face(), visages.Face(child=1.0, eyes=0.5, wide=0.4), visages.Face(woman=1.0, lips=0.5, smile=0.4, slant=0.3), visages.Face(age=0.9, hollow=0.7, brow=0.5, slope=0.6, bridge=0.8, square=0.7, muzzle=0.3)):
            surface = visages.Surface(face)
            for t, row in zip(rows, surface.skin(turns, rows)):
                for turn, dot in zip(turns, row):
                    for one, other in zip(dot, surface.place(turn, t, True)):
                        self.assertAlmostEqual(one, other, 9, (face, turn, t))

    def test_it_is_seen_from_outside(self):
        spots, laid, faces = visages.net(Surface(Face()))
        self.assertEqual(len(spots), len(laid))
        self.assertTrue(all(0 <= u <= 1 and 0 <= v <= 1 for u, v in laid))
        out = 0
        for one in faces:
            a, b, c = (spots[n] for n in one)
            u, v = [q - p for p, q in zip(a, b)], [q - p for p, q in zip(a, c)]
            normal = u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]
            out += sum(n * (p - m) for n, p, m in zip(normal, a, (0, 0, 0.5))) > 0
        self.assertGreater(out / len(faces), 0.9)
        self.assertLess(len(faces), 1700)

    def test_both_sides_are_alike(self):
        spots = visages.net(Surface(facewords.face_of("", "pmh0", 2)))[0]
        near = {tuple(round(v, 4) for v in p) for p in spots}
        self.assertTrue(all((round(-x, 4) + 0.0, y, z) in near for x, y, z in near))


class Paint(unittest.TestCase):
    def setUp(self):
        self.face = facewords.face_of("", "pmh0", 1)
        self.light = visages.painted(self.face)[0]

    def test_no_line_runs_down_the_middle_of_the_face(self):
        """At its very edge a picture shows the other edge, too: the game had a dark line from the forehead to the chin, and our own drawing had none"""
        light, _ = visages.painted(visages.Face())
        _, laid, _ = visages.net(visages.Surface(visages.Face()))
        self.assertGreater(min(u for u, _ in laid[:len(visages.ROWS)]) * visages.SIDE, 4)
        for row in light[60:200]:
            self.assertLess(max(row[:6]) - min(row[:6]), 40)

    def test_the_light_comes_from_above(self):
        """It came from below: the nose had a shining tip and everybody a dark moustache, like a doll with a lamp under its chin"""
        its = Surface(self.face)
        row = lambda z: int(visages.upward((z - 0) / 1) * visages.SIDE)
        tone = lambda z: sum(self.light[row(z)][:6]) / 6
        self.assertGreater(tone(its.nose_low + 0.035), tone(its.nose_low - 0.022) + 40)
        self.assertGreater(tone(0.8), tone(0.02) + 20)

    def test_light_and_shadow_are_as_strong_as_on_heads_of_the_game(self):
        seen = sorted(v for k in range(60, 235) for v in self.light[k][:150])
        for share, wanted in zip(visages.TONES, visages.MAN):
            self.assertLess(abs(seen[int(len(seen) * share / 100)] - wanted), 32, share)

    def test_no_line_runs_to_the_ear(self):
        """An eyebrow and a fold of the skin did, for to the side a head grows no wider, and what is told by its distance from the middle never ended"""
        for face in (facewords.face_of("heart fulllips", "pfh0", 1), facewords.face_of("cheekbones slantedeyes pointedchin", "pfe0", 1)):
            light = visages.painted(face)[0]
            for n in range(125, 150, 5):
                steps = [abs(light[k + 1][n] - light[k][n]) for k in range(60, 230)]
                self.assertLess(max(steps), 22, n)


if __name__ == "__main__":
    unittest.main()
