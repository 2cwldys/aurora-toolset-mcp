<!-- study: feature | 🎞️ | Loading screens of your own places | While an area loads, players see that very place, with its people and light | loading, loading_screen | loading_throne.webp -->
# Loading screens of your own places

While an area loads, players see a picture. Without a word it is one of the game's own. One sentence paints one from your area instead, with its own furniture, light and people.

<div align="center">
<img src="../../../../docs/images/loading_throne.webp" alt="A wide loading screen of a throne hall with banners, statues, a king on the throne and a guard beside him, with the name Royal Hall in gold letters" width="100%">
</div>

*"A loading screen of the Royal Hall, of the throne, with its name"*

## Say it like this

| You say | What you get |
|---|---|
| *"A loading screen for the Royal Hall"* | A view of the largest room with people |
| *"Of the throne, with its name"* | It looks at the throne, the name stands in it in the game's letters |
| *"Closer, and darker"* | Nearer to what matters, less light |
| *"By night"*, *"at dusk"* | Outside: the same place in the moonlight, or in the last sun |
| *"In black and white, without people"* | The hall alone, gray |
| *"Like an old painting"*, *"sepia"* | A different look |
| *"Give me the game's own again"* | Back to one of the game's pictures |

## Step by step

### 1. Build the place first
A loading screen is a picture of what is there. Make the hall, set the king and the guard, then ask.

### 2. Ask for it
```python
loading_screen("Royal Hall", how="of the throne, with its name")
```

`"Royal Hall, Crypt"` paints several, `"everywhere"` six areas at a time.

### 3. Change how it looks
```python
loading_screen("Royal Hall", how="closer, darker")
loading_screen("Royal Hall", how="black and white, without people")
```

<div align="center">
<img src="../../../../docs/images/loading_closer.webp" alt="The throne hall seen closer and darker: the king on the throne and the guard" width="100%">
<img src="../../../../docs/images/loading_bw.webp" alt="The same throne hall in black and white with nobody in it" width="100%">
</div>

Outside, the time of day counts, too. Say it as well for a place where it is always day in the game:

```python
loading_screen("Mill Village", how="by night")
```

<div align="center">
<img src="../../../../docs/images/loading_night.webp" alt="Three loading screens of one village with a windmill among trees: by day under a blue sky, at dusk under a violet one, and by night, dark and blue" width="100%">
<br><sub>By day, at dusk and by night.</sub>
</div>

Called again, it takes the place of the one before: there is one for each area. It is three times as wide as high.

### 4. Your own picture, or the game's
`picture="C:/pictures/hall.png"` uses a file of yours, `picture="Castle03"` one of the game's. Use only pictures that you may share.

## When it goes wrong

- **It shows an old state.** While a wish is only shown, the picture is painted anew as things come into the area. After it is made, nothing paints it again by itself: `story()` says which area looks different now, with the call that renews it.
- **"By night" changes nothing.** Inside, the candles burn at any hour. Ask for *"darker"*.
- **Enemies are not in the picture.** They are left out, or the picture would give them away. *"With the monsters"* shows them.
- **The hak grows.** Each screen is about three quarters of a megabyte that players load. In a large module paint only the places that matter.

## For agents

- `guide('loading')`. Call it last, when the area is done.
- The picture is shown only until the user says yes. Nobody has seen it in the game until they do.
- It does not show up for other areas: it has no tileset, so the game never picks it at random.
