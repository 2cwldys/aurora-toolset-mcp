# Update 391: Natural voices with accents, and everybody keeps theirs

2026-12-27 · follows [update 390](0390-deltapatcher-a-second-way-to-your-players.md)

## What changed

- **The natural voices act.** A dwarf has a Scottish accent, an innkeeper comes from the West Country, a whisper is whispered. A new model makes each voice from its description: Qwen3-TTS.
- **Everybody keeps their voice.** Come back in a year with more lines for the same dwarf, and he goes on in the voice he has. It lies with him in the module, so it works on another computer, too.
- **Say it in your own words, until you like it:** *"Grom: with a Norwegian accent, and tired of life"*, then *"deeper"*. What you said before still counts.
- **The voices in the README** are new ones, made this way.

## What it does for you

The people of your module sound like who they are, and nobody changes their voice between two conversations.

## Good to know

- They need a graphics card of NVIDIA with at least 6 GB, and are fetched once after your yes: 6.4 GB. `tools\install_voices.cmd` does it, or the card on the preview page.
- **No such card?** Then the smaller voices speak, as before (Kokoro, 379 MB). If you have those already, they stay until you want the others: nothing large comes by itself.
- The first line takes about half a minute, because the model is loaded. Beside a running game these voices wait.
- They speak English only.
- **Local agents** use them like Claude does: `give_voice`. Their own model leaves the graphics card for that time and comes back by itself.
- **Pitfalls** three new ones under "Other programs" in [the list](../docs/PITFALLS.md): a dwarf who sounds like a lanky human, three lines that sound like three people, and shouting that makes a deep voice high.
- The arrows in the README that lead back to its top stand at even distances again. A thin line was counted as a large picture.
- **Wiki** feature: [Conversations and voices](../aurora_mcp/study/talk.md)

## Commits in it

- Natural voices act: a voice from its description, which each person keeps
