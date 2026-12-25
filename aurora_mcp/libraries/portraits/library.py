"""Portraits of people as they really look: what this library brings along. likeness.py paints them, sitting.py brings them into the module"""
import likeness
import shelf
import sitting
from PIL import Image
from shelf import Giver, Library, bench

here = Library(__file__, "1.0", "portraits of people as they really look, or from the user's own pictures",
               words=r"\b(?:portraits?|likeness(?:es)?|(?:pictures?|paintings?) of (?:him|her|them|everybody|everyone|the (?:king|queen|people)))\b",
               start='A portrait of somebody\'s own face, which players see when they talk to them: portrait("King Aldric"), or portrait("everybody").',
               tries=[("an old king with a white beard, a purple robe and a golden crown, with a portrait of his own", {
                       "the king": lambda old, new: bool(new.who(".*king")),
                       "a portrait of his own look": lambda old, new: any(sitting.ours(one["fields"], str(one["fields"].get("TemplateResRef", "")).lower(), new.haks) for one in new.who(".*king"))})])

shelf.GIVERS.append(Giver(likeness.heard, lambda fields, gift, files, haks, title: [], lambda gift: "gets a portrait of their own look" if gift is not None else "", likeness.given_to, None, sitting.again, sitting.seen))


@here.tool(doing="Paints the portrait of {of}", whole=True, looks=lambda given: False)  # it is shown first in any case
def portrait(of: str, how: str = "", picture: str = "", hak: str = "my_things"):
    """Paints somebody's portrait as they really look, with their own face, clothes and armor, and gives it to them: players see it when they talk to them. For people who are in the module;
    for a new one say it in make_person: "an old smith with a portrait of his own".

    of: a name, several with commas, "everybody in Royal Hall", or "everybody". Of a crowd each gets the picture of their own face.
    how: "closer", "to the waist", "whole body", "without helmet", "from the front", "looks to the right", "on dark red". picture: a file of the user's to take instead."""
    codes, areas = sitting.named(of, bench.own_files())
    said, shown = sitting.given(codes, hak, how, picture.strip(), areas)
    if not shown:
        raise ValueError("\n".join(said) or "Nobody is there. Nothing was changed.")
    return ["\n".join(said), bench.picture(beside(shown))]


def beside(shown):
    """Up to eight of them in one picture"""
    pages = [page.resize((128, 200), Image.Resampling.LANCZOS) for _, page in shown[:8]]
    whole = Image.new("RGB", (min(4, len(pages)) * 132 - 4, (len(pages) + 3) // 4 * 204 - 4), "#17191f")
    for n, page in enumerate(pages):
        whole.paste(page, (n % 4 * 132, n // 4 * 204))
    return whole
