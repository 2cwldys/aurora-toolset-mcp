<!-- study: feature | 🛡️ | Stay in control | Stop it at once, tell it something, take a step back, and decide yourself what counts | resume, fast_mode, update_original, open_module, save_module, close_toolset, prefer | flow_stop.svg -->
# Stay in control

It is your module. An agent that builds in it can misunderstand you, be too quick, or do something that you never wanted. So there is always a way to stop it, a way to tell it something, and a way back.

## Say it like this

| You say or press | What happens |
|---|---|
| **Ctrl+Alt+End** | Everything stops at once, from any program, even in the middle of a step. It stays stopped until you have said how it goes on |
| "Wait, the inn should be larger" | It hears that before its next step and goes on with it. Nothing has to be stopped for this |
| "Stop" in the chat | It stops after the step that it is just doing |
| "Go on" | Only now a stopped agent works again. No key does that, so it never starts by accident |
| "No", "wait", "pause", or "what did you just change?" | Nothing goes on. It answers you, and stays stopped |
| "Go on, but without the barrels" | It does it your way. Your yes to what isn't made yet is over, so you are asked once more before the rest is made |
| "Go on when I say so" | It waits for that |
| "No, take that back" | The copy of your module is again as it was before the last step |
| "Only my own click counts as a yes" | From now on nothing in your module changes without a button that you press yourself |
| "Go back to how it was half an hour ago", or "at 14:30" | Its copy of your module is again as it was then. How it is now is kept, too |
| "From now on, show me everything first" | It is always asked before something new is made, see [See it first](previewer.md) |

## Stop, or only pause?

Both. **Ctrl+Alt+End stops everything that moves:** the click that is just being made, the text that is just being typed, a room that is only being planned, and a helper that works on something beside it. After that every tool of the agent gives the same answer: *"STOPPED: the user stopped you."* It can neither click nor make anything, however much it would like to.

**Then it is your turn.** On the preview page three buttons wait for you, also on a page that you open only now. Your program may show you the same question, and you can write your answer in the chat:

<img src="../../docs/images/stop_card.webp" alt="The preview page after a stop: over the tavern lies a card called Stopped. It says what was at work and what the last step was, has a line to write in, and three buttons: Go on, Take the last step back, Something else. In its corner stands Look first" width="100%">

| Button | What happens |
|---|---|
| **Go on** | It goes on at the step where it was cut off, and makes only what is missing of it. What was made before stays |
| **Take the last step back** | The copy is again exactly as it was before that step. The program does that itself, before the agent says anything. How it was until then is kept beside it. Did the step come from a preview, then it is only a preview again, and waits for your yes |
| **Something else** | What you write comes first. What is right stays |

**You want to see it before you decide?** Press **Look first**. The question waits at the top, small, and everything behind it can be turned, clicked and listed again. *Decide* brings it back, with what you have already written:

<img src="../../docs/images/stop_small.webp" alt="The same tavern after Look first: the card is only a small line at the top with the word Stopped and the button Decide. The room is bright again, and the list Everything can be opened" width="100%">

Your module lies there as it was saved last, and the toolset stays open:

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_stop_tall.svg">
  <img src="../../docs/images/flow_stop.svg" alt="You press Ctrl+Alt+End and everything stops. Then you say what comes next: go on, do it another way, take the last step back, or leave it. Only a new message from you lets the agent work again" width="100%">
</picture>

- **You changed your mind?** Press the keys once more. What you had said until then counts no longer, and it stands still again. Have you only just asked for the last step back, and want to keep it after all? Write *"no, keep it"*.
- **It was in the middle of something?** Two of three tables stand there already: the agent tells you that, and *Go on* places the third. Nothing is ever made twice because you stopped it.
- **It holds, whatever happens to the program.** Did your agent's program end, or did you close it? The next one that opens this module finds the stop, stands still, and asks you first. An agent that works on another module isn't meant, and goes on. Only after a
  whole day without an answer it is over.
- **What you see is what goes back.** Were several steps saved together, the card names them all, for they go back together. Have you done something yourself in the toolset and not saved it, the card says that, too: it would go back with them. What you have saved yourself is never taken back by it.

## Step by step

**It does something that you didn't agree to.**

1. Press **Ctrl+Alt+End**. You hear a short tone, and the blue cursor stands still.
2. Press **Look first**, and look at what is there. The preview page and its list *Everything* show what was changed last, without asking the agent.
3. Write into the card what was wrong, *"I never said yes to the second floor"*, and press **Take the last step back**. The floor is gone, and the agent hears why.
4. Have you already stopped reading along? The card waits, for an hour or until tomorrow. The agent can do nothing until then.
5. Is more wrong than the last step? *"Go back to how it was at 14:30."* The copy is backed up at each opening, every five minutes of work, and before an area is replaced. Ten are kept: the latest lie close together, the older ones further apart.
6. Your own module never took part in any of this. It changes only when you say *"I tested it, put it into my module"*, and it is backed up before that.

**You want to tell it something while it works.** Just write it. It reads your message before its next step. If your program can't pass on messages in between, `local_agent\tell.cmd` can.

## What counts as a yes

<div align="center">
<img src="../../docs/images/oak_wish.webp" alt="The preview page of a tavern with its list of what was asked for, and at the bottom the line for changes with the buttons Send and Make it" width="100%">
</div>

- **The button *Make it* is certain.** It is pressed on your computer, and the program sees it by itself. One click makes it once, and it is for what you saw: if the agent puts more into it meanwhile, you are asked again.
- **A yes in the chat** is passed on by the agent, in your own words. The program can't look into your chat, so there it has to believe the agent, with one exception: a yes that comes faster than anybody can read is refused. If that happens three times, only your click counts for this preview.
- **You want to be sure?** Say *"only my own click counts as a yes"*, or write `yes: button` into `settings.txt`. The agent can switch that on for you. It can't switch it off again: only you do, in the file. What you send with `tell.cmd` is your word, and no click.

| | Usual, `yes: chat` | `yes: button` |
|---|---|---|
| Something new | shown first; the button or your words in the chat | shown first; only the button |
| Small things, settings, repairs of what you agreed to | made at once | shown first; only the button |
| Work by hand in the toolset, scripts, haks | done at once | you are asked once for each wish, and again after a quarter of an hour. Claude's programs don't tell where a wish ends: there it is after five minutes, or after one without work |
| Fast mode | asks nothing | asks for the button all the same |
| After a stop | a button, or your words | only a button |
| Your own module, going back, closing without saving | your words | a click each time |

- **What usually needs no yes:** up to three things that the game has already ("a barrel next to the well"), settings of what is there, and repairs of what you said yes to. In fast mode nothing does, because you said that it should be quick.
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
| It says that you agreed, and you didn't | It took a sentence of yours for a yes | Stop it, take the step back, and say *"only my own click counts"* |
| *Take the last step back* isn't among the buttons | Nothing of yours was changed yet, or somebody saved the module since, such as you in the toolset | *"Go back to how it was at 14:30"* still works. It takes back everything since then, also what you did yourself, and keeps how it is now |
| You wrote "no" or asked something, and it still stands still | That is right: a "no" doesn't say how it goes on | Say *"go on"*, *"take that back"*, or what you want instead |
| "That did not work" after *Take the last step back* | The module's file was held by another program | It stays stopped. Close that program, and say it once more |
| You pressed a button, and nothing goes on | The agent had ended its turn already | Tell it in the chat: any word will do. It finds your answer there |
| It stopped, and you never pressed the key | Another program uses the same keys, or you did it in passing | Say *"go on"* |
| "That could not be kept just now. Press it once more." | Another program looked through the page's files at that very moment | Press it once more. Nothing is lost |
| "It has just become more. Look once more, and then press Make it." | A larger picture was still being drawn when you pressed, so you saw the one before it | Look at the new one, and press the button if you like it |
| Your agent says that it doesn't understand a line in `settings.txt` | A slip, such as `yes: buttons` | Put it right. Until then the strict choice counts, and your line stays as you wrote it |
| "The toolset asks about recovery" after a stop | The toolset was closed halfway through something | Let the agent open the module again: it looks which of the two is whole, and tells you |
| You are not sure what it did | | Ask *"what did you change since 14:00?"*, or open *Everything*: what is new stands first |

## Small things

- Some things you only have to say once: *"never open my browser"*, *"never look on the web"*. They stand in `settings.txt` with all choices beside them, and you can change them there.
- The toolset closes together with the agent's program. It never stays behind on its own.
- The agent's own cursor is blue, and yours is never moved.
- You have several agents open? The key stops those that work, have the toolset open, or did something in the last ten minutes. One that rests knows nothing of it, and neither does one that you open afterwards while the stopped one still runs.

## Where the limits are

Honest is better than pretty. **This holds against an agent that hurries, forgets or misunderstands you,** and those are the usual ones. An agent that means harm and has other tools besides these, such as a command line, could change your files past all of this. Give such tools only to agents that you trust. Your own module has its backups in any case.

**On your phone** there is no such button yet: write your answer in the chat there. With `yes: button` you need the page on your PC, or a program that shows you its questions.

## For agents

- **"STOPPED" means stop.** Say in one or two sentences what is done and what isn't. No other tool, no shell and no click is a way around it. Then ask them:

```python
resume()
```

- **It asks and waits by itself.** Has nobody answered, end your turn. They write to you? Pass that on, letter by letter, and never words of your own: what comes too soon is refused, the time you have to wait gets longer, and after three times only their click counts.

```python
resume(user_said="no, take that back, it is much too dark")
```

- **Read its answer.** *Go on*: where you were. *Something else*: that comes first, and an earlier yes to what isn't made yet is over, so ask again. *Taken back*: it is done already, so don't do it once more in the same way.
- **You were in the middle of a step?** The refusal says how far it came: *"Step 2 was at work, and a part of it is there already"*. Tell the user that, and never "nothing was made". After their *go on* call the same `make_it` again. `place` and scripts make only the rest by
  themselves. For any other tool you hear what is there: look at it, and do what is missing.

```python
make_it(4)      # the same preview once more: it goes on at the step where it was stopped
```

- **An answer begins with "In case your program had given up waiting"?** Then the user has said something that you never heard. It comes first.
- **"No", "wait" and a question are no answer.** You get them with the refusal. Answer in words, change nothing, and wait for how it goes on.
- **They want only their own click to count?** Keep it. From then on ask, end your turn, and call the same tool again after their next message:

```python
prefer("yes", "button")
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

**A local agent** has the same key, and Esc in its window. Its program asks *"How shall it go on?"* by itself, with two buttons and a line to write in, and it hears the answer itself: there not even a small model can answer in your place. What stops one stops the other, too, if both work on the same module.
