# Pitfalls of building this MCP
What went wrong here once, why, and what keeps it away. What an agent can step into while it builds a module stands in the guide `pitfalls`.

- **Two guards of the same level and values have different feats** (`levels.py`, `jobs.py`): the toolset's Levelup Wizard chooses at random, now Power Attack and Cleave, now two epic feats. Never expect one certain list from it: all other
  fields are the same each time. People of one kind get a copy of the first one's levels, `test_the_window_gives_the_same_levels_only_once`.
- **Nobody counts as of the same kind although only the head differs** (`levels.py`): a head stands in a file twice, as `Appearance_Head` and as `xAppearance_Head`. Compare real files of the toolset before you list fields; the same test holds both.
- **A test is green alone and red after another one** (`test_*.py`): something that belongs to all, such as `world.names`, was set and never put back. Use `mock.patch.object` or `addCleanup`.
- **A file of the game holds what belongs to another one**, such as "There is no class 'fighter'. There are: Acid Fog, Aid ..." (`terrain.py`): the readers of the library `nwn` go to a place and then read, and two threads share one open file.
  All of them read in turn now, `test_two_who_read_at_once_get_what_they_asked_for`. Whoever opens game files past these readers needs a lock, too.
- **`'Module' object has no attribute 'pitfalls'`** instead of the tool's own words, only on paper and only at the second refusal in a row (`paper.py`): the help that comes when an agent is stuck asks the driver for its list of faults, and the
  driver on paper had none. What the server asks of `session` belongs into `paper.Module` as well; `test_nothing_is_made_where_the_words_are_not_clear` refuses four times.
