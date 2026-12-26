<!-- study: system | 🌙 | Inside the local agent | Which tools a small model gets, how its slips are mended, and how the talk stays small | none | flow_small.svg -->
# Inside the local agent

The local agent is a program that lets a model on your own computer use the same server as Claude. A small model is easily lost among many tools, so the program does much of the thinking around it.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_small_tall.svg">
  <img src="../../docs/images/flow_small.svg" alt="Your words open the tools that they speak of, the model on your computer calls one, a call with a slip is read anyway, the server does it, and the program asks you and checks what is missing" width="100%">
</picture>

## Why it is like that

A small model chooses well among a few tools and badly among a hundred, and each description takes room that the talk needs. It also repeats a mistake that it is sure of. So what can be decided by plain code is not left to it.

## How it works

**Few tools in front.** A few strong ones are always there, such as `new_area`, `furnish`, `make_person`, `place` and `save_module`. All others wait in groups. A group opens when your words speak of it, when a guide or an answer names one of its tools, when the model just calls one, or when it asks with `more_tools`. Only two groups are open at once. Those that are always there are at most 31, and one group is cut to what a small model can still read.

**A new library needs nothing here.** It brings its own sheet along with its tools: what it is for, which words call for it, and what a wish may ask of it.

**Slips are read, not punished.**

| The slip | What happens |
|---|---|
| A call written as words, with a tag half wrong | `calls.py` reads it from the model's own words |
| A list in quotation marks | It is turned back into a list |
| A tool name that doesn't exist | The model is told the nearest names |
| Nothing that can be read | It is asked again, with a little more freedom each time |

**Your yes is yours.** What was shown is made only after you typed a yes or pressed it when the program asks. The model can't put words into your mouth. It can't take over your mouse either: that option is not shown to it.

**It checks what is missing.** When the model says that it is done, the program compares your wishes with the calls that ran, and asks for what has none.

**The talk stays small.** Only the newest picture is kept, old answers are cut short, and when the talk grows long its older half becomes a short summary. The model runs in a copy of Ollama in the project's own folder, which only this computer can reach and which uses at most half of the processor.

## Add to it

A new tool of a library goes where its sheet says. A new tool of the server itself goes into `ALWAYS` or a group in `local_agent/toolbox.py`, or a test fails. What models have shown that they can use is counted from kept talks:

```
runtime\python.exe local_agent\trials.py proven
```

A tool is "proven" when a local model called it, it worked, and all checks of that wish were right. That is no promise about all that the tool can do.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| It does only a part of a long wish | A small model loses a thread | Ask for the missing part by itself |
| "a call in its words that can't be read" | The model slipped badly | It is asked again. If it goes on, say the wish more simply |
| It takes long to begin | The model is being loaded and reads its rules | Wait for the first answer |
| It does not use a library of yours | The words of its sheet don't match yours | Say the word that the library is named for |

## For agents

- You are Claude and lend the local model for a job? That is the library `helper`: ask the user first, and look at all that it makes.
- Writing a tool: put into its answer what the next call needs. A small model reads the answer, not the code.
- One better sentence in an answer mends more than a longer description of a tool.
