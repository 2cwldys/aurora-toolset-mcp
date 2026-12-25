# Update 56: Local agents use every tool, and scripts go in at once

2026-12-25 · follows [update 55](0055-watch-it-being-built.md)

## What changed

- **Local agents reach every tool that Claude has.** About 30 are always in front of a small model. The others open when your words or an answer need them.
- **Fast mode pastes a whole script at once.** 300 lines take 5 seconds, with compiling and saving. Typing them took 17. Your own clipboard isn't touched.
- **Conversations are written in one go,** with all their branches, conditions and actions, and all 19 gestures of the toolset, from a bow to a loud laugh.
- **A call means what it most likely means.** When an agent mixes up things, people and places in one call, they are sorted, and the answer says what was made of it.
- **People a little outside an area come inside,** to the nearest free spot. Before, they were left out.
- **"Royal robes" look royal,** also when you change somebody who is there already. "King Aldric the Wise" is a name, not three wishes.
- **A busy toolset is waited for,** up to 25 seconds. Before, a step gave up after 3.
- **No false alarm** after a change of only a comment in a script.
- **Words are understood without the game's files, too.** Where its tables of classes and items can't be read, people and weapons are still recognized.
- **The README is new:** a gallery of cards, flow charts that GitHub shows properly, and a section on how [engine and libraries](../README.md#-one-engine-many-libraries) belong together.

## What it does for you

A local agent needs fewer steps for the same wish, and doesn't give up because of a word in the wrong place. Long scripts no longer keep you waiting.

## Good to know

- Start a new Claude session, or reconnect the server, to get the new tools.
- If a part of a pasted script got lost, that is noticed when it is compiled, and it is typed instead. At the normal pace scripts are typed as before, so that you can watch.
- For people who work on it: `local_agent\trials.py` types the same everyday wishes into a local model and looks into the saved module for what came out right. Its results with real models are still to come.
- **Local agents** have all of it, and each patch note says from now on how they use what is new.
