# Update 330: The painter's setup is in the local agent's folder too, and its page shows how they work together

2026-12-26 · follows [update 329](0329-the-preview-of-a-sentence-comes-two-to-three-secon.md)

## What changed

- **`local_agent` has the painter's script, too.** `install_pictures.cmd` lies beside `install.cmd` now, and on Linux `install_pictures.sh`. It is the same script as the one in `tools`, and both use the same painter, so nothing is fetched twice.
- **Your agent can start these scripts for you.** Begun by an agent, they didn't find `setup.cmd` in a freshly downloaded folder and stopped. A double click always worked. Six scripts are mended.
- **The local agent's page explains image help step by step**: what you say, what the agent does, and that nothing has to be hooked up. Every agent that talks to this server has the tool for it.

## What it does for you

You set up the local agent in one folder and find everything for it there. Claude and the local agent share one painter: whoever asks first fetches it, and the other one uses it.

## Good to know

- Tried with a real local model (qwen3.5:9b) and the real painter: "paint me first how it could look: a dwarven war hammer with glowing blue runes" brought three hammers in 80 seconds. The model looked at them, described each and asked which one it shall be.
- Not right yet: after "I take the second picture" that model began to furnish a room instead of building the hammer. The page says what to type until that is mended. With Claude all three steps work.
- **Local agents** have the tool `imagine` like everybody else. A model that sees no pictures reads in words what is on them.
- **Pitfalls** one new entry in [the list](../docs/PITFALLS.md): a script that isn't found, though it lies right there.
- **Wiki** small: [Things to fetch besides](../aurora_mcp/study/extras.md) says that the painter's script is in both folders, and [the local agent's page](../docs/LOCAL_AGENT.md) shows the three steps

## Commits in it

- The local agent's folder has the script for the painter too, and its page explains image help step by step
- The scripts find setup.cmd also when an agent begins them
