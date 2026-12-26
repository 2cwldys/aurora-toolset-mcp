<!-- study: system | 🪟 | Inside the previewer | Its small server, the page, scenes and tags, and who tells whom what | none | flow_page.svg -->
# Inside the previewer

The preview page is where you see what is wished before it is made. It is a web page of your own computer: a small server, a folder of files, and your browser.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_page_tall.svg">
  <img src="../../docs/images/flow_page.svg" alt="A tool hands a scene to browser.py, which writes files and tells the small server which scene to show. The server gives the page to your browser. What you say and tag goes back the same way" width="100%">
</picture>

## Why it is like that

A page in a browser can turn, zoom and play sounds, and nothing has to be installed for it. But a server is a door into a computer, so this one is small and strict.

| Rule | What it does |
|---|---|
| Only this computer | It listens at `127.0.0.1`, at a port of its own that is new each time |
| A secret in the address | Every address begins with a long word that is new each time. Without it there is only "not here" |
| No other web page can use it | A request has to name the server itself, and a button press has to come from its own page |
| Nothing from outside | The page may load only what the server gives it. The 3D library lies in the project |
| It never outlives its owner | It ends as soon as the program that started it does |

## How it works

There are two servers that do the same. With Node.js 18 or newer it is `previewer/server.mjs`. Without it, `aurora_mcp/pageserver.py` does the job with the Python that comes with the project.

A **scene** is a small file that names models, where they stand, and what is written around them. Each model of the game is turned into a model for the web only once, and kept.

| Who says | What | To whom |
|---|---|---|
| `browser.py` | "Show this scene", or "there is news" | the server, which tells every open page |
| `browser.py` | A question with buttons, such as how it goes on after a stop | every open page, until you have answered |
| The page | A picture of what it drew | the agent, so that it can look too |
| The page | Your words, and whether you pressed yes | the agent |
| The page | Your numbered tags | `flags.py`, so that "tag 3" is a place for other tools |
| The page | What you want from the list of all there is | `switcher.py` |
| The page | That it could not draw something | the agent, in words |

**If no page is open,** a browser without a window (Edge or Chrome) draws the picture for the agent. On Windows, no window is opened over a game, a presentation or anything that fills the screen: you get the address.

**A question stays.** While you have not answered what is shown, news of what is being built does not push it away.

**Old scenes** are deleted after two weeks, and the oldest sooner if the folder grows past 600 MB.

## Add to it

A library that makes something that can't be seen, such as a light or a sound, says itself how it is shown: see [One engine, many libraries](engine.md). What the page can do is in `previewer/page/`, plain JavaScript without a build step.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| "The page did not open by itself" | A game runs, something fills the screen, or no browser is set | Open the address that is named |
| "The preview page didn't start" | The server gave no sign within 15 seconds | Ask for the preview again |
| "Your agent is not there any more" on the page | The program that started the server ended | What you see stays. Ask again in a new session |
| `tag 3` is not understood | No tag with that number on any preview | Set the tag on the page first |

## For agents

- `preview` shows something without making it, `look_at_tags` reads the tags that the user set.
- The picture that a tool returns is the page's own drawing. Look at it before you say what is in it.
- Never send the address of the page anywhere else than to the user.

```python
preview(what="an old wizard with a long white beard")
look_at_tags()
```
