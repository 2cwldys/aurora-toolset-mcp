# Update 302: When you stop it, it stays stopped until you have said how it goes on

2026-12-26 · follows [update 301](0301-a-new-library-begins-with-its-page-in-the-wiki.md)

## What changed

- **Ctrl+Alt+End waits for your word.** Until now an agent could go on by itself after a stop. Now each of its tools is locked until you have answered: **Go on**, **Take the last step back**, or **Something else**. The question waits on the preview page, your program can show it, too, or you write it in the chat.
- **"Take the last step back" is done by the program itself,** before the agent says anything. The copy of your module is again exactly as it was before that step. If the step came from a preview, it is only a preview again and waits for your yes. Several steps that were saved together go back together, and the question names them all, also what you had done in the toolset yourself and not saved.
- **You can look first.** The question has a button that makes it small, so you see the page and its list *Everything* before you decide.
- **"No", "wait" and a question let nothing go on.** The agent answers you, and stays stopped. *"Something else"* also ends your yes to what wasn't made yet.
- **It outlasts the program.** Is the agent's program closed or started again before you have answered, the next one finds the stop and asks you first, for a day at most.
- **Nobody answers in your place.** A yes or a *"go on"* that an agent passes on is refused if it comes faster than anybody can read. After the third try only your own click counts.
- **"Only my own click counts as a yes."** Say it once, or write `yes: button` into `settings.txt`. Then nothing in your module changes without a button that you press yourself, also not in fast mode. One click makes it once, and only what you saw. An agent can switch that on for you, and never off.
- **The key works from the first moment,** also while the agent only plans something and no toolset is open yet. A stop is no longer forgotten when a module is opened.
- **A wish that you stopped halfway goes on where it was.** What was made stays, and *"go on"* begins with the next step.
- **Two agents at the same time** no longer push out each other's previews, and a yes in one module never makes something in the other.
- **"One more of it, over there"** works for things that were shown at a place, too. Until now that ended in an error.

## What it does for you

An agent that hurries, or takes your sentence for a yes that it wasn't, gets nothing done with that any more. You stop it, look at what is there in peace, and decide with one click.

## Good to know

- You only want to tell it something? Then don't stop it. Just write: it reads that before its next step.
- You have several agents open? The key stops those that work, have the toolset open, or did something in the last ten minutes.
- It holds against an agent that misunderstands you, not against one that means harm and has other tools besides these, such as a command line.
- On the phone there is no such button yet: write your answer in the chat there.
- **Local agents** ask *"How shall it go on?"* by themselves, with buttons in their window. Their program hears your answer itself, so not even a small model can answer for you. "Take it back" is done before the model says a word, also after you stopped it with Esc.
- **Pitfalls** thirty-two are written down in [the list](../docs/PITFALLS.md), from the stop that was forgotten when a module was opened to the tone that our own tests played for whoever sat at the computer.
- **Wiki** feature: [Stay in control](../aurora_mcp/study/control.md)

## Commits in it

- A stopped agent stays stopped until you have said how it goes on, and "yes: button" lets only your own click count
- A stop outlasts the program, "no" lets nothing go on, and one click makes one thing
