# Update 232: Set tags on your phone

2026-12-25 · follows [update 231](0231-sounds-monsters-courts-and-scripts-are-tried-with.md)

## What changed

- **Press Tag on the page for your phone and tap what you mean:** a throne, a left hand, a spot on the floor. The page says at once what it is, and you can write a few words on it.
- **It works everywhere on the page:** all around by day and by night, on a walk through the area, and in the middle of a movement.
- **A quick finger counts:** turn the picture and tap at once, the tag is set all the same.
- **The flag stays on its thing** while you turn it, and hides when something stands before it.
- **Your agent reads your tags.** With Claude the page keeps them in a store in your own account. Without that, "Copy for the chat" gives you one line to paste.
- **"Tag 4" means the same everywhere:** in the chat, in the next previews, and on the page at your PC when you are back. Tags from your PC are on the phone, too.

## What it does for you

You point instead of describing, also from the couch or the bus: "make #4 bigger" is enough.

## Good to know

- If your agent goes on without having read your new tags, the tool tells it so.
- From above, the phone knows a spot to about a meter. Your agent then looks at the exact point, so what it answers counts.
- A tag that you set in the middle of a movement is only seen in that picture. There are at most 30 on one preview.
- The page is about 40 KB larger for a room. Its pictures are the same as before.
- Tried with real taps in a browser of a phone's size. If something is hard to hit on yours, tell your agent.
- **Local agents** take the line that you paste. Their program reads it, so the model doesn't have to.
- **Pitfalls** a tag beside the thing that was touched, a tap that is lost right after a swipe, tags that vanish or come back, and quotes that swallow the next words stand in [the list](../docs/PITFALLS.md) now.

## Commits in it

- Engine: the user can set tags of their own on the page for the phone, and every tool knows them
- Local agents take the tags that the user copied from the page for the phone
- On the phone a tap counts right after a swipe, too
