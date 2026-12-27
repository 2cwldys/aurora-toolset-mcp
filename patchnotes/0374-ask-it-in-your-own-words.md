# Update 374: Ask it in your own words

2026-12-27 · follows [update 373](0373-the-game-s-own-scripts-found-by-what-they-do.md)

## What changed

- **Your agent finds what is known here, however you say it.** Slips (*"hwo do i lnik two doors"*), other names for the same (*portal*, *shop*, *skybox*), half sentences (*"who dies respawns where"*) and what people complain about (*"nobody can open the chest"*): `look_up` understands all of these now. Of 374 real questions 164 had the right place first before, and 182 found nothing at all. Now it is the first answer for 84 of 100, and one of the first three for all of the 415 that are tested.
- **It takes a hundredth of a second,** and the first question after a start 0.2 seconds instead of 0.8. With Claude and two local agents at once it was half a second for each question, and more than two for the first.
- **Everybody reads the same file.** What one of them has read lies in `agent_data\known.db`, and the others take it from there. Only a guide that was changed is read again. After an update that happens by itself, before anybody asks.
- **A search in the game's four thousand scripts** takes a hundredth of a second, too. It was one second, and eight in those of the original campaigns.
- **A fault of the toolset whose cause isn't known yet** ended in an error of our own. Now you hear what kind of fault it is, and what helps.
- **A name out of your notes stays with you.** Before `look_up` asks the web, after your yes, it leaves out what only your module is called. A name that stood in one of your notes was not left out.

## What it does for you

Your agent guesses less. It asks here first, gets the few lines that matter, and builds after them. You don't have to learn our words: say that the goblins in the area are still the old ones, and it finds that placed creatures are copies, and what changes them all at once.

## Good to know

- `known.db` can be thrown away at any time. The next one who asks makes it anew, in less than a second.
- It knows English words only. Claude puts a question in another language into English by itself.
- 415 real questions are a test now, with the place that answers each. Whoever finds one that leads astray adds a line to `questions.txt`, see the page of the wiki.
- **Libraries** bring the questions that people ask about them in a `questions.txt` of their own. One that knows a lot says with `lookup.Steady` when that has changed: ten thousand passages take no longer than ten. What was hooked in before works as it did.
- **Local agents** have `look_up` from their first message. A small model that passes on the user's own sentence gets the same answer as Claude now, and its server needs 70 MB less memory.
- **Pitfalls** eight new entries in [the list](../docs/PITFALLS.md): a cause that nobody knows, names in notes, questions in people's words, four thousand small files, one large library that decides what is rare, one question looked up three times, three servers that read all for themselves, and a page of examples that was the answer to everything.
- **Wiki** system: [Ask it anything](../aurora_mcp/study/asking.md)

## Commits in it

- Ask it in your own words: look_up understands slips, other names and complaints, in a hundredth of a second
