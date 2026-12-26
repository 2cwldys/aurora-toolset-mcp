<!-- study: feature | 🪵 | Textures, found and sharpened | Find a picture of the game by what it shows, and make any texture larger and sharper on your graphics card | find_textures, sharpen_textures | sharp_wall.webp -->
# Textures, found and sharpened

Two things with pictures: **find** one of the game's own by what it shows, for something new of yours, and **sharpen** textures that look soft.

<div align="center">
<img src="../../../../docs/images/sharp_wall.webp" alt="A stone wall of a new tileset, side by side: soft on the left, with sharp grain and pits on the right" width="90%">
</div>

*On the left the wall as the tile maker drew it, enlarged as the game does. On the right the same after the AI model: the same colors and stones, with sharper pits and edges.*

## Say it like this

- *"Find me dark oak planks."*
- *"Which pictures does this tileset use?"*
- *"Make the ogre sharper."* or *"Sharpen all faces."*

## Step by step

### 1. Find a picture

```python
find_textures("dark oak planks")
```

The answer is a numbered sheet, the best first, with each name and how many meters one picture covers, such as `tcm02_planks03: wood, dark gray level planks; repeats every 5 m, 512 x 512`. In Blender a material called `game:NAME` takes that picture: `tileset="..."` narrows it to what a tileset uses, so that something new matches its houses.

### 2. Sharpen

```python
sharpen_textures(["c_troll"], hak="my_things")
add_haks(["my_things"], on_top=True)
```

`what` can be a model, a picture, a tileset (`"tileset:tcn01"`), everything you made (`"hak:my_things"`) or `"all faces"`. The sharper copies go into your hak under the same names, so everything that uses them gets sharp, and the game's own stay. Without `hak` they come as `.png` to paint on.

It needs the upscaler, downloaded once and only with your yes. A long job stops after a minute, says how long the rest takes, and goes on when you ask again.

### 3. Look before you keep it
A fine grain can come out drawn with lines. This floor did:

<div align="center">
<img src="../../../../docs/images/sharp_floor.webp" alt="A sandy floor side by side: soft speckled sand on the left, on the right the same sand drawn with many fine dark strokes" width="90%">
</div>

## When it goes wrong

- **"The texture upscaler isn't here yet."** The answer says how large the download is. Say yes, or leave it.
- **It invented too much.** The answer names those pictures and made them milder. Look at them in the game from near.
- **Nothing changes in the game.** Your hak must be on top of the module's list.
- **"Large enough already."** A picture at the largest size is left alone.

## For agents

- Show the user the before and after picture that the answer holds.
- Tell them how long the job will take and how large the result gets, before you go on with a long one.
- `guide('haks')` for the order of haks.
