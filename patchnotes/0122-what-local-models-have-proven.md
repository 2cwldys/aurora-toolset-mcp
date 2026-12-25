# Update 122: What local models have proven

2026-12-25 · follows [update 121](0121-everything-says-which-library-made-it.md)

## What changed

- **A list shows what a local model has really done.** `local_agent\trials.py proven` goes through the kept talks and says for each tool and library whether a local model used it in a wish that came out right.
- **Each library can bring wishes of its own along** that show whether a local model can use it. Twelve do so already, and `shelf.py check` reminds the others.
- **Trials say yes to a preview** once for each wish, as you would.

## What it does for you

Full use by the local agent is no promise any more, but a list that can be counted. What isn't proven is what gets better next.

## Good to know

- The first count: 17 of 116 tools are proven with the 9B, from 23 wishes. That is a beginning, not a result to be proud of.
- A tool counts as proven if it worked in a wish that came out right as a whole. The checks don't look at each tool by itself.
- **Local agents** are what this is for: everything new in here can now be measured with them.

## Commits in it

- A list shows for every tool and library whether a local model has proven that it can use it
- A trial of the local agent answers a waiting preview with one yes, as a user would
- A library brings along the wishes that show whether a local model can use it
- Twelve libraries bring a wish of their own along that shows whether a local model can use them
- The list of what local models have proven counts every library that did something in a call
