# Pitfalls

One line for each fault that was mended: **what one sees** (`file.py`): why. What keeps it away.

- **Stripes and zigzags on a twisted or round piece in a picture** (`glb.py`): `draw` gives each face one light, but the game lets it run over the corners. Draw round shapes with `even=True`; `test_bending.py` looks at it.
- **"Make the dome rough by 2 cm" is refused: no material is known in it** (`sculpting/steps.py`): the pattern of the verb ended with the word "rough", so "by 2 cm" fell through to painting. `test_sculpting.py` says that sentence.
- **Feet under a body go into the ground** (`sculpting/chisel.py`): the body stood on 0, and what is put under it began below. What gets feet is lifted; `test_feet_lift_what_stands_on_them`.
- **Six lamp posts instead of one** (`sculpting/steps.py`): of a rod along spots, "6 cm thick" was read as six rods, for such a shape has no word before which the number stands. `test_a_piece_has_a_shape_a_size_a_place_and_a_material`.
- **Spikes in a row over an arch, or a gem on a round lid, hang in the air** (`sculpting/chisel.py`): they were put at the height of the box around the piece, not on its skin. They sink now until they touch, but not into what is hollow; `test_what_lies_on_a_round_thing_touches_it`.
- **A hollow vase is closed again when its top is cut off** (`sculpting/chisel.py`): filling the edge of a cut also fills the opening. Whole pieces are cut as solids; `test_what_is_cut_out_is_gone_and_leaves_no_hole_in_the_skin`.
- **Half a heart, and stars, crescents and crystals smaller than asked** (`sculpting/chisel.py`): an outline that doesn't reach all sides doesn't fill its size by itself. `test_each_shape_is_whole_and_as_large_as_asked` measures every shape in the real Blender.
- **"Add a thingy on top of the lid" adds a box called top** (`sculpting/steps.py`): the words of the place were searched for a shape, too. `test_it_goes_on_with_what_is_there_and_keeps_only_what_was_done`.
- **No wish of a library can place a new thing in a trial run: "can't be the name of a hak"** (`trials.py`): the hak was named after "lib-..." with its hyphen. All such wishes were 0 of 17 because of it. `hak_of`, looked at by `test_agent.py`.
- **A twisted round pillar looks like a plain one** (`sculpting/chisel.py`): nobody sees a smooth cylinder turn. It gets four ribs, and the answer says so; `test_a_twist_is_seen_on_what_is_round_and_a_lamp_hangs_from_the_tip`.
- **"Move the ball on top of the body" is advised again and again, and never helps** (`sculpting/chisel.py`): the body was bent away from the middle of its box. The ball goes to its highest spot now, and "at the tip of" finds the end of a bent piece. The same test.
- **A piece that was bent far is black, and one looks into it** (`sculpting/chisel.py`): Blender guesses which side is outside. A solid with a negative volume is turned around. The same test.
- **Of an X that is cut out only one line is there** (`sculpting/chisel.py`): bars that cross are no single solid, and one lay a little lower. Each is cut by itself, all equally deep; `test_what_is_cut_out_is_gone_and_leaves_no_hole_in_the_skin`.
