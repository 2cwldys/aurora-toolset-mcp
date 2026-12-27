# Update 339: The agent gets its picture at once, every time

2026-12-26 · follows [update 338](0338-the-local-agent-takes-the-picture-that-you-mean-an.md)

<!-- together: one symptom for the user, an agent that waits 25 seconds or longer for a picture. Four causes, found one after the other -->

## What changed

- **No picture is lost any more.** When no preview page was open, each third picture used to come 25 seconds late, and on a busy computer some never came. Now each takes between one and two seconds.
- **Two agents can draw at the same moment.** The browsers without a window that draw for them got in each other's way.
- **You can close the page whenever you like,** also while something is being drawn. The agent still gets its picture.

## What it does for you

Less waiting, most of all when you work with more than one agent, or without the preview page.

## Good to know

- Measured on one computer: of 20 pictures in a row 3 were lost before, and none of 30 now. With two agents 2 of 8 were lost, and none of 12 now.
- A browser without a window ends together with its server now, whatever happens to that. None stays behind.
- **Local agents** gain as much as Claude: each picture that they look at comes this way.
- **Pitfalls** two new entries in [the list](../docs/PITFALLS.md): an unseen browser that counted as an open page, and a picture that is waited for in vain.
- **Wiki** none: the page about the preview says that the agent sees what you see. Now it does so without waiting.

## Commits in it

- Pictures of the preview come at once also when no page is open: each third one was 25 seconds late
- Pictures of the preview come at once, also when two agents draw at the same moment or the page is just being closed
