# Update 498: What was red on GitHub: a click on a slow computer, and an engine that a test had killed

2026-12-28 · follows [update 497](0497-does-your-module-survive-a-save-the-toolset-says-s.md)

## What changed

- **A click finds what is under the mouse at once.** After *All of it* the toolset took the place where the camera had been before, until the next picture was drawn. With a graphics card nobody notices that. The preview page had the same fault.
- **An area that nobody sees isn't drawn any more.** It went on behind a conversation, a script or a table, sixty times a second. Without a graphics card that took the processor from what you were doing.
- **If the engine falls while the page reads something,** the next engine is asked once more. Before, a line that was written already didn't show.
- **What you write in the preview is never lost.** The engine gave its own window 0.8 seconds to answer. On a busy computer that was too short, and from then on none of your words arrived.
- **A preview stays in the window, however slow the computer is.** It was taken away if it didn't answer for three seconds. Now it goes only when its program has really ended.
- **A page doesn't stay empty any more.** If your browser can't draw for a moment, or a part of the page gets lost on the way, it tries again by itself. If that doesn't help, it says so.
- **Our browser tests wait for the right page,** and one that waits in vain says for which answer.
- **A test could kill its own engine.** The timer that was to tell where the engine stands did that, on slow computers only. Something harmless has taken its place.

## What it does for you

On a slow computer, or one without a graphics card, a click lands where you see it. If the engine of the window falls, you see all that was saved. And what you write there is heard, however busy the computer is.

## Good to know

- Our test that writes a conversation took 109 instead of 177 seconds without a graphics card, one run each.
- What isn't saved when the engine falls has to be done again: a step is never done twice by itself.
- **Local agents** nothing to do for them.
- **Pitfalls** eleven: a preview that is slow and taken for one that has ended, a page that stays empty without a word, a red test that didn't tell the fault, a window that is slow and taken for one that is gone, what is drawn although nobody sees it, a new field that refuses to be empty, where the camera stands before the next picture, two pages with the same tabs, a look that kills, a report of the wrong engine, and a line that is written but not shown.
- **Wiki** none: it mends what was there

## Commits in it

- A click finds what is under the mouse before the next picture is drawn, a question outlives the engine, and tests wait for the right page
- An area that nobody sees isn't drawn: a conversation, a script or a table lies over all of it
- A word written in the preview is never lost on a slow computer
- A preview on a slow computer stays, and a page that lacks something asks for it again
