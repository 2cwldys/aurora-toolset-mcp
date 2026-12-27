# Update 437: Let my friends play this

2026-12-27 · follows [update 436](0436-quests-understand-what-you-mean.md)

## What changed

- **"Let my friends play this"** makes your module ready for a server that your friends join. The game gets your haks and texts for them by itself, with NWSync, and they have nothing to install.
- **The folder for your web space** is written in one go: each file of your haks packed and only once, a list of them, and the number of the newest list. Then all of it is read back, file by file.
- **You are told what is left for you,** step by step: what goes to the web space and in which order, how you see in a browser that it is there, and the whole line that starts your server.
- **A trap is named before you step into it.** A server loads its module anew when the last player has left, and from then on tells nobody where the files are. So the second friend is turned away. The line for your server prevents that.
- **"My friend can't join"** looks the folder over: is it whole, is it older than your haks? Then it says what to try, in the right order.
- **"With DeltaPatcher"** prepares the other way, for those who don't want NWSync or can't get it to work: your own files for the folder `development`, and the four commands. Nothing of it is run.

## What it does for you

A sentence, a folder and a line for your server. No searching for tools, and nobody of your friends has to know what a hak is.

## Good to know

- If a hak of the module isn't on your computer, nothing is made: your friends would lack it, too.
- Haks of others, private words in your tables, and files that only you have are named in the answer.
- After a change say it once more. Only what is new is written.
- The page [Play it with friends](../aurora_mcp/study/friends.md) had said that no tool writes this folder yet. Now it shows how to say it.
- **Local agents** use `play_with_friends` with your words. The guide `sharing` has the steps.
- **Not seen yet:** no server and no game has used such a folder. Our tests write it and read it back, and another library for the game's files reads the list as well. Let one friend try it first.
- **Pitfalls** in [Other programs, and Local models and other clients](../docs/PITFALLS.md).
- **Wiki** feature: [Play it with friends](../aurora_mcp/study/friends.md)

## Commits in it

- "Let my friends play this": the folder for NWSync, read back, and what is left for you
- The wiki explains how friends get your haks by themselves, and the second way with DeltaPatcher
- One more tool finds room in what every talk reads: several kinds of an argument stand in one list
- "Play it with friends" is one page: what to say, the folder, the line for the server, and what helps
