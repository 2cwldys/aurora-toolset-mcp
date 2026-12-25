# Update 176: Everything in your module, one click away

2026-12-25 · follows [update 175](0175-a-world-in-one-sentence.md)

## What changed

- **The preview page has a list of all that your module has:** areas, people and creatures, items and things, your own sounds and spells, and the previews that wait for your yes. The button **Everything** at the top left or the key **/** opens it.
- **A click shows it.** The arrows go to the next one, and the search finds names, places and file names in all tabs.
- **The newest stands first,** then what is placed somewhere, then what lies only in the palette. Things with the same name are told apart by their level or file.
- **"Not made yet"** marks what was only shown so far.
- **You stay where you are while the agent builds.** One line says "New in Harbor: 3 people", with a button to look. A reload brings you back to what you were looking at.
- **The page for the phone** has the same list with small pictures. A tap there tells you what to say in the chat.

## What it does for you

You look through your whole module without asking an agent, so it costs nothing and nothing has to wait.

## Good to know

- The small pictures come one after the other while nothing else is in work. None are made while a tool works, a film fills the screen or a game runs. A game that isn't noticed can be named in `limits.local.ini`: `also = mygame.exe` under `[games]`.
- The list shows the module as it was saved last.
- **For makers of libraries:** `switcher.SHOWS` gives a library a tab of its own, and `shelf.py check` names each tool that no kept result shows.
- **Local agents** need nothing new: the list is there for you. If you write something about what you took from the list, the agent hears which one it is.

## Commits in it

- Engine: the preview page lists all that your module has, and a click shows it
- Engine: the page for the phone has the list of all there is, with small pictures
- The check of a library names each of its tools that no kept result shows, and a new library hears how to keep one
- Engine: in the frame of a window, the panel What it is waits behind a button, so the picture has the room
