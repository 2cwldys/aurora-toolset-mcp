# Update 591: Remove Hex again with one press

2026-12-29 · follows [update 590](0590-a-script-that-tells-somebody-to-walk-to-themselves.md)

## What changed

- **Hex goes as easily as it came.** Press the right button of your mouse on the microphone, on the preview page or in our own toolset, and then *Yes, remove Hex*. The uninstaller of Hex opens, and you go through it.
- **The microphone tells you what it needs.** Rest your mouse on it: as long as Hex isn't here you read what would be fetched, how large it is, and that you are asked first.

## What it does for you

You can try speaking instead of typing without having to keep it, and nobody has to guess what a press on the microphone would download.

## Good to know

- What Hex has gathered stays, its speech model of 731 MB above all, unless you set the tick in the same question.
- In our own toolset it also stands in the options, below *File*. In the terminal of the local agent it is `/speak remove`.
- **Local agents** Never remove it for them: say *"right-click the microphone and press Yes, remove Hex"*, or in a terminal `/speak remove`
- **Pitfalls** [A card that is placed by numbers lands somewhere else inside a dialog](../docs/PITFALLS.md#a-toolset-of-our-own)
- **Wiki** small: [Take Hex away again](../aurora_mcp/study/speak.md#take-hex-away-again), with a picture

## Commits in it

- Hex can be removed again, and the microphone says what it needs
