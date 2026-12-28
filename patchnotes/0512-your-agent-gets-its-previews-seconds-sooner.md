# Update 512: Your agent gets its previews seconds sooner

2026-12-28 · follows [update 511](0511-the-server-starts-sooner-and-its-store-of-search-p.md)

## What changed

- **A preview while nobody has the page open comes three to four seconds sooner.** The browser that draws it unseen was started anew for each picture. Now it stays for the next one.
- **An area that was shown an hour ago is shown again at once.** All that was known of its pictures was thrown away after an hour, and the next preview took twenty seconds.
- **Many steps in a row are no longer held back** by the open page. What you click there still goes first.
- **On a computer without a graphics card the page answers again.** Each click waited there until a whole picture was drawn. Our own toolset on a phone draws nothing any more while the tree or the settings fill the screen, which spares its battery, too.
- **The first preview and `open_module` wait for less:** no tidying of all files, and no search for a window that was killed.

## What it does for you

You wait less for your agent. A changed blueprint is there after 0.2 seconds instead of 3.3, a person after 1.3 instead of 4.2, a new area after 0.2 instead of 4.5, and ten steps with the page open take 3.1 seconds instead of 5.4.

## Good to know

- Measured beside a game, with a twentieth of the processor: the median of three to five rounds. The first preview of an agent still takes four to five seconds.
- The browser that waits has about 600 MB of memory. It ends after two minutes without a picture, or when less than 4 GB are free.
- The same comes out: 13 pairs of modules and haks were compared file by file.
- **Local agents** the same, for they use the same server.
- **Pitfalls** all of them with their test, in [the list](../docs/PITFALLS.md).
- **Wiki** system: [Inside the previewer](../aurora_mcp/study/inside_preview.md)

## Commits in it

- Engine: open_module no longer waits for a toolset window that was killed
- Engine: The first preview of an agent no longer waits for the tidying
- Engine: Previews without an open page come seconds sooner
- Engine: With the page open, many steps in a row are no longer held back
- Engine: Previews come as quickly while a game fills the screen
- Engine: An area that was shown an hour ago is shown again at once
- Engine: The first row of steps in another module is seen on the open page, too
- The page about the previewer tells how long its unseen browser stays
- A hidden view is not drawn any more, and a slow one leaves the page time
