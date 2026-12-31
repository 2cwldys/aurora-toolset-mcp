"""Tests of models in the files of other programs, .fbx and .obj, and of the page to paint on for a model without a layout. The models are made here, and nobody else's is in them"""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent / "libraries" / "tilesets")]
import test_harness as base  # noqa: E402,F401  (first: it keeps the tests away from the user's own files)

from PIL import Image  # noqa: E402

from nwn import gff  # noqa: E402

import foreign  # noqa: E402
import gamemodels  # noqa: E402
import gamesounds  # noqa: E402
import glb  # noqa: E402
import hakbox  # noqa: E402
import modelbox  # noqa: E402
import moving  # noqa: E402
from test_harness import HOME  # noqa: E402

THERE = bool(shutil.which("node")) and (foreign.SMAK / "core" / "fbx.mjs").is_file()
SIDES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))  # of a box, seen from outside


def box(wide, deep, high, at=(0, 0, 0)):
    """Its eight corners, with y up as these files have it, standing on the ground"""
    x, y, z = at
    return [(x + a * wide / 2, y + h * high, z + b * deep / 2) for h in (0, 1) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))]


def an_obj(folder, name="chest", picture="wood.png", laid=True):
    """A chest 1 m wide, 0.6 m deep and 0.5 m high, with a lid of plain iron. Its front, +z in the file, has a knob"""
    lines, first = [f"mtllib {name}.mtl"], 1
    for title, material, corners in (("chest", "wood", box(1, 0.6, 0.4)), ("lid", "iron", box(1, 0.6, 0.1, (0, 0.4, 0))), ("knob", "iron", box(0.1, 0.1, 0.1, (0, 0.2, 0.35)))):
        lines += [f"o {title}", *(f"v {x} {y} {z}" for x, y, z in corners)]
        if laid and title == "chest":
            lines += ["vt 0 0", "vt 1 0", "vt 1 1", "vt 0 1"]
        lines += [f"usemtl {material}", *("f " + " ".join(f"{first + n}/{k + 1}" if laid and title == "chest" else str(first + n) for k, n in enumerate(side)) for side in SIDES)]
        first += 8
    (folder / f"{name}.obj").write_text("\n".join(lines), "utf-8")
    (folder / f"{name}.mtl").write_text(f"newmtl wood\nKd 1 1 1\nmap_Kd {picture}\nnewmtl iron\nKd 0.5 0.25 0.25\n", "utf-8")
    Image.new("RGB", (64, 64), (120, 80, 40)).save(folder / "wood.png")
    return folder / f"{name}.obj"


def an_fbx(folder, name="gate", moves=True):
    """A post with a wing that hangs on it, in centimeters: 2 m high, the wing 1 m wide and 1 m to the side"""
    listed = lambda values: f"*{len(values)} {{ a: {','.join(map(str, values))} }}"
    mesh = lambda number, title, corners: f'''Geometry: {number}, "Geometry::{title}", "Mesh" {{
        Vertices: {listed([v for p in corners for v in p])}
        PolygonVertexIndex: {listed([n if k < 3 else -n - 1 for side in SIDES for k, n in enumerate(side)])}
        GeometryVersion: 124
    }}'''
    node = lambda number, title, at: f'''Model: {number}, "Model::{title}", "Mesh" {{
        Version: 232
        Properties70: {{ P: "Lcl Translation", "Lcl Translation", "", "A",{at[0]},{at[1]},{at[2]} }}
    }}'''
    curve = '''AnimationStack: 50, "AnimStack::swing", "" { }
    AnimationLayer: 51, "AnimLayer::base", "" { }
    AnimationCurveNode: 52, "AnimCurveNode::R", "" { Properties70: { P: "d|Y", "Number", "", "A",0 } }
    AnimationCurve: 53, "AnimCurve::", "" { KeyTime: *2 { a: 0,46186158000 } KeyValueFloat: *2 { a: 0,90 } }''' if moves else ""
    links = [("OO", 2, 0), ("OO", 1, 2), ("OO", 4, 2), ("OO", 3, 4), ("OO", 5, 2), ("OO", 5, 4)] + [("OO", 51, 50), ("OO", 52, 51), ("OP", 52, 4, "Lcl Rotation"), ("OP", 53, 52, "d|Y")] * moves
    text = f'''; FBX 7.4.0 project file
FBXHeaderExtension:  {{
    FBXHeaderVersion: 1003
    FBXVersion: 7400
}}
GlobalSettings:  {{
    Version: 1000
    Properties70:  {{
        P: "UpAxis", "int", "Integer", "",1
        P: "UpAxisSign", "int", "Integer", "",1
        P: "FrontAxis", "int", "Integer", "",2
        P: "FrontAxisSign", "int", "Integer", "",1
        P: "CoordAxis", "int", "Integer", "",0
        P: "CoordAxisSign", "int", "Integer", "",1
        P: "UnitScaleFactor", "double", "Number", "",1
    }}
}}
Objects:  {{
    {mesh(1, "post", box(20, 20, 200))}
    {node(2, "post", (0, 0, 0))}
    {mesh(3, "wing", box(100, 10, 150, (50, 0, 0)))}
    {node(4, "wing", (100, 20, 0))}
    Material: 5, "Material::oak", "" {{ Properties70: {{ P: "DiffuseColor", "Color", "", "A",0.5,0.25,0.125 }} }}
    {curve}
}}
Connections:  {{
    {chr(10).join("C: " + ",".join(json.dumps(v) for v in link) for link in links)}
}}
'''
    (folder / f"{name}.fbx").write_text(text, "utf-8")
    return folder / f"{name}.fbx"


class Folder(unittest.TestCase):
    def setUp(self):
        self.folder = HOME / "foreign" / self.id().split(".")[-1]
        shutil.rmtree(self.folder, ignore_errors=True)
        self.folder.mkdir(parents=True)
        self.enterContext(mock.patch.dict(foreign.done, clear=True))
        self.enterContext(mock.patch.object(foreign.bench, "data", self.folder / "data"))


@unittest.skipUnless(THERE, "SMAK or Node.js isn't here: git submodule update --init --depth 1 submodules/smak")
class Read(Folder):
    def test_an_obj_stands_as_it_was_modeled(self):
        """Its front looks to -y as in Blender, its faces look outward, and it brings its picture and its colors"""
        parts = glb.read(an_obj(self.folder))
        self.assertEqual(sorted({part.name for part in parts}), ["chest", "knob", "lid"])
        low, high = glb.box(parts)
        for got, want in zip((*low, *high), (-0.5, -0.4, 0, 0.5, 0.3, 0.5)):
            self.assertAlmostEqual(got, want, 4)
        by_name = {part.name: part for part in parts}
        self.assertAlmostEqual(glb.box([by_name["knob"]])[0][1], -0.4, 4)
        self.assertEqual(by_name["chest"].material.image().getpixel((3, 3))[:3], (120, 80, 40))
        self.assertEqual((by_name["chest"].bare, by_name["lid"].bare), (False, True))
        for seen, wanted in zip(by_name["lid"].material.image().getpixel((0, 0)), (128, 64, 64)):
            self.assertAlmostEqual(seen, wanted, delta=2)
        self.assertGreater(volume(parts), 0.2)

    def test_an_fbx_keeps_what_hangs_on_what(self):
        """Centimeters become meters. The wing hangs on the post and turns around its own hinge"""
        file = an_fbx(self.folder)
        parts, nodes = glb.read(file), glb.nodes(file)
        low, high = glb.box(parts)
        for got, want in zip((*low, *high), (-0.1, -0.1, 0, 2, 0.1, 2)):
            self.assertAlmostEqual(got, want, 4)
        self.assertEqual((nodes["wing"].above, [round(v, 4) for v in nodes["wing"].spot]), ("post", [1, 0, 0.2]))
        self.assertGreater(volume(parts), 0.2)
        self.assertEqual(sorted(moving.movers(file, {"open": {"parts": {"wing": [0, 0, 90]}}})), ["wing"])

    def test_what_is_left_out_is_said(self):
        said = " ".join(foreign.told(an_fbx(self.folder)))
        self.assertRegex(said, r"Read from FBX by SMAK: 2 objects, 1 material; one unit is 0\.01 m")
        self.assertRegex(said, r"LEFT OUT: its 1 movement \(swing\)")
        self.assertNotIn("LEFT OUT", " ".join(foreign.told(an_fbx(self.folder, "still", moves=False))))
        said = " ".join(foreign.told(an_obj(self.folder, picture="C:/somewhere/gone.png")))
        self.assertRegex(said, r"LOOK: the material 'wood' names gone\.png, which isn't here, and got wood\.png, which lies with the model")

    def test_what_smak_passes_over_in_silence_is_said_too(self):
        file = an_obj(self.folder)
        self.assertEqual(foreign.passed_over(file), [])
        file.write_text("\n".join(f"{line} 1 0 0.5" if line.startswith("v ") else line for line in file.read_text("utf-8").splitlines()), "utf-8")
        self.assertIn("LEFT OUT: the colors painted on its corners.", " ".join(foreign.told(file)))
        gate = an_fbx(self.folder, moves=False)
        gate.write_text(gate.read_text("utf-8").replace("        GeometryVersion: 124", "        GeometryVersion: 124\n        LayerElementColor: 0 { Version: 101 }", 1), "utf-8")
        self.assertIn("LEFT OUT: the colors painted on its corners.", " ".join(foreign.told(gate)))

    def test_a_picture_that_is_not_there_is_named(self):
        file = an_obj(self.folder, picture="gone.png")
        (self.folder / "wood.png").unlink()
        self.assertRegex(" ".join(foreign.told(file)), r"LOOK: the picture gone\.png of the material 'wood' isn't here")
        (self.folder / "textures").mkdir()
        Image.new("RGB", (32, 32), (10, 200, 10)).save(self.folder / "textures" / "gone.tga")
        self.assertNotIn("isn't here", " ".join(foreign.told(file)))  # it came later, and is found
        self.assertEqual(next(part for part in glb.read(file) if part.name == "chest").material.image().getpixel((3, 3))[:3], (10, 200, 10))

    def test_the_tools_take_it(self):
        parts, said = modelbox.pieces_of(an_obj(self.folder))
        self.assertIn("Read from OBJ by SMAK", said[0])
        self.assertGreater(sum(len(part.faces) for part in parts), 30)
        path, said, page = modelbox.repaired(an_fbx(self.folder), self.folder / "out")
        self.assertTrue(any("LEFT OUT" in line for line in said))
        self.assertTrue(any("gate_layout.png" in line for line in said))

    def test_a_whole_placeable_with_a_wing_that_opens(self):
        """The movement by numbers finds the object of the .fbx, and turns it around its hinge"""
        old = base.template("UTP ", LocName="x", Appearance=gff.Dword(3), Static=gff.Byte(1), Useable=gff.Byte(0), HasInventory=gff.Byte(0), PortraitId=gff.Word(5),
                            AnimationState=gff.Byte(0), OnUsed=gff.ResRef(""), Plot=gff.Byte(0))
        table = hakbox.Table(b"2DA V2.0\n\n Label StrRef ModelName Static SoundAppType\n0 Chest 5645 PLC_A01 0 1\n")
        with mock.patch.object(modelbox, "original_blueprint", lambda file: old), mock.patch.object(gamesounds, "data_of", lambda name, haks=(): None):
            files, said, _, film = modelbox.placeable("my_gate", "My Gate", an_fbx(self.folder), use="usable", table=table, wanted={"open": {"seconds": 1, "parts": {"wing": [0, 0, 90]}}},
                                                      tables=lambda name: hakbox.Table(b"2DA V2.0\n\n Label ArmorType Opened Closed Destroyed Used Locked\n0 chest_large wood op cl br **** lk\n"))
        nodes = moving.checked(files["my_gate.mdl"].decode(), "my_gate")
        self.assertIn("LEFT OUT: its 1 movement (swing)", " ".join(said))
        self.assertTrue(nodes and film)
        self.assertRegex(files["my_gate.mdl"].decode(), r"(?s)newanim .*wing")

    def test_a_whole_item(self):
        """A sword of an .obj lies in the hand as one of a .glb does: 0.9 m of blade along y"""
        file = self.folder / "stick.obj"
        file.write_text("\n".join(["usemtl iron", *(f"v {x} {y} {z}" for x, y, z in box(0.06, 0.02, 1, (0, -0.1, 0))), *("f " + " ".join(str(n + 1) for n in side) for side in SIDES)]), "utf-8")
        table = hakbox.Table(b"2DA V2.0\n\n Name label InvSlotWidth InvSlotHeight ModelType ItemClass MinRange MaxRange\n0 1 longsword 1 4 2 WSwLs 10 100\n")
        plain = base.template("UTI ", LocalizedName="x", BaseItem=gff.Int(0), Cost=gff.Dword(30), ModelPart1=gff.Byte(1), PropertiesList=gff.List([]))
        modelbox.plain_items.cache_clear()
        self.addCleanup(modelbox.plain_items.cache_clear)
        with mock.patch.object(modelbox, "game", lambda: {"wswls_b_011.mdl": b"", "nw_b.uti": plain}), mock.patch.object(modelbox, "original_blueprint", lambda name: plain):
            files, said, _, _ = modelbox.item("stick", "Big Stick", file, "Longsword", "sticks", table=table)
        self.assertIn("Read from OBJ by SMAK", " ".join(said))
        self.assertTrue([name for name in files if name.startswith("iw")])
        long = [p[1] for _, face in gamemodels.meshes(files["wswls_m_021.mdl"]) for p, _ in face]
        self.assertAlmostEqual(min(long), -0.1, 2)
        self.assertAlmostEqual(max(long), 0.9, 2)

    def test_a_named_picture_is_laid_on_a_model_without_a_layout(self):
        """The repair lays a picture that repeats, so it has to get there"""
        file, grain = an_obj(self.folder, laid=False), Image.new("RGB", (64, 64))
        grain.putdata([(90 + 7 * (x * 5 % 8), 60 + 5 * (x * 5 % 8), 30 + (x * 3 + y) % 9) for y in range(64) for x in range(64)])
        grain.save(self.folder / "wood.png")
        parts, said = modelbox.pieces_of(file)
        self.assertGreater(len({spot for part in parts if part.name == "chest" for spot in part.laid}), 3)
        self.assertIn("repair_model writes a page", " ".join(said))  # for the lid of plain iron

    def test_a_broken_file_says_why(self):
        (self.folder / "bad.fbx").write_bytes(b"Kaydara FBX Binary  \0\x1a\0" + (7400).to_bytes(4, "little") + b"\x40\0\0\0\1\0\0\0")
        (self.folder / "none.obj").write_text("v 0 0 0\n", "utf-8")
        for name, why in (("bad.fbx", "cut short"), ("none.obj", "no faces")):
            with self.assertRaisesRegex(ValueError, f"{name}: .*{why}"):
                glb.read(self.folder / name)

    def test_a_page_to_paint_on_comes_back(self):
        """Each face has its own place, the same each time. What is painted there is on the model when it is read again"""
        file = an_obj(self.folder, laid=False)
        (self.folder / "wood.png").unlink()
        page, said = foreign.drawn(file, glb.read(file), self.folder / "out")
        self.assertIn("chest_layout.png", said[0])
        picture = Image.open(page).convert("RGB")
        self.assertEqual(picture.size, (foreign.PAGE, foreign.PAGE))
        self.assertGreater(len(picture.getcolors(1 << 20)), 3)
        self.assertEqual(foreign.painted(file, glb.read(file)), [])  # nobody has painted it yet
        self.assertIn("repair_model writes a page", " ".join(modelbox.pieces_of(file)[1]))
        Image.new("RGB", picture.size, (200, 30, 30)).save(self.folder / "chest_layout.png")
        parts, said = modelbox.pieces_of(file)
        self.assertTrue(any("it wears chest_layout.png" in line for line in said))
        self.assertNotIn("repair_model writes a page", " ".join(said))  # it has one now
        self.assertEqual({part.material.image().getpixel((9, 9))[:3] for part in parts}, {(200, 30, 30)})
        path, said, _ = modelbox.repaired(file, self.folder / "out")  # the repaired file wears it as well, and needs no page any more
        self.assertFalse(any("A page to paint on" in line for line in said))
        self.assertEqual({(part.bare, part.material.image().getpixel((9, 9))[:3]) for part in glb.read(path)}, {(False, (200, 30, 30))})

    def test_a_thin_coin_is_laid_out_too(self):
        """2 cm wide and half a millimeter thick: its edge has a place as well"""
        file = self.folder / "coin.obj"
        file.write_text("\n".join([*(f"v {x} {y} {z}" for x, y, z in box(0.02, 0.02, 0.0005)), *("f " + " ".join(str(n + 1) for n in side) for side in SIDES)]), "utf-8")
        part, = foreign.laid_out(glb.read(file))
        size = lambda face: abs((lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]))(*(part.laid[n] for n in face)))
        self.assertEqual(len(part.faces), 12)
        self.assertGreater(min(map(size, part.faces)), 0)
        self.assertIn("neither its unit nor what is up", " ".join(foreign.told(file)))

    def test_no_two_faces_share_a_place(self):
        parts = foreign.laid_out(glb.read(an_obj(self.folder, laid=False)))
        middles = [tuple(round(sum(part.laid[n][i] for n in face) / 3, 3) for i in (0, 1)) for part in parts for face in part.faces]
        self.assertEqual(len(set(middles)), len(middles))
        self.assertTrue(all(0 <= v <= 1 for part in parts for row in part.laid for v in row))


@unittest.skipUnless(THERE, "SMAK or Node.js isn't here: git submodule update --init --depth 1 submodules/smak")
class Tileset(Folder):
    def test_the_tile_maker_gets_a_glb(self):
        """Also with repair off, and if the design calls it by its own name. What was left out is said"""
        import tilesets
        got = {}

        def run(command, *args):
            if command == "save":
                wish = json.loads(Path(args[0]).read_text("utf-8"))
                got.update(wish, parts={name: glb.read(source) for name, source in wish["files"].items()})
                return json.dumps({"prefix": "ztf77", "id": "ztf77_x", "hak": "x"})
            return "ok"
        design = {"name": "X", "interior": False, "features": [{"name": "Gate", "parts": [{"shape": "model", "file": "art/gate.fbx"}, {"shape": "model", "file": "art/chest.glb"}]}]}
        files = {"art/gate.fbx": str(an_fbx(self.folder)), "art/chest.glb": str(an_obj(self.folder))}
        with mock.patch.object(tilesets, "run", run), mock.patch.object(tilesets, "node_there", lambda: "node.exe"):
            for repair in (True, False):
                said = tilesets.make(design, files, repair)[2]
                self.assertEqual([part["file"] for part in got["design"]["features"][0]["parts"]], ["art/gate.glb", "art/chest.glb"])
                self.assertEqual(sorted(got["parts"]), ["art/chest.glb", "art/gate.glb"])
                self.assertTrue(all(Path(source).suffix == ".glb" for source in got["files"].values()))
                self.assertIn("art/gate.glb: LEFT OUT: its 1 movement (swing)", said)
        self.assertEqual(design["features"][0]["parts"][0]["file"], "art/gate.fbx")  # theirs stays as it is

    def test_two_houses_stay_two(self):
        import tilesets
        design, files = tilesets.as_glb({"a": ["art/h.fbx", "art/h.glb", "h"]}, {"art/h.fbx": "x.fbx", "art/h.glb": "y.glb"})
        self.assertEqual((design, files), ({"a": ["art/h2.glb", "art/h.glb", "h"]}, {"art/h2.glb": "x.fbx", "art/h.glb": "y.glb"}))


class Without(Folder):
    """Nobody has to have SMAK, or Node.js"""
    def test_what_is_missing_is_named(self):
        file = an_obj(self.folder)
        with mock.patch.object(foreign, "SMAK", self.folder / "nothing"), mock.patch.object(foreign.shutil, "which", return_value="node"), self.assertRaisesRegex(ValueError, "chest.obj: .*git submodule update --init --depth 1 submodules/smak"):
            glb.read(file)
        with mock.patch.object(foreign.shutil, "which", return_value=None), self.assertRaisesRegex(ValueError, "needs Node.js"):
            glb.read(file)

    def test_a_glb_needs_neither(self):
        path = self.folder / "plain.glb"
        glb.write(path, [glb.Part(glb.Material("red", (1, 0, 0, 1), None, False), [(0, 0, 0), (1, 0, 0), (0, 0, 1)], [(0, -1, 0)] * 3, [(0, 0)] * 3, [(0, 1, 2)], "leaf")])
        with mock.patch.object(foreign, "asked", side_effect=AssertionError):
            self.assertEqual((len(glb.read(path)), foreign.told(path)), (1, []))
            self.assertEqual((foreign.told(parts := glb.read(path)), foreign.painted(parts, parts)), ([], []))  # what was read already

    def test_which_picture_is_meant(self):
        there = [Path(name) for name in ("oak_normal.png", "oak_color.png", "iron.png")]
        find = lambda name, picture=None, some=there, alone=False: getattr(foreign.picture_for({"name": name, "picture": picture}, some, alone)[0], "name", None)
        self.assertEqual([find("oak"), find("x", "D:\\art\\Iron.tga"), find("stone", "gone.png")], ["oak_color.png", "iron.png", None])
        self.assertEqual([find("stone", "gone.png", there[:2]), find("stone", None, there[:2], True), find("stone", None, there[:2])], ["oak_color.png", "oak_color.png", None])  # the last is just a color

    def test_a_model_asks_for_no_folder_of_the_user(self):
        """It may name any file. Only what lies with it, and where the agent may go already, is looked at"""
        file = an_obj(self.folder)
        file.write_text("mtllib ../secret.mtl\n" + file.read_text("utf-8"), "utf-8")
        (self.folder.parent / "secret.mtl").write_text("newmtl wood\n", "utf-8")
        found, lost = foreign.libraries(file)
        self.assertEqual(([one.name for one in found], lost), (["chest.mtl"], ["../secret.mtl"]))
        with mock.patch.object(foreign.allowed, "may", lambda path, write=False: False):
            self.assertEqual(foreign.beside(file), [])


class Source(unittest.TestCase):
    def test_smak_is_linked_and_not_copied(self):
        """At a fixed state, so an answer today is one tomorrow. A copy without git has only the words"""
        git = shutil.which("git")
        if not git or not (foreign.allowed.HOME / ".git").exists():
            self.skipTest("needs git, and a clone")
        said = subprocess.run([git, "ls-files", "-s", "submodules/smak"], cwd=foreign.allowed.HOME, capture_output=True, text=True).stdout.split()
        self.assertEqual(said[:2], ["160000", "62edf013bf55f31b8197046aee6f7bfc87485835"])


def volume(parts):
    """Above 0 if the faces look outward"""
    out = 0.0
    for part in parts:
        for face in part.faces:
            (a, b, c), (d, e, f), (g, h, i) = (part.spots[n] for n in face)
            out += (a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)) / 6
    return out


if __name__ == "__main__":
    unittest.main()
