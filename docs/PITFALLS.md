## The local agent, places and people
- **"Servants" was asked for, and none is in the hall** (`company.py`, `wanted.py`): "serves food at the table" was heard as "at the table" only, and somebody with a name had no trade any more. Tests:
  `test_who_serves_the_table_is_at_the_table`, `test_the_program_fills_the_hall_itself`.
- **A new module can't be saved after a hak came into it** (`jobs.py`): the toolset refuses every module without an area, and a thing from a hak was imported before the first area was in. While there is none, it is
  written into the closed file. Test: class `Empty` in `test_whole.py`.
- **The same step of making is tried sixty times** (`agent.py`): what stops the same way twice ends there. Test: `test_making_that_fails_twice_ends_there`.
- **A crate lies 3.5 m under water** (`jobs.py`): the ground of a harbor is the bottom of the sea. Test: `test_a_crate_does_not_go_under_water`.
- **The picture of who comes in is black** (`viewpoint.py`, `scenes.py`): the camera stood behind the wall of the room. It is kept inside.
- **A harbor without water** (`rooms.py`): "a small harbor" meant nothing to the rooms, so three boats cut three holes into a street, and people stood where nobody can walk. Words that need water bring it. Test: `test_a_harbor_has_water`.
- **"Nothing is called Pier", or "3 fit Boat", and nobody was placed** (`jobs.py`): next to a pier is the edge of the water, and of several boats the one with the least beside it is taken, with a word about the others. Tests: `test_next_to_the_pier_is_the_edge_of_the_water`, `test_next_to_finds_the_building`.
- **"A net hanging from a post" becomes a post** (`things/maker.py`): the last shape in a sentence was taken for the thing, also behind "near", "beside" or "hanging from". Test: `test_where_a_thing_is_does_not_make_it_another_one`.
- **"No pews is there" in a chapel full of them** (`furniture.py`): when one file stands for two names, each of them has to be in `ALIKE` both ways. Test: `test_the_pews_of_a_chapel_are_its_benches`.
- **A trial says a dog is missing, and there he lies** (`trials.py`): a check read only names, and he was called Barnaby. Another one was content though nobody could walk to two people. A check looks at what a player would see. Test: `test_a_dog_with_a_name_is_a_dog`.
- **After the check the model does what an answer told it, and it is not run** (`agent.py`): one call was "enough", so nobody got a line to say. A call that an answer wrote out is run once. Test: `test_a_call_that_an_answer_wrote_out_is_never_too_much`.
- **"A dog next to the crate, a crate" places no dog, or puts him into the crate** (`meant.py`, `jobs.py`): one call was worked off line by line, and what it had placed was known by its spot only. What others stand beside comes first now. Tests: `test_what_others_stand_beside_comes_first`, `test_what_can_be_placed_is_placed_and_the_rest_is_named`.
- **A beggar calls where seagulls were wished for** (`soundbook.py`, `ambience.py`): three sounds in one sentence were looked for as one, and "calling" was all that fitted. A list is several sounds, and a gull is a seagull. Test: `test_a_list_of_sounds_is_several_sounds`.
