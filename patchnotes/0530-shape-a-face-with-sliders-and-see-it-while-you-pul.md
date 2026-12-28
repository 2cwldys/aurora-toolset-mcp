# Update 530: Shape a face with sliders, and see it while you pull

2026-12-28 · follows [update 529](0529-each-new-face-gets-real-skin-from-a-painter-on-you.md)

## What changed

- **Choose somebody, press *Shape the face*, and pull.** 33 sliders, from the width of the head to freckles. About a second after each pull you see the new head, with their own hair and clothes.
- **Turn the head with the mouse,** begin with *Another person*, or put all back with *As it was*. Only *Keep it* changes your module, and Ctrl+Z takes it back.
- **It works on a phone, too.**

## What it does for you

You make a face the way a modern game lets you, without knowing one word for it. The head comes about while you pull, so no hak with hundreds of heads is needed.

## Good to know

- What the sliders say can be written as well: *"face number 12, jaw +70%"*. The same words give the same head.
- For whoever writes a library: `shelf.SLIDERS` gives anything of somebody sliders of its own.
- **Local agents** say it in words, `make_person("Ada: jaw +70%, nose -30%")`, and get the same head as somebody with the mouse.
- **Pitfalls** three new ones: a request that got too long with many sliders, words for an agent that a person read, and a double click that didn't put a slider back.
- **Wiki** feature: the part [Shape a face](../aurora_mcp/study/toolset.md) with a picture

## Commits in it

- Somebody's face is shaped with sliders in our own toolset
