<!-- study: contribute | 🌙 | Contribute with a local agent | A model on your own computer can try things again and again for nothing. What that gives to everybody | none | flow_local.svg -->
# Contribute with a local agent

A model on your own computer costs nothing per try. So it can do what is too dear for others: try the same wish again and again, at night if you like, and show where it stumbles. That helps this project as much as code.

**To be honest about it:** the [local agent](../../docs/LOCAL_AGENT.md) that comes with this project builds modules. It has no tools to change the project's own code. Code comes from you, from [Claude](with_claude.md), or from another coding agent with a model that is good enough for it.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_local_tall.svg">
  <img src="../../docs/images/flow_local.svg" alt="A local model tries the same wish again and again. Its talk shows each step. You look for the first wrong call and ask why. Often one better sentence in the answer of a tool mends it. Then it tries once more, and what helps is better for all models, small and large" width="100%">
</picture>

## What it can find out

| You want to know | You run |
|---|---|
| Can a small model use my new library? | `runtime\python.exe local_agent\trials.py lib-lanterns` |
| How does this model do with everyday wishes? | `runtime\python.exe local_agent\trials.py hall village tiefling --model qwen3.5:4b` |
| And with a hard one, with 29 to 57 demands? | `runtime\python.exe local_agent\trials.py court` |
| What is proven on this computer, and with which model? | `runtime\python.exe local_agent\trials.py proven` |

**Not tried by anybody here yet:** cards from AMD, and the large model `qwen3.8:27b`. If you have one of them, your first evening already tells us something new.

## Step by step

**1. Set it up.** `window.cmd` gets the model that fits your graphics card, after your yes. More in [The local agent](../../docs/LOCAL_AGENT.md#install).

**2. Close the game.** Both want the graphics card.

**3. Let it try.** This types everyday wishes into the agent, one after the other, each in a module of its own, and then looks into the saved module for what came out right:

```
runtime\python.exe local_agent\trials.py hall village tiefling --keep
```

`--keep` leaves the modules there, so that you can look at them. Without a name it does all everyday wishes, which takes a while.

**4. Read what happened.** Each try has a folder of its own in `aurora_mcp\agent_data\trials`. Look for the **first** wrong call. What comes after it is mostly its consequence.

**5. Ask why.** Is the model too small? Sometimes. But first look at what the tool had answered before. Did it say what comes next? Did its first sentence promise something else? Then one better sentence mends it, and Claude gains from it as well.

**6. Try it three times.** A model throws dice. One good try is luck, and one bad try is bad luck.

**7. Send it:** as an [issue](https://github.com/2cwldys/aurora-toolset-mcp/issues) with what you found, or as [a pull request](pull_requests.md) with the mend.

## What is looked for

**A report that helps** says:

- the wish, word for word
- the model with its size, such as `qwen3.5:9b`, and the graphics card with its memory
- how often you tried it, and how often it came out right
- what was missing, and what the tool had answered before that

**And it has these:**

- **Nothing private.** The talk holds your words, the names of your modules, and sometimes folders. Read it before you send it.
- **Honest numbers.** "3 of 5, in three tries" is worth more than one "5 of 5".
- **The mend is in the tool,** not in a special word for one model. Next year's model shall gain from it, too.

A new library says by itself how a local model proves that it can use it: with one or two wishes in `tries`, on its [sheet](../../docs/ENGINE.md#what-a-library-says-about-itself). The patch note tells what came of it, in its line "Local agents".

## Claude and a local model together

This costs the least, and each does what it is good at:

1. **By day** Claude writes the library, and two wishes that show it.
2. **By night** the local model tries them, over and over.
3. **In the morning** Claude reads only what went wrong, and mends the sentence that led there.

Claude's limit goes into thinking, and the trying costs you electricity. While you build a module, the two can share the work as well: say *"let the local model help"*. More in [Using it](../../docs/USING.md#claude-and-your-local-model-together).

## For agents

- Claude: ask the user before you start a trial. It needs their graphics card for minutes. Never do it beside a game, and never with two models at once.
- Read the talk, not only the count at the end. The first wrong call has the reason, and what the tool said right before it has the cure.
- Mend at the tool: its first sentence, its answer, or its line in the pitfalls. Then the same wish once more, three times, and all three numbers go into the note.
- A module that somebody built in another way can be counted as well: `runtime\python.exe local_agent\trials.py count court "C:\...\X.mod"`.
- Local agent: if a tool does something else than you expected, tell the user which one, what you called it with, and what it answered. They can pass that on, and it is worth more than ten tries around it.
