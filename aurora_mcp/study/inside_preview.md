<!-- study: system | 🪟 | Inside the previewer | How your words become a picture with your own game's things, its small server, and the toolset that draws the same way | none | flow_page.svg -->
# Inside the previewer

The preview page is where you see what is wished before it is made. It is a web page of your own computer: a small server, a folder of files, and your browser. It draws with the things of your own game, and the [toolset window](toolset.md) draws with the same code.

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

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_assets_tall.svg">
  <img src="../../docs/images/flow_assets.svg" alt="Your words become a scene. found_file looks for each file as the game does, in your haks and your game, which are only read. Each model becomes a .glb once, is kept on your disk, and a small server hands it to the page, where three.js draws it" width="100%">
</picture>

### From your words to the picture

1. **Your words become a scene**: a small file that names models, where they stand, and what is written around them (`scenes.py`).
2. **Each file is looked for as the game does it** (`found_file` in `terrain.py`). The first place that has it wins:

| Order | Where |
|---|---|
| 1 | What is only shown so far: things of your wish that are not made yet |
| 2 | The haks of your module, in their order |
| 3 | Your own Neverwinter Nights folders, such as `portraits`, `development` and `override` |
| 4 | The game's own archives |

3. **Your game is found** by `find_game.py`: first what you wrote into `settings.txt` (`game folder: ...`), then what Steam, GOG or another installer told Windows, then the usual places. It reads, and it never searches through a disk. On Linux it reads what Steam, Heroic, Lutris and Bottles wrote down.
4. **Each model is turned into a model for the web** (`.glb`) only once, and kept in `aurora_mcp/agent_data/stage`. Pictures and sounds are kept under a name made from what is in them. A model goes by its name and the version of the converter, and it is converted anew when one of your haks changes, or a single file in a folder such as `override`.
5. **A small server on this computer** hands it to the page, and the 3D library three.js draws it. It is not the engine of the game, so a detail can look different in the game.

**Nothing of the game is changed, and nothing of it comes with this project.** The converted copies stay on your computer, in a folder that is never published.

### The toolset draws with the same code

The [toolset window](toolset.md) asks for an area, and the same `scenes.py` makes the scene, into the same folder. So a model that was converted for the preview is ready for the toolset. The window draws it with the same `world.js` as the page. Below is the same tavern, once in each.

<div align="center">
<img src="../../docs/images/same_browser.webp" alt="The preview page in a browser: the tavern The Drowned Bell from above, with its bar room, kitchen and back rooms, in its own warm light" width="100%">

<sub>The preview page, light <i>As set</i>. It says that this is how the module was last saved.</sub>

<img src="../../docs/images/same_toolset.webp" alt="The toolset window with the same tavern from above, the same rooms and lights, between the tree of the module at the left and the settings of the area at the right" width="100%">

<sub>The toolset window, light <i>Day</i>, on a copy of that module.</sub>
</div>

Two things differ. The preview can show what is only wished, while the toolset shows the module as it is saved. And the toolset begins with the light **Bright**: even, without fog and shadows, to work in. Choose **Day**, **Dusk** or **Night** to see what players see.

### The server and the page

There are two servers that do the same. With Node.js 18 or newer it is `previewer/server.mjs`. Without it, `aurora_mcp/pageserver.py` does the job with the Python that comes with the project.

| Who says | What | To whom |
|---|---|---|
| `browser.py` | "Show this scene", or "there is news" | the server, which tells every open page |
| `browser.py` | A question with buttons, such as how it goes on after a stop | every open page, until you have answered |
| The page | A picture of what it drew | the agent, so that it can look too |
| The page | Your words, and whether you pressed yes | the agent |
| The page | Your numbered tags | `flags.py`, so that "tag 3" is a place for other tools |
| The page | What you want from the list of all there is | `switcher.py` |
| The page | That it could not draw something | the agent, in words |

**If no page is open,** a browser without a window (Edge or Chrome) draws the picture for the agent. The first one takes four to five seconds, for the browser has to start. Then it stays for the next picture, and that one is there after 0.2 to 1.3 seconds. It ends by itself after two minutes without a picture, once you open the page, or when less than 4 GB of memory are free. On Windows, no window is opened over a game, a presentation or anything that fills the screen: you get the address.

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
| "The game's own files weren't found" | The game is not where it was looked for | Write `game folder: ...` into `settings.txt` |
| `tag 3` is not understood | No tag with that number on any preview | Set the tag on the page first |

## For agents

- `preview` shows something without making it, `look_at_tags` reads the tags that the user set.
- The picture that a tool returns is the page's own drawing. Look at it before you say what is in it.
- Never send the address of the page anywhere else than to the user.

```python
preview(what="an old wizard with a long white beard")
look_at_tags()
```
