<!-- study: feature | 🛡️ | Stay in control | Stop it at once, tell it something, take a step back, and decide yourself what counts | resume, fast_mode, update_original, open_module, save_module, close_toolset, prefer | flow_stop.svg -->
# Stay in control

It is your module. An agent that builds in it can misunderstand you, be too quick, or do something that you never wanted. So there is always a way to stop it, a way to tell it something, and a way back.

## Say it like this

| You say or press | What happens |
|---|---|
| **Ctrl+Alt+End** | Everything stops at once, from any program, even in the middle of a step. It stays stopped |
| "Wait, the inn should be larger" | It hears that before its next step and goes on with it. Nothing has to be stopped for this |
| "Stop" in the chat | It stops after the step that it is just doing |
| "Go on" | Only now a stopped agent works again. No key does that, so it never starts by accident |
| "No, not like that. Take the last thing back" | It takes that out again |
| "Go back to how it was half an hour ago", or "at 14:30" | Its copy of your module is again as it was then. How it is now is kept, too |
| "From now on, show me everything first" | It is always asked before something new is made, see [See it first](previewer.md) |

## Stop, or only pause?

Both. **Ctrl+Alt+End stops everything that moves:** the click that is just being made, the text that is just being typed, the script that runs, and a helper that works on something beside it. After that every tool of the agent answers with the same sentence: *"The user stopped you. Wait until they tell you to go on."* It can neither click nor make anything, however much it would like to.

**Then it is your turn.** Your module lies there as it was saved last. The toolset stays open, so you can look at everything. You decide what comes next:

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_stop_tall.svg">
  <img src="../../docs/images/flow_stop.svg" alt="You press Ctrl+Alt+End and everything stops. Then you say what comes next: go on, do it another way, take the last step back, or leave it. Only a new message from you lets the agent work again" width="100%">
</picture>

## Step by step

**It does something that you didn't agree to.**

1. Press **Ctrl+Alt+End**. You hear a short tone, and the blue cursor stands still.
2. Look at what is there. The preview page and its list *Everything* show what was changed last, without asking the agent.
3. Say what was wrong, in the chat: *"I never said yes to the second floor. Take it out, and show me first from now on."*
4. The agent takes up its work with that message, and not before it.
5. Is more wrong than that? *"Go back to how it was at 14:30."* The copy is backed up at each opening, every five minutes of work, and before an area is replaced. Ten are kept: the latest lie close together, the older ones further apart.
6. Your own module never took part in any of this. It changes only when you say *"I tested it, put it into my module"*, and it is backed up before that.

**You want to tell it something while it works.** Just write it. It reads your message before its next step. If your program can't pass on messages in between, `local_agent\tell.cmd` can.

## What counts as a yes

<div align="center">
<img src="../../docs/images/oak_wish.webp" alt="The preview page of a tavern with its list of what was asked for, and at the bottom the line for changes with the buttons Send and Make it" width="100%">
</div>

- **The button *Make it* is certain.** It is pressed on your computer, and the program sees it by itself.
- **A yes in the chat** is passed on by the agent, in your own words. The program can't look into your chat, so there it has to believe the agent. If you want to be sure, press the button.
- **What needs no yes:** up to three things that the game has already ("a barrel next to the well"), settings of what is there, and repairs of what you said yes to. In fast mode nothing does, because you said that it should be quick.
- **What always needs one:** your own module, deleting and overwriting, folders outside of the game, and the internet.

## Quick, or careful?

| | Usual | "Quickly", "fast mode" |
|---|---|---|
| New things | shown first, made after your yes | made at once |
| Questions that stay open | you are asked | the agent decides, and tells you at the end |
| Ctrl+Alt+End, backups, your own module | the same | the same |
| How long it lasts | always | this one request, or three minutes without a step |

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| It built something without showing it | Fast mode was on, or `preview: off` stands in `settings.txt`, or the agent went around the tools with clicks | Stop it and say so. Delete the line in `settings.txt`. The way back is above |
| It says that you agreed, and you didn't | It took a sentence of yours for a yes | Take the step back, and use the button from now on |
| It stopped, and you never pressed the key | Another program uses the same keys, or you did it in passing | Say *"go on"* |
| "The toolset asks about recovery" after a stop | The toolset was closed halfway through something | Let the agent open the module again: it looks which of the two is whole, and tells you |
| You are not sure what it did | | Ask *"what did you change since 14:00?"*, or open *Everything*: what is new stands first |

## Small things

- Some things you only have to say once: *"never open my browser"*, *"never look on the web"*. They stand in `settings.txt` with all choices beside them, and you can change them there.
- The toolset closes together with the agent's program. It never stays behind on its own.
- The agent's own cursor is blue, and yours is never moved.

## What is still to come

Honest is better than pretty: the key is tested with a press that the program makes itself, and the tests hold what happens then. A person on a real keyboard is still missing in that proof. And two things are wanted that are not there yet: a setting in which **only the button** counts as a yes, and a stop that stays locked until you have written what was wrong.

## For agents

- **"The user stopped you" means stop.** Say in one line what is done and what isn't, and wait. No other tool, no shell and no click is a way around it.
- **Go on only after a new message of the user,** and first take up what it says:

```python
resume()
```

- **A yes is what the user wrote about this preview.** "Looks nice", said of the picture before it, is none. If in doubt, ask in one sentence. `user_said` holds their words, letter by letter.
- **They want it back?** That is one call. It only touches the copy:

```python
open_module("oak", back_to="30 minutes")      # or "14:30", or "last": how it was before you went back
```

- **They want it quick?** `fast_mode(True)` is for this one request. It ends by itself.
- **They want something always?** Keep it, so that nobody has to say it twice:

```python
prefer("preview", "browser")
```

- **Their own module** only after they have played the copy and said so:

```python
update_original("oak", user_said="I tested it, put it into my module")
```

**A local agent** has the same key, and Esc in its window. What stops one stops the other, too, if both work on the same module.
