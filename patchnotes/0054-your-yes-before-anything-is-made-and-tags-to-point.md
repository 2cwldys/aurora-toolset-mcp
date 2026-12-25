# Update 54: Your yes before anything is made, and tags to point with

2026-12-25 · follows [update 53](0053-rooms-furnish-themselves.md)

## What changed

- **Nothing of a preview is made without your yes.** You press "Make it" on the page, or say yes in the chat. Until then `make_it` refuses.
- **The page says in which file it is.** First "nothing is made yet", then "Made in the working copy `mill_agent.mod`. Your `mill.mod` is unchanged".
- **Tags: point at what you mean.** Press **Tag** on the page and click a wall, a chair, a troll's horn or a spot on the ground. A flag with a number stays there, and you can write a few words on it.
- **Then say it in your own words:** *"put a statue at my 3rd tag"*, *"make tag 2 darker"*, *"a guard next to tag 1, looking at tag 2"*, *"do what my tags say"*. In the chat or on the page.
- **A new tool, `look_at_tags`,** tells the agent for each flag what it stands on, in which room, where that is in meters, and shows it a picture.
- **Exact places everywhere.** `place`, `make_person`, `make_thing`, `make_sound`, `furnish` and `set_properties` take "CHAIR at 30, 41", or "30.5, 41.2, 0.8 m up" for a spot on a table.
- **White spots on the page repair themselves.** Now and then the cleanup of old previews took away a picture that a newer one still needed.

## What it does for you

The way of every change is clear now: you see it, you say yes, it goes into the copy, you test the copy, and only when you agree to that as well your own module is replaced, after a backup.
And you don't have to describe a place in words any more: put a number on it.

## Good to know

- Ordered something without wanting to see it first? It is made at once, in the copy, as always.
- In fast mode the agent doesn't wait for a yes, nor if you said "no preview page".
- Flags stay in the next preview of the same area, and move with what they are on, also with an arm that swings.
- On a rug a flag means that very spot, on a tabletop the spot up there, on a wall the place before it. People are never set on a table.
- It works with a finger, too, on small screens.
- **Local agents** have all of it, too. Their program looks for your yes itself, so no model can skip it, and it looks up your tags the moment you speak of them. What you say on the page reaches them also while they do nothing.
