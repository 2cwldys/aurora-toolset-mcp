<!-- study: system | 💡 | It learns from what goes wrong | A refused call, a fault box of the toolset, a note you made: each is kept, and every agent hears of it when it comes again | pitfalls, save_note, read_fields | flow_slips.svg -->
# It learns from what goes wrong

People don't expect this of such a tool: a mistake made once is not made blindly again. What went wrong is written down on your computer, and whoever calls the tools, Claude or a local model, hears it when it happens again.

## Why it is like that

A small model forgets everything after a talk, a large one does too. So the memory must not live in the model. It lives in the tools, and it comes up at the moment when it helps.

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="../../docs/images/flow_slips_tall.svg">
<img src="../../docs/images/flow_slips.svg" alt="A refused call, then one that works, is noted without your names, and the next time the answer says what helped" width="100%">
</picture>
</div>

## How it works

**A call that is refused.** Here an agent wrote `Gren` for an area called `Green`, then put it right. When the same went wrong again, the answer ended like this:

> (This went wrong 1 time before on this computer. What helped then: another value for area.)

and `guide("pitfalls")` began with it:

```text
- place: No area is called *. There are: Green (green). If it shall be a new one: new_area(name=*). 2 times. What helped: another value for area.
```

Your names became `*`: of the call that worked only the names of its arguments are kept. What you refused, or stopped, is not noted. An entry goes when the part of the program that refused has been changed, or after 90 days without coming back. A local agent asks before a wish for the slips of the tools it has in front.

A name that was mixed up in a list the same way three times, such as `value` for `what`, is taken as meant, and the answer says so.

**A fault box of the toolset.** It is old and has faults of its own. The box is closed and sorted by its kind, and what helped is kept. What you find out goes back with it:

```python
save_note("fault 004F0685: it came after an import into the only open area")
guide("fault 004F0685")
```

From then on it is told with the box. Looking a fault up in the public lists of the game's makers and players needs your yes, and what stands there is a hint, never an order.

**What it is sure of is checked.** `read_fields("module.ifo")` reads what was saved, not what the screen shows. A step counts only when a check says so.

## Add to it

- `save_note("...")` keeps one short, lasting fact about how the toolset behaves.
- People who work on the program itself write each mend into `docs/PITFALLS.md`, in the same commit. An agent that asks about the program finds it with `look_up`.

## When it goes wrong

- **A way around that is out of date.** It goes by itself when the function changes. A note of yours is plain text in your own files: take it out.
- **An agent ignores the hint.** It is only a sentence. Say: "look in the pitfalls first".

## For agents

- `guide("pitfalls")` when something fails twice. `guide("fault")` tells of the last box.
- Never make the same call a third time. Do it another way, or tell the user what stands in the way.
- Don't report something as done because a tool went through: a check or `read_fields` must show it.
