<!-- study: system | 🧭 | From a sentence to a module | The whole way of one wish, step by step, with the file that does each step | none | flow_sentence.svg -->
# From a sentence to a module

You say *"a tavern with a dwarf behind the bar"*. A little later the tavern stands in your module. This page follows the wish on its way, and names the file that does each step.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_sentence_tall.svg">
  <img src="../../docs/images/flow_sentence.svg" alt="You say one sentence, the agent calls tools, they play it through on a copy of the module in memory, the preview page shows it, make_it does it after your yes, the module is saved and checks read the saved file" width="100%">
</picture>

Is your wish many sentences long? [A long wish, made whole](long_wish.md) says how it is taken apart.

## Why it is like that

A builder can't judge a room from a list of blueprint names. So whatever is new is **shown first**, and your module is not touched until you say yes. And a click in a window can go wrong without a sound, so what was made is **read back from the saved file** before anybody calls it done.

## How it works

| Step | What happens | Where |
|:---:|---|---|
| 1 | The agent, Claude or a local model, turns your sentence into calls of tools, such as `new_area` and `make_person`. Libraries take the words that they know | `aurora_mcp/aurora_mcp.py`, `aurora_mcp/libraries` |
| 2 | The calls are played through on a stage: a copy of the module in memory. A stand-in takes the place of the toolset, so the same tools run without a click | `rehearsal.py` |
| 3 | What came out is drawn: the ground tile by tile, the models of the game turned into models for a web page | `scenes.py`, `stage.py` |
| 4 | The page opens in your browser. It can be turned, zoomed and walked through, and it has a button to say yes | `browser.py`, `previewer/` |
| 5 | After your yes, `make_it` does the same steps in earnest. Much of it goes in by the toolset's own import. Levels and hit points are set in the toolset's windows | `make_it`, `jobs.py`, `handover.py`, `driver.py` |
| 6 | The module is saved, and checks compare the saved file with what was wanted | `module_check.py` |

**One question for one wish.** What the agent adds to the same wish joins the same preview: the tavern, the dwarf and the conversation are asked about once.

**Not everything waits.** A look-up is answered at once. So is putting down up to three things whose blueprints are there already. In fast mode, or if you want no previews, nothing is asked at all, unless you have decided that [only your own click counts](control.md).

**What can't be shown is named.** Some things only the toolset's windows can do. The preview says of such a step that there is nothing to see, and that it is done after the yes.

<details><summary><b>If something fails after the yes</b></summary>

`make_it` stops and says at which step, what is made already, and how to go on. Calling it again goes on from that step. A step that fails twice is left out and told, unless it is a new area, which all the rest would need.

</details>

## Add to it

A new tool of a library gets this whole way by itself, if it says how it is shown. Start at [One engine, many libraries](engine.md) and `docs/ENGINE.md`. The rule is the same for all of them: make it the same on the stage and in earnest, and throw no dice, or what is made is not what was shown.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| "has not said yes to it" | `make_it` was called before your yes | Say yes on the page or in the chat |
| "Not used: ..." in an answer | No library knew these words | Say it another way, or ask for that part by itself |
| "The game has no pitchfork. The nearest in the palette: Trident." | Some things people often ask for are not in the game: farm tools, hats as things, silk one can see, a lion on a shield, a cat | Take the nearest one, or have it modeled. The answer names the tool for that |
| A step is left out after the yes | It failed twice in the toolset | Ask for that part again, by itself |
| It looks right on the page and different in the game | The page draws the game's models itself, and can't do all that the game does | Look in the game, and report what differs |

## For agents

- Send the whole wish on. Don't stop to ask about each step: the preview asks once.
- `make_it(number, user_said="...")` takes the user's own words. Never put your own there.
- After it: `save_module`, then `review_area` or a `verify_` tool. Report only what one of them confirmed.

```python
new_area(name="The Low Beam", tileset="City Interior 2", rooms="a taproom with a bar")
make_person(who="a dwarf woman, an innkeeper behind the bar", area="The Low Beam")
make_it(user_said="yes, make it")  # what the user really wrote
save_module()
review_area(area="The Low Beam")
```
