<!-- study: system | 🩹 | A local agent that mends its own tools | A call went wrong, and the fault is in the tools: your model looks for it in a copy, mends it, and asks you before it stays | none | flow_mending.svg -->
# A local agent that mends its own tools

Sometimes you ask for the right thing, and the tool behind it is wrong. Until now somebody had to report that, and wait. Now the model on your own computer can look for the fault itself. You need no larger model for it, and nothing leaves your computer.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_mending_tall.svg">
  <img src="../../docs/images/flow_mending.svg" alt="A call went wrong and you write /mend. The program plays it again in a copy of the project, finds the place, your model writes that function anew, the tests run, and your yes makes a commit" width="100%">
</picture>

Write this to the local agent, right after something went wrong:

| Write | When |
|---|---|
| `/mend` | The last call failed, and the reason makes no sense. In the window the hint about it is a button: it puts the command into the line |
| *"Fix that in the MCP"* | The same in your own words |
| `/mend Human woman` | Nothing failed, but the answer is wrong. You asked for an old woman, and it says *Human man*. Write the words that it should have said |

It takes some minutes. You can't use the chat for other things meanwhile. Your module isn't touched, and the server goes on as it is.

## Why it is like that

A small model is good at a small, clear question and bad at a large, open one. "There is a fault somewhere in this program" is the largest question of all. So the program asks it a small one: *here is one function, here is what went in and what came out, what is wrong in it?*

Everything around that question is plain code that can't be talked into anything: what may be changed, whether it works now, and whether something else broke.

## How it works

1. **A copy.** The project is copied onto a branch of its own, and the call is played there on paper, together with the steps that came before it in your talk. Does it work there? Then nothing is changed, and you read that the fault is somewhere else.
2. **The place.** A call that breaks off names its line. A wrong answer names nothing, and hundreds of functions took part in it. The program puts those first that speak of what is missing. Beside each stands what it got, what it gave and what it set in this very call. The model picks three of them.
3. **The change.** The model reads the function and writes it anew. Of a long one it only changes some lines. After a wrong answer it reads those three one after the other, and can say that nothing is wrong in this one.
4. **The proof.** The call is played again. Then come the tests of everybody who uses that function, five files at most. Did something turn red that was green before, all of it is taken back.
5. **Once more.** It has three tries, and six if the place has to be found, too. Where nothing is wrong, or a change changed nothing, it doesn't look again.
6. **Your yes.** You see the lines that changed. If you agree, it becomes a commit on the branch. Nothing is pushed.

**What it never gets to see:** the rules about what may be touched, what has to wait for your yes, the stop key, and the tests. A model that could change these could call anything mended. A function that suddenly deletes files, starts programs or goes to the internet is refused before it ran.

**The call stays as a test.** So the same fault can't come back unseen. Its words stand in `local_agent/kept/mended.json`, and whoever gets the commit can read them.

## Add to it

Without the chat, from the folder of the project:

```
runtime\python.exe local_agent\mending.py try make_person "{'who': 'an old woman named Ada'}" --wanted "Human woman"
runtime\python.exe local_agent\mending.py mend make_person "{'who': 'an old woman named Ada'}" --wanted "Human woman" --name ada
runtime\python.exe local_agent\mending.py show ada
```

`try` only tells whether the call works. `mend` looks for the fault, `show` tells the changes once more, `take` makes the commit, and `drop` throws the copy away.

Did it mend something that others have, too? Then give it back: the branch is ready for [a pull request](pull_requests.md).

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| "This call works in the newest state of the project" | Your server is older than the project | Start the agent anew |
| "Played again in an empty module, it does say that" | The words stand somewhere else in the answer, too | Write more of the line: `/mend Ada: Human woman` |
| "I couldn't mend it" | It needs an idea, and not only a small change | The report in `local_agent\agent_data\mending` holds all that was tried. Give it to a larger model, or write us |
| "It fails in a place that a model may not change" | The fault lies in what guards you | Only a person mends that |
| It says that git is missing | The copy is made with it | Install Git, and get the project with `git clone` |

## For agents

- You are the local model: you never start this yourself. Name the fault in one sentence, and tell the user about `/mend`.
- You are Claude or another large model, and a report lies there: begin with its last part. What was tried already is not tried again.
- A mended call is a row in `local_agent/kept/mended.json`. `local_agent/test_mending.py` plays all of them.
- Never mend for the very words of one call. Ask which kind of sentence has the same fault, and say two others to see.
