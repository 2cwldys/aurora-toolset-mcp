<!-- study: system | 📜 | Notes, updates and this wiki | How one change becomes a patch note, a pitfall and a page of the wiki | none | flow_news.svg -->
# Notes, updates and this wiki

Every change leaves three traces: what is new, what must not happen again, and how to use it. None of them is written twice.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_news_tall.svg">
  <img src="../../docs/images/flow_news.svg" alt="A change gets a numbered patch note, a pitfall if something was mended, and its study page. make_wiki.py builds the wiki from all of them" width="100%">
</picture>

## Why it is like that

A wiki that is written by hand falls behind the code. This one is made from files that lie in the project and change in the same commit as the code, and tests read them.

## How it works

**A patch note** is one numbered file in `patchnotes/`, and names the one before it and its own commits. It says what changed, what it does for you, and under "Good to know":

| Line | What it says |
|---|---|
| **Local agents** | How they use what is new |
| **Pitfalls** | Which mended fault is written down now, or "none" and why |
| **Wiki** | What sort of thing it is (small, feature, system, journey, contribute, lesson) and which page explains it |

A check holds the notes against git's history: each commit that changes code is in exactly one note, and the page that a note names was changed in that same update.

**A pitfall** is written where somebody will look for it:

| Who steps into it | Where it stands |
|---|---|
| Who changes the tool | `docs/PITFALLS.md` |
| An agent that builds | the guide `pitfalls` |
| The toolset itself | `aurora_mcp/pitfalls.py` |
| A red workflow | `workflow_harness/causes.py` |

**The wiki** is built by `docs/make_wiki.py` from the docs, the guides, these study pages and the patch notes. The harness publishes it once main is green. After a merge with the button on GitHub, where nobody's harness runs, a job there does it: `The wiki follows main`. What somebody changed by hand on the wiki is not lost: it goes into the new pages until it stands in the docs.

**A study page** is also a lesson for an agent: `guide("study")` hands it out without the pictures. The calls in it are checked against the tools, and lessons are played with the installed game.

## Add to it

```
runtime\python.exe patchnotes\notes.py new "Short title"
runtime\python.exe patchnotes\notes.py check
runtime\python.exe aurora_mcp\study.py
runtime\python.exe docs\make_wiki.py --check
```

A new page begins with one line that says its kind, icon, title, what it is about, which tools and guides it covers, and its picture. `aurora_mcp/study.py` says which headings each kind needs.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| "changed code has its note" is red | A commit is in no note | Add it to one, or say why in its message: `Patch-Notes: skip <reason>` |
| The wiki job is red | A page of the wiki was changed by hand | The page of the run shows the difference and the file it belongs into |
| `study.py` names a page | A heading or picture of its kind is missing | It says which one |
| A call on a page is refused | The tool was changed since | Correct the call, and check what the page says about it |

## For agents

- After a mend: the pitfall comes in the same commit.
- Write the page from what you saw, not from what the code is meant to do.

```python
guide(topic="study")
```
