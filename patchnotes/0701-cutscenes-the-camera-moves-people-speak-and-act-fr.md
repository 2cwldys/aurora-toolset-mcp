# Update 701: Cutscenes: the camera moves, people speak and act, from a few sentences

2026-12-31 · follows [update 700](0700-what-you-say-of-two-things-holds-for-both.md)

## What changed

- **Tell a scene in the order in which it happens, and it is there.** The camera flies, circles, zooms in and goes along with somebody. People speak, walk, bow and weep, lightning strikes, bells toll.
- **What somebody says stands below the picture** between two black bars, with their name in gold above it. Titles such as *Three days later* come out of nothing in large letters.
- **A scene begins when you say so:** when somebody enters, uses a lever, opens a chest, or when the ogre dies. Once for each player, every time, or once for ever.
- **[Esc] ends it,** and everybody is then where the scene would have left them.
- **You see it before it is made.** The preview plays it with nothing else on the screen, and Play in our toolset tells it from the first moment to the last.

## What it does for you

Say *"A small village with a mayor named Orla, a guard and a well. If they use the well, a cutscene begins: a wide shot of the village from above, then the camera flies to Orla, who says 'The well is dry.'"*

## Good to know

- The large letters are drawn from your own game and lie in the hak `my_things`, which your players need like every other hak. *"In plain letters"* does without.
- **Local agents** `make_cutscene(area, what)` takes the user's words as they are, and guide `cutscenes` has all moments
- **Pitfalls** [Play broke off in the middle of a cutscene, and what was written there read "XXXXXXXX"](../docs/PITFALLS.md), and three more
- **Wiki** feature: [Cutscenes](../aurora_mcp/libraries/cutscenes/study/cutscenes.md)

## Commits in it

- A library for cutscenes: the camera moves, people speak and act, from a sentence
- A cutscene on the page has the screen for itself, and a way out for those without an Esc key
- Cutscenes: a guide, a page of the wiki, nearer faces, and Play shows one to its end
- Room for one more tool: what is seldom said stays in the guide

<!-- together: the library, the page that plays a scene and Play that tells it make one thing -->
