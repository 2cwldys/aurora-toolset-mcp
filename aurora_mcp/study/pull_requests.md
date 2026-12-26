<!-- study: contribute | 📬 | A pull request that gets in | What belongs into it, who looks at it and what they look for, and how you find out before you send it | none | flow_pull.svg -->
# A pull request that gets in

You made something good, or mended something, and others should have it, too. This page says what belongs into a pull request, what is looked at, and how you find out on your own computer before anybody else sees it.

Never done one before? That is fine. A pull request is a question: *"I changed this in my copy. Would you like to have it?"* Nothing happens until somebody says yes, and it doesn't have to be perfect at the first try.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_pull_tall.svg">
  <img src="../../docs/images/flow_pull.svg" alt="Your idea becomes a library if it is about one theme or world, or a change to the engine if it helps every library. You check it on your computer, then send a small pull request with a note. GitHub looks once more, and then it is in, for everybody" width="100%">
</picture>

## What it can be

| You have | It becomes |
|---|---|
| A theme, a world, a kind of thing: ships, lanterns, an undead court | **A library:** one folder, and nothing else is touched |
| Something that every library could use | **A change to the engine,** in a pull request of its own |
| A mend | The mend, a test that fails without it, and one line in the pitfalls |
| A better explanation, a picture, a journey, a lesson | **A page of this wiki.** No code needed |
| A sentence that came out wrong | **An [issue](https://github.com/2cwldys/aurora-toolset-mcp/issues):** what you said, word for word, what came of it, and what you had expected. That helps as much as code |

Is it something large? Ask first, in an issue: *"I'd like to make ships that one can enter. Library or engine?"* That can save you a lot of work.

## Step by step

**1. Get a copy of your own.** Press *Fork* on GitHub, and then:

```
git clone https://github.com/YOUR-NAME/aurora-toolset-mcp
cd aurora-toolset-mcp
git config core.hooksPath .githooks
git switch -c lanterns
```

The third line matters: from now on nothing leaves your computer before it was checked. Then run `setup.cmd` once.

**2. Ask what went wrong there before.** Somebody may have fallen into it already:

```
runtime\python.exe patchnotes\notes.py pitfalls aurora_mcp\jobs.py
```

**3. Make it,** by hand, [with Claude](with_claude.md) or [with a local agent](with_a_local_agent.md). Try it only in a module called `aurora_demo`, or in one that begins with `zz_`. Your real modules stay out of it.

**4. Show that it works.** Each new thing gets a test. A library also keeps one result for each of its tools, and whatever one can see gets a picture.

**5. Write the patch note.** This makes a file that says itself what goes where:

```
runtime\python.exe patchnotes\notes.py new "Lanterns that go on at dusk"
```

Write it for somebody who builds modules and doesn't know your code.

**6. Let it be checked here first:**

```
runtime\python.exe workflow_harness\harness.py check
```

These are the same checks as on GitHub. What is red says why, and what helps. The first time takes some minutes, later ones less, for only what you changed is looked at again.

**7. Send it.** Push your branch, and press *Compare & pull request* on GitHub. A form with five boxes is there already. Tick what is true. Where one isn't, write why: an honest gap is better than a wrong tick.

## What is looked for

**GitHub looks first,** by itself. The page of its run begins with the answers, in plain words:

| It asks | It is green if |
|---|---|
| Does the engine work without any library? | No file of the engine knows what a tavern or a goblin is |
| Is each library whole? | It has its tool, guide, tests and kept result, and takes nothing from others without a license |
| Does everything old come out as before? | The kept results are the same. Is one meant to be different now? `kept.py accept NAME "why"` |
| Is each old test still there? | None is gone or checks less, unless a commit message says why: `Tests: test_name is gone, because ...` |
| Is anything slower? | Nothing is, or a commit message gives the reason: `Slower: ...` |
| Is anything in it that must not be public? | No keys, no private names or folders, no files of the game |
| Is it told? | A patch note names its commits, a mend has its line in the pitfalls, and the news has its place in this wiki |

**How things stand right now** is shown by the badges at the top of the [README](../../README.md). These are live, and a click leads to their runs:

| Badge | Green means | Is it red? |
|---|---|---|
| **build** | Everything in the table above held for the last update | Open it: the page of the run begins with what went wrong, in plain words |
| **previewer** | Its servers and its page work, and a real browser has drawn a room with them | The run names the step: a file that Node.js can't read, a test, or a picture on which nothing is to be seen |
| **CodeQL** | GitHub's own scan for security faults has gone through the code | What it finds is listed under *Security*, and is mended before anything new goes in |
| **wiki** | This wiki says what the docs say | Somebody changed a page by hand. The run names the file of the project that it belongs into |

**Then people look** at what no program can see:

- **What does it do for somebody who builds a module?** That is the first sentence of a good pull request. "Adds a class for lanterns" is no answer.
- **Is it one thing?** Two good things are two pull requests. The small one is in while the large one is still being talked about.
- **Can one see it?** A picture, and for a change two of them: before and after.
- **Does it ask first?** What is new is shown before it is made. What goes online, or touches other files, needs a yes.
- **Can a small model use it?** The first sentence of a tool says what it is for, in few words, for every talk pays for it.
- **Is it honest?** "It doesn't work yet in tilesets without doors" is a good sentence. Nobody expects it to be finished. Everybody wants to know.

**A good one, as an example:**

> **Lanterns that go on at dusk**
>
> Say *"hang lanterns along the street"*, and they burn from dusk till dawn. By day they cost the game nothing.
>
> - A library, `lanterns`. Nothing else is touched.
> - Tried in `aurora_demo` with twelve lanterns: see the picture. In the game I looked at it at noon and at midnight.
> - Local agents: `qwen3.5:9b` hung them up in 3 of 3 tries, with `trials.py lib-lanterns`.
> - Not there yet: lanterns that somebody carries.

## What happens then

- **The checks begin by themselves.** If it is your first pull request, GitHub may wait until the owner lets them run.
- **Something is red?** What is wrong stands at the file, with what to do. Mend it, and push again into the same branch. Only what was red and what you touched runs again.
- **Somebody asks for a change?** That is the usual way, and not a no.
- **It is in?** Then it gets its number among the [updates](../../patchnotes/README.md) and its place in this wiki, and the history keeps your name.

## Small things

- **A mistake on a page of this wiki?** Each page is made from a file of the project. Change it there, and the wiki follows with the next update. You don't know which file? Change the page here, if GitHub lets you:
  a job compares both, says which file it belongs into, and what you wrote stays until it stands there.

## For agents

- Work in the user's fork, on a branch of its own, never on `main`. A pull request is public: push and open it only when the user has said so.
- Before the first line: `notes.py pitfalls FILE`, then [Working on it](../../docs/DEVELOPING.md), and for a library [What a library may use](../../docs/ENGINE.md).
- Tick a box only for what you have seen yourself. "40 tests ran, 6 that need the game were skipped" is right. "All tests pass" isn't, if some were skipped.
- Never go around a check: no `--no-verify`, no test made softer, no limit made higher. Is a check wrong? Then say that, in a pull request about the check.
- Before each commit look for names, paths and addresses once more: `runtime\python.exe workflow_harness\leaks.py look FILE`.
- A commit message may need one of these lines, each with a reason that somebody still understands in a year: `Tests: ...`, `Slower: ...`, `Patch-Notes: skip ...`.
- What GitHub says you read with `runtime\python.exe workflow_harness\harness.py look BRANCH`. Only what stands there as green is green.
