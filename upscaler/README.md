# Sharper textures

Makes textures 2 or 4 times as large, with an AI model that was made for game textures. It adds fine detail and keeps the picture: colors, pattern and edges stay.<br>
Everything runs on your own graphics card. Nothing is sent anywhere.

## Set up, once

Run **`setup.cmd`** here. It downloads about 90 MB into this folder, checks that it is what it should be, and installs nothing into Windows.<br>
To remove it all, delete the folders `packages` and `model`.

**You need:** a graphics card with DirectX 12. Without one it works too, but slowly.

**On Linux** run `./setup.sh` instead. It makes a Python environment in the folder `linux`, for NVIDIA (CUDA, about 1.2 GB to download), AMD (with ROCm and MIGraphX) or the processor (about 100 MB).
Nobody has run it on a real card yet: please report what happens. For pictures of your own: `linux/bin/python upscale.py /my/pictures`.

## Use it

Ask the agent:

> *Make the textures of the rural tileset sharper, in my hak "sharp_world".*

> *The troll's skin looks blurry. Fix that.*

It knows what belongs to a tileset, a model or a creature, and packs the result into your hak. The game's files stay as they are.<br>
A whole tileset has about 60 to 120 pictures, which take a few minutes.

> *Make all faces of the game sharper.*

Also: all armor, helmets, cloaks, robes, weapons, shields, monsters, placeables, tilesets, or everything:

| | Pictures | Size of the hak, about |
|:--|--:|--:|
| All weapons | 22 | 30 MB |
| All faces | 248 | 410 MB |
| All placeables | 620 | 350 MB |
| All armor and clothes | 910 | 630 MB |
| All monsters | 1,600 | 460 MB |
| All tilesets | 1,950 | 1,100 MB |

Weapons need so few because nearly all of them share one picture. You hear first how long it takes. What is ready is kept, so you can stop and go on another day.

**For pictures of your own,** without the agent:

```text
..\runtime\python.exe upscale.py C:\my\pictures --times 4 --most 1024
```

Takes files or folders, and writes into a folder `larger` beside them. `--out` names another one, `--most` is the longest side.

## Why it matches

- **No seams:** it sees a picture as a floor of tiles, so left still fits right, and top fits bottom.
- **Same colors:** the result gets the original's light and color, checked for every picture.
- **No inventions:** if the model changes too much, as in fine weaves, the result is mixed with a plain enlargement.
- **Leaves and bars** keep clean edges.
- **Armor and helmets still take their dyes:** which color goes where is enlarged by itself, not guessed.

Inventory icons, portraits and buttons are left out: they are drawn dot by dot for their size.

## Good to know

- While a game fills your screen, it takes only half of the graphics card.
- 1024 pixels are plenty for nearly everything. Four times the pixels need four times the memory in the game.
- Look at the result. A few old textures are so small that the model has to guess.

## Whose work it is

The model is [4xTextureDAT2_otf](https://github.com/Phhofm/models) by Philip Hofmann, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), used unchanged.<br>
It runs on [ONNX Runtime](https://github.com/microsoft/onnxruntime) by Microsoft (MIT) and [NumPy](https://numpy.org) (BSD).
