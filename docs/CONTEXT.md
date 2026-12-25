# Context

What everybody who works here should have in mind, person or agent: who does what, and how the parts work together. It is short on purpose. [How it works](HOW_IT_WORKS.md) goes into the
details, [Status](STATUS.md) says what is proven, and `WISHLIST.md` beside the README, if there is one, what the owner wants next.

## Who does what
| | Its part | Its limits |
|---|---|---|
| **You** | Say what you want, look at the preview, say yes | Nobody else says yes for you |
| **Claude**, or another MCP client | Plans, builds, judges, asks you | Its own usage limits |
| **The local agent** | The same alone, with a model on this computer: `window.cmd`, or `local_agent\agent.cmd` in a console | A smaller model: short texts, few tools in front of it at a time |
| **The helper** | Small jobs for Claude with that same model, while Claude goes on. And ideas, if somebody asks for them | Drafts only: no windows, no questions, no yes |
| **The engine** | The MCP server in `aurora_mcp`: drives the toolset, reads and writes the game's files, previews, backups, permissions, faults | Knows no tavern, no goblin and no robe |
| **The libraries** | One subject each in `aurora_mcp\libraries`: rooms, people, clothes, monsters, sounds .. | Use the engine, never the other way round |

Everything that is added serves Claude and local agents alike. What is not proven with a local model yet, `local_agent\trials.py proven` says.

## From a sentence to the module
1. An agent calls a tool with plain words. A library makes a plan of them, with the game's own data.
2. The engine plays that plan on a stage: a copy of the module in memory. Nothing is written.
3. The preview shows the stage in the browser. More calls join it, also those of a helper.
4. You say yes once, to all of it. Then it is made in one go, in the copy `NAME_agent.mod`. Your own module stays as it was until you want the copy in its place.
5. The toolset opens and saves it, and the saved file is read back. "Done" means that this check passed.

## What there is only one of
| | Who has it | Who waits |
|---|---|---|
| **The toolset** | The agent that opened it. Claude and the local agent each have a server of their own, but only one toolset runs on a computer | Another agent hears that it is open already. A helper needs none: it works through Claude's server |
| **The preview** | The wish that is open. All steps of it stand on one page | Two helpers never work on the same area |
| **A turn with the tools** | One call at a time, from its beginning to its end | The helper, never Claude |
| **The graphics card** | A game that runs. Beside one no model works, a helper stops at once, and the page makes no small pictures | The model, until the game is closed |
| **The local model** | It is loaded once and stays for ten minutes. If a local agent is open, the helper uses its model instead of a second one | A second helper waits for the first |
| **The processor** | Two big tasks and three small ones at a time, in one line for the whole computer: `limits.ini` | Whoever comes next |

## The helper
- **Off until you want it,** like fast mode. "Yes, let it help" holds for one talk, `prefer("helper", "on")` for always.
- **A job is a sentence, an area and nothing else.** The helper hears nothing of the talk. It may change that area only.
- **All it makes is a draft** in the open preview. Claude looks at it, sends it back once if needed, and does it itself after that.
- **What is told comes from the program, not from the model:** which steps it made, which calls failed, what was left out, and what the look over the area still finds.
- **You see how far it is** in Claude's window, under the tool that waits, and in a line of other answers now and then.
- Good for one more room of a known kind, furniture, guests, lines for the silent, names, rumors, searches and a second look. The plan, the main people and own scripts stay with Claude.

## Stays on this computer
`aurora_mcp\agent_data` holds talks, notes, faults, the store and the user's world. `permissions.txt`, `settings.txt` and `limits.local.ini` belong to the user: agents never write the first and the last. None of it is in
the repository, and nothing goes to the internet without a yes.
