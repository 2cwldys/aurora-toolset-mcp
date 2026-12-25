# Update 111: The local agent and the save question

2026-12-25 · follows [update 110](0110-the-local-agent-looks-at-its-work.md)

## What changed

- **Asked whether to save, the local agent always says yes.** A small model sometimes answered no.
- **It takes the button that is known to be right** for a window of the toolset, and only thinks about windows that nobody knows yet.
- It hears what the window meant, so it can go on in the right place.

## What it does for you

Your work isn't lost to a wrong button, and the agent doesn't stand still in front of a window.

## Good to know

- If a window speaks of something that would be lost, you are asked first.
- See [update 89](0089-the-toolset-s-own-questions.md) for the windows themselves.
- **Local agents** only: Claude has read these windows this way before.

## Commits in it

- The local agent always says yes when the toolset asks whether to save
- The local agent takes the button that the toolset server knows to be right, and hears what the window meant
