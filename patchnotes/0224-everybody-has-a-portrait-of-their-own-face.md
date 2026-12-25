# Update 224: Everybody has a portrait of their own face

2026-12-25 · follows [update 223](0223-what-goes-into-your-hak-is-always-shown-first.md)

## What changed

- **Portraits that show them as they really look:** with their own face, hair, clothes, armor and crown. Players see one when they talk to somebody.
- **In the same sentence:** *"an old smith with a white beard, with a portrait of his own"*. **Or later:** *"paint portraits of everybody in the Royal Hall"*.
- **How you like it:** "closer", "to the waist", "whole body", "without helmet", "looks to the right", "on dark red". Or give a picture of your own.
- **Of a crowd each gets the picture of their own face,** also those who stand there already.
- **It stays right:** when the king gets a new robe, his portrait is painted anew, in the same way as before.
- **The preview page shows it** beside the person, before you say yes.

## What it does for you

Nobody in your module borrows a stranger's face any more. The man in the picture is the man at the bar.

## Good to know

- Each is about half a megabyte in your hak, which players load. In a large module take those who have a name.
- Under a closed helmet nobody sees a face: say "without helmet".
- A picture that you gave yourself is never painted over.
- Made from the game's own models on your computer, nothing is loaded from anywhere.
- **For who builds libraries:** `easel.py` paints a model as a picture without a browser, and the hook `shelf.GIVERS` has two more parts: `after`, once for all when they stand there, and `seen`, for the preview.
- **Local agents** have the tool `portrait`, and hear it in the sentence as well.
- **Pitfalls** a face on its head, a model that turns white, clothes that stay where they were when somebody moves: all three stand in [the list](../docs/PITFALLS.md) now.

## Commits in it

- Engine: paints somebody as a picture without a browser
- Engine: a library does its part when all stand there, and the preview shows it before
- Preview: somebody's portrait beside them
- Library portraits: everybody has a portrait of their own face
