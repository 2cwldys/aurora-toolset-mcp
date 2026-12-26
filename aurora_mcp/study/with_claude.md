<!-- study: contribute | 🤝 | Contribute with Claude | You bring the idea and the eye for it, Claude writes the code, the tests and the note. How that goes well | none | flow_claude.svg -->
# Contribute with Claude

You don't have to be a programmer to give something to this project. You need an idea, an eye for what is good, and the patience to look closely. Claude can do the rest: read what is there, write the code, test it and explain it.

Most of this project was made that way. This page says what was learned while doing it.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_claude_tall.svg">
  <img src="../../docs/images/flow_claude.svg" alt="You say what you want and for whom. Claude makes a plan, and you read it first. Then Claude builds: code, test and note. You look at it, in the game, too. If it is not right yet, Claude goes on. If it is, it becomes a pull request with a picture" width="100%">
</picture>

## Who does what

| You | Claude |
|---|---|
| Know what somebody would say who builds a module | Knows the code, or reads it in a minute |
| Say yes to a plan, or no | Makes the plan, and says what it isn't sure of |
| Look at the preview and into the game: is it beautiful? | Looks at pictures, too, but your eye counts |
| Decide what goes out | Writes the note, runs the checks, and names what is red |

## Step by step

**1. Open Claude Code in the folder of your fork.** It reads `CLAUDE.md` there by itself: the rules of this project. You have no fork yet? The first step of [A pull request that gets in](pull_requests.md) makes one.

**2. Say what you want, and for whom,** as to a colleague on their first day:

> I'd like lanterns that burn from dusk till dawn. Somebody says "hang lanterns along the street", and that's all they have to do. Read docs/DEVELOPING.md and docs/ENGINE.md first. Then tell me your plan: what of it is library, what is engine, and what is there already.

**3. Read the plan before anything is written.** A question costs a minute, a wrong plan an evening:

> Is there something that nearly does this already? What will people say that you haven't thought of? What could break?

**4. Begin with the smallest thing that works.**

> One lantern, nothing else. Show it to me.

**5. Look at it yourself,** in the preview, and once in the game. Say what you see, not what to change in the code: *"It hangs in the air."* *"Far too bright for a poor street."*

**6. Let it finish the thing:**

> Now the tests, a kept result, the patch note and its page for the wiki. Run the harness. Tell me what is red, and what you haven't tried.

**7. Read what goes out:**

> Show me everything that you changed outside of your library, and why. Is anything private in it?

**8. Send it when you like it:**

> Write the pull request for somebody who builds modules. With the picture, and with what doesn't work yet.

## What is looked for

- **You have seen it work.** "Claude says that it works" isn't enough, and you can say so to Claude, too.
- **The tests can fail.** Ask: *"Take your mend out. Is the test red now?"* A test that was never red proves nothing.
- **Nothing was made softer to become green.** The checks notice tests that are gone or look at less than before.
- **Not more than you wanted.** Claude likes to tidy up along the way. That is a pull request of its own, if you want it at all.
- **It says that Claude helped.** Its commits carry a line `Co-Authored-By`. Here that is welcome.

Everything else is the same for people and agents: [what is looked for](pull_requests.md#what-is-looked-for).

## When it goes wrong

| What happens | What helps |
|---|---|
| It says "done", and you don't see it | *"Show me where. Which check confirmed it?"* |
| It goes in circles around one fault | *"Stop. What do you know, and what do you guess? How could we find out?"* |
| It changes the engine for one lantern | *"Could that be a hook?"* |
| Your change is in the files, and Claude's tools still do it the old way | The tools are those from the start of the talk. Begin a new one |
| Your limit is used up in the middle | Small steps, each with its commit. The next talk goes on where this one stopped |
| You are afraid for your own module | *"Only in aurora_demo."* The server can hold that by itself: start it with `AURORA_TRIAL` set to `zz_ aurora_demo`, and nothing else in the game's folders can be changed |

## For agents

- Read in this order: `CLAUDE.md`, `docs/DEVELOPING.md`, the pitfalls of each file that you will touch, then the library `nwnx`. It is small and whole.
- Two things look alike: the tools of the server that runs, and the code of that server in this folder. What you change in the code isn't in the tools until the server starts anew. So test with the tests, not with the tools.
- First make the fault happen. Then mend it. Then see that it is gone. Write down all three.
- Several agents at once? Each has a branch and a working copy of its own, and one of them puts everything together. Heavy work waits in the one line of `turns.py`.
- Give the user something to look at after each step, and say what it is: a draft on their computer, or something that is online. Never call something online that you haven't seen there.
- At the end say what you didn't try.
