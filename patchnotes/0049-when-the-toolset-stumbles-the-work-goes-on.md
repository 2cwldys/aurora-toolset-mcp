# Update 49: When the toolset stumbles, the work goes on

2026-12-24 · follows [update 48](0048-caves-the-underdark-and-what-lies-behind-doors.md)

## What changed

- **"Access violation at address ..."?** You see no box to click away any more. The agent closes it, learns what it means and what helps, and goes on. It knows ten types of faults and the causes of sixteen.
- **A broken toolset is started again by itself,** with your module as it was saved last, and the step that was cut off is done once more. That takes about ten seconds.
- **It remembers:** what happened, in the middle of what, how often, and what helped. What it finds out, it writes down for the next time.
- **It looks faults up,** if you allow it: with the game's makers, in the wiki and in the players' forum. The first one is solved already: the toolset breaks if an area is closed after the start location was placed in it.
  Its makers know about that, and the agent now goes around it.
- **Go back in time:** *"Make it as it was half an hour ago."* The copy the agent works in is now backed up every five minutes of work, too, not only when it is opened.
- **A save that breaks off halfway** no longer costs anything. Each save is checked, and a broken one is replaced by the last whole one.
- **Haks are checked for what the toolset stumbles over:** wrong counts and missing models in tilesets, names that are too long in materials, walk maps that reach beyond their tile, far too many triangles.
- **Buildings in cliffs and cave walls two tiles wide:** their walk maps now end exactly at the edge of each tile. That was such a trap, found by the new check.
- **Where players begin:** *"Players start in Millbrook at the well, looking south."*
- **A new guide for the agent,** `pitfalls`, with everything known so far. In the wiki it is the page "When the toolset stumbles", with a table where you can look up your own error.

## What it does for you

The Aurora toolset is over twenty years old and trips now and then. Until now that could mean a closed program, a lost quarter of an hour, or an agent that stood still before a box. Now it costs a few seconds, and your work stays whole.

## Good to know

- Your own module was never touched by any of this, and still isn't: the agent works in the copy `NAME_agent.mod`.
- To look faults up it asks you first. A yes to free sounds is none to this. Only the fault's own message goes out, never a name from your module.
- Something on your computer is the cause, such as an overlay that draws over the toolset, or a full memory? Then it tells you. It changes nothing there.
- The license now says it plainly: this tool and its author are not associated with BioWare or Beamdog.
