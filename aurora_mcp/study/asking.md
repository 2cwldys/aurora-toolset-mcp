<!-- study: system | 🙋 | Ask it anything | Stuck, or not sure how? One question in your own words, with slips and all, goes through everything that is known here, and the few lines that matter come back | look_up | flow_ask.svg -->
# Ask it anything

You don't have to know how something is called here. Ask as you would ask a friend, and say it wrong if you like: *"make a tavren with a barkeep"*, *"nobody can open the chest"*, *"npc wont talk"*. Your agent looks through all guides, all pages of this wiki, its tools, the functions of the script language, the game's tables, its own notes and yours. That takes about a hundredth of a second.

## Why it is like that

There are some six thousand passages here, and they were written with our words. People have words of their own: a portal is a *transition* here, a shop is a *store*, and nobody says *placeable*. An agent that doesn't find what is written guesses, and then it builds the wrong thing. So the search has to understand people, and people don't have to learn its words.

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="../../docs/images/flow_ask_tall.svg">
<img src="../../docs/images/flow_ask.svg" alt="A question is understood, compared with all that is known here, and the best four passages come back. Only if nothing fits, and after your yes, the web is asked" width="100%">
</picture>
</div>

## How it works

**It hears what you mean.** Four things happen to the words of a question:

| You say | It understands |
|---|---|
| *wolves*, *moved*, *decoration* | the same as *wolf*, *move*, *decorate* |
| *tavren*, *inkeeper*, *gaurd* | *tavern*, *innkeeper*, *guard*: a letter too many or too few, two in the wrong order, or the key beside it |
| *tile set*, *loadscreen*, *set local int* | *tileset*, *load screen*, *SetLocalInt* |
| *shop*, *portal*, *skybox*, *get rid of* | *store*, *transition*, *sky*, *remove* as well |

**It knows what people ask.** With each part of a guide stand questions that lead there, such as *"nobody can open the barrel"* beside the line about chests. Yours doesn't have to be the same. It only has to be like one of them.

**The rare words decide.** *Door* stands in hundreds of passages and says little, *halberd* in few and says much. A passage that meets only one common word of your question is no answer, and then it says so: *"Nothing here answers that."* It names the nearest it has, and asks you whether it may look on the web. Only general words go there, never a name out of your module or your notes.

**You get four passages at most,** each with the call that opens the whole:

```text
nobody can open the chest

- guide loot [guide("loot")]: It must have Has Inventory and Usable on, and Static off, or nobody can open it.
- script note placeables [look_up("placeables", where="functions")]: A placeable shows states with animations ...
```

**It is read once.** Claude and each local agent have a server of their own. What one of them has read lies in one file, `agent_data/known.db`, and the others read it from there. A guide that was changed is read again, and only that one. The file can be thrown away at any time: the next server makes it anew.

**What others wrote is a guest.** If the source of [Moonglow](extras.md) lies beside ours, its manual is searched, too, for it knows the game's files down to their bytes. It stands behind all that is known here, and it only answers if its heading is about your question. Ask for it by name, and it comes to the front: *"What does Moonglow say about the outline of a trigger?"*

**The game's own scripts** are searched as quickly, if you have fetched that optional folder: `look_up("SurrenderToEnemies", where="game")` goes through more than four thousand of them in a hundredth of a second.

**Asked whether it can? It answers with a link.** *"Can it make boats?"*, *"how do my friends play this?"* Below the lines stand the pages of this wiki that tell more, each once, with the library behind it:

```text
On the wiki: https://github.com/2cwldys/aurora-toolset-mcp/wiki/Shops (library aurora_mcp/libraries/shops: counter.py, forsale.py, goods.py, keeping.py, ...)
```

So your agent doesn't begin to build what is there already. It says what there is, and where you can read about it. A dozen such questions are a test, `test_wikipages.py`: each has to name the right page among the first three.

**In the wiki itself** GitHub lets no program run, so it can't answer while you type there. The drawn bar at the top of its first page and of the list at its side leads to a page beside it that can, https://2cwldys.github.io/aurora-toolset-mcp/. Below the bar GitHub's own search has every single word, and the page *Find it* lists all topics and the things people ask, from A to Z.

**While you type** it answers on our own pages: the button *Search* in the preview page and *Help > How do I ...?* in our own toolset. It forgives slips and knows other words for the same, and it needs no net to search. A click opens the page in the same window, and beside its examples stands a button that [tries them in your own module](toolset.md#read-the-wiki-and-try-it-at-once). The same field is a page of its own, too: https://2cwldys.github.io/aurora-toolset-mcp/. The wiki's first page and its sidebar lead there. In a copy of the project it exists once its owner has switched GitHub Pages on (Settings, Pages, Source: GitHub Actions).

<div align="center">
<img src="../../docs/images/search_help.webp" alt="The Help window of our own toolset. Somebody typed tavren, and the page A tavern with people in it stands first, with four more below it, each with a line about it" width="70%">
</div>

## The page and the call, in one look

An agent that wants to know *where it is written and what it has to call* asks the wiki alone:

```text
look_up("is there a way to make shops", where="wiki")

- Shops: Say who sells what, for which level and how dear. ... https://github.com/2cwldys/aurora-toolset-mcp/wiki/Shops
    make_shop(area="Village", what="a smith who sells swords and shields")
    make_person(who="an innkeeper with a gray beard and a green apron", area="Village")
```

The list lies in your copy of the project, so this needs no net. With `web=true` the agent reads the newest list, too, and marks the pages that your copy doesn't have yet. You are asked for that once, apart from the other questions about the web: no word of the question goes out, only the list comes in.

### For other programs

The same list is a file that every program may read, also an agent that doesn't have these tools: https://2cwldys.github.io/aurora-toolset-mcp/find/find.json, about 0.2 MB, made anew with each update of the wiki. It is JSON in UTF-8:

| Field | What stands in it |
|---|---|
| `wiki` | The address that each page begins with |
| `pages` | One row for each page and each part of a page: its title, its address behind `wiki`, one line about it, words that people ask with, words that lead to what it covers, and the names of the tools that it needs |
| `calls` | For each tool one call as an example |
| `same` | Other words for the same: what people say, and what it is called here |
| `stop` | Words that say nothing about what is wanted |

```python
import json, urllib.request
found = json.load(urllib.request.urlopen("https://2cwldys.github.io/aurora-toolset-mcp/find/find.json"))
for title, address, line, *_, tools in found["pages"]:
    if "shop" in title.lower():
        print(found["wiki"] + address, line, [found["calls"][tool] for tool in tools])
```

**All of the wiki, from the address of the site alone:** https://2cwldys.github.io/aurora-toolset-mcp/ names these files in its head, so a program that only knows the address finds them.

| File | What stands in it |
|---|---|
| `llms.txt` | For an AI: a line about each page, with the address of its text |
| `wiki/Shops.md` | The text of a page, for each page |
| `find/find.json` | The list above, for a search |
| `sitemap.xml` | The addresses of all of them |

**Whoever speaks with our server** asks it instead, in a hundredth of a second and without any net: `aurora://wiki/how do I make a shop` gives the pages with their calls, `aurora://wiki/page Shops` the text of one, `aurora://wiki/all` the list. If the user has allowed the newest list, pages that this copy doesn't have come along with `"newer": true`.

Be kind to it: once an hour is enough, for it only changes with an update.

## Add to it

- **It didn't find what you know is there?** Tell us how you asked. A line in `questions.txt` leads that kind of question to its passage from then on:

  ```text
  guide loot ~ It must have Has Inventory: chest cannot be opened; nobody can open the barrel
  ```
- **A word is missing?** `synonyms.txt` has one group in each line: `portal, teleporter, warp: transition link`.
- **A library of yours** has a `questions.txt` of its own, and says in one line how one sees that its knowledge is still the same: [the engine's page](../../docs/ENGINE.md) shows it under "What people ask".
- Some hundred real questions are a test, `test_questions.py`. All of them are asked before each push, for what helps one question can hurt ten others.

## When it goes wrong

- **It tells something else.** Say it with another word, or name the thing: a door, a chest, a guard. One word more helps most.
- **"Nothing here answers that."** Then it isn't known here. Your agent asks whether it may look on the web, and you may say no.
- **Your question is in another language.** It knows English words only. Your agent can put the question into English for you.

## For agents

- `look_up("the question")`: pass on what the user said, in their words. Don't shorten it to keywords: *"npc wont talk"* finds more than *"conversation"*.
- Asked whether this can do something? `look_up` first. Answer with what is there already, the link after "On the wiki", and the library with its files.
- The call in brackets opens the whole. Read it before you build, the passage is only its best part.
- `look_up("the question", where="wiki")`: the pages about it, each with its address and the calls it needs. For "where can I read about that?" and for a tool that you haven't called before.
- `where="functions"`, `"game"`, `"tables"`: only there, each line with that text. For names such as `nw_it_torch001` that is the quicker way.
- Stuck with a tool twice? Then the answer of the tool already carries what is known about it.
- A small local model has it from its first message, without `more_tools`.
