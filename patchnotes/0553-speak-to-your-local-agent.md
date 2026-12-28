# Update 553: Speak to your local agent

2026-12-28 · follows [update 552](0552-speak-instead-of-typing.md)

## What changed

- **The window of the local agent has the microphone, too,** beside its box. While you speak, the agent waits before its next step, as it does while you type.
- **In the terminal** hold the key of Hex and speak: your words land in the line that you are typing. One line at the start says so.
- **`/speak`** says what would be fetched, or how it works once Hex is there. `/speak yes` fetches it, `/speak off` and `/speak on` put the microphone away and back. All of them also work while the agent is building.
- **What you paste isn't sent by itself any more.** A text of several lines went out at its first line break, and the rest came as further wishes. It stands in the line now until you press Enter.

## What it does for you

You can say to a model on your own computer what you want, and correct it while it works, with your hands still on the mouse.

## Good to know

- In the window as a program of its own only pages of this computer may ask for the microphone. A camera or your place: nobody.
- If the terminal doesn't take the key of Hex, look whether it pastes with Ctrl+V. A click with the right mouse button pastes there otherwise.
- **Local agents** hear what you said as if you had typed it. A name that sounds odd may be one that was heard wrong.
- **Pitfalls** a new one: a line break in what is pasted is no Enter.
- **Wiki** none: the page of update 552, [Speak instead of typing](../aurora_mcp/study/speak.md), has the window and the terminal already

## Commits in it

- Speak to your local agent, in its window and in its terminal
