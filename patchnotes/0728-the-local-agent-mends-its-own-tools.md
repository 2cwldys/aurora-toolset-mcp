# Update 728: The local agent mends its own tools

2027-01-01 · follows [update 727](0727-after-an-unpack-every-changed-file-is-named.md)

## What changed

- **`/mend` in the chat of the local agent:** a call failed, and the fault is in the tools and not in your wish. The program plays the call again in a copy of the project, shows the model the line where it broke and the values there, and lets it write that one function anew.
- **`/mend Human woman`:** nothing failed, but the answer is wrong. You asked for an old woman, and a man stands there. Write what it should have said. The program finds out which functions took part and what each of them did, and the model picks those that it wants to read.
- **Nothing happens without you:** the call is played once more, the tests of everybody who uses that function run, and you see the lines that changed. Only after your yes it becomes a commit, on a branch of its own. Nothing is pushed.
- **What guards you stays out of reach:** the rules about what may be touched, what needs your yes, and the stop key are never shown to the model. A function that suddenly deletes files, starts programs or goes to the internet is refused before it ran.
- **Each fault stays mended:** the call is kept as a test. If the model can't mend it, all that it found out lies in a report.

## What it does for you

Give your wishes to the local agent as before. If a call fails for a reason that makes no sense, write `/mend`. It takes some minutes.

## Good to know

- It needs Git, and the project as it came from `git clone`.
- A small model mends small things: a case that nobody thought of, a wrong number, a sign turned round. What needs an idea stays with a larger model or a person.
- **Local agents** `/mend`, `/mend WORDS`, or "fix that in the MCP". Without the chat: `runtime\python.exe local_agent\mending.py --help`
- **Pitfalls** [Out of forty functions a small model picked by their names, and wrong](../docs/PITFALLS.md)
- **Wiki** system: [A local agent that mends its own tools](../aurora_mcp/study/mending.md)

## Commits in it

- A local model can mend a fault of the MCP, in a copy and led by the program
- /mend in the chat: the local agent looks for the fault behind a call that failed
- The model of this computer is there for as long as a mending takes
- The model that mends is told the kind of error, its line and the values there
- A mending makes the steps before the failed call again, too
- A wrong answer is followed to the function that decides it
- A small model can give back the part that it read, with its change in it
- After a wrong answer the model reads one function after the other, and the wiki has a page about it
- Of a long function a small model names one line by its number
- A command in a hint of the window is a button, and who mends sees the values at the end of a function
