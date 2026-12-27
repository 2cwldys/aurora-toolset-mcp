"""wiki_tavern.py -- the wiki is an inn: its signs, the room with the fire, and the wood that headers and cards are made of. wiki_look.py says what stands where.

The pictures tavern_*.webp and sign_*.webp in docs/images were made in Blender from the game's own models. GitHub lets no script run in a wiki, so each sign
and each part of the room is a picture of its own with a link around it. The parts of the room stand side by side without a gap: their widths are those of the
pictures to the pixel, or its beams would have steps. Headers and cards are drawn here, as SVG. Python 3 standard library only.
"""
import zlib
from html import escape

SIGNS = {  # {beam: {picture: (page, what the sign says, what is behind it)}}
    "above": {
        "setup": ("Setup", "Set it up", "Install it and connect it to Claude"),
        "words": ("Using-it", "What to say", "Your own words, and what happens then"),
        "previewer": ("See-it-first", "See it first", "Walk through everything before it is made, change it, say yes or no"),
        "control": ("Stay-in-control", "Stay in control", "Stop it at once, tell it something, take a step back"),
    },
    "below": {
        "tour": ("Full-tour", "The full tour", "Everything it can do, in moving pictures"),
        "build": ("What-you-can-build", "What you can build", "Each area by itself, with pictures and step by step"),
        "journeys": ("Journeys", "Journeys", "From the first sentence to something finished"),
        "news": ("Patch-notes", "What is new", "What each update changed, and what it does for you"),
    },
    "under it": {
        "inside": ("How-it-is-built", "Backend", "How it works inside: the way of a wish, the toolset, the files, the checks"),
        "lessons": ("Lessons-for-agents", "Lessons for agents", "Tasks with solutions, for Claude and local agents"),
        "pitfalls": ("Pitfalls", "Pitfalls", "What went wrong once, and what keeps it away"),
        "part": ("Take-part", "Take part", "Give something back, or make it your own"),
    },
}
ROOM = (  # picture, its width in pixels, page, what one is told there
    ("door", 195, "Setup", "The door: come in, and set it up"), ("guard", 257, "Safety", "The guard: how your module stays safe"),
    ("fire", 143, "Local-agent", "The fire: an agent at home, on your own computer"), ("table", 346, "Using-it", "The big table: what people say to it, and what happens then"),
    ("bar", 403, "What-you-can-build", "The bar: what would you like?"),
)


def signs(beam, url):
    """Four signs on one beam, each a link. On a phone they are taller, with larger letters. url: of the repository, for Home has another address than all other
    pages, and GitHub only mends the address of a picture's own, not that of its version for phones"""
    tall = lambda name: f'<source media="(max-width: 600px)" srcset="{url}/wiki/images/sign_{name}_tall.webp">' if url else ""
    return "".join(f'[<picture>{tall(name)}<img src="images/sign_{name}.webp" alt="A wooden sign: {words}" title="{about}" width="25%"></picture>]({page})' for name, (page, words, about) in SIGNS[beam].items())


def room():
    """The inn itself, by the fire, in five moving parts that each lead somewhere"""
    whole = sum(part[1] for part in ROOM)
    return "".join(f'[<img src="images/tavern_{name}.webp" alt="{about}" title="{about}" width="{wide / whole:.4%}">]({page})' for name, wide, page, about in ROOM)


# ---- drawn here: headers and cards -----------------------------------------------------------------------
WORDS = 'font-family="Palatino Linotype,Palatino,Book Antiqua,Georgia,serif"'
STILL = "<style>@media (prefers-reduced-motion:reduce){*{animation:none!important}}@keyframes flicker{0%,100%{opacity:.75}18%{opacity:.95}31%{opacity:.68}52%{opacity:1}70%{opacity:.8}84%{opacity:.93}}@keyframes flame{0%,100%{transform:scale(1,1)}25%{transform:scale(.88,1.1) skewX(3deg)}55%{transform:scale(1.06,.94) skewX(-3deg)}80%{transform:scale(.94,1.06)}}@keyframes drift{0%,100%{transform:translateX(-14px)}50%{transform:translateX(14px)}}.glow{animation:flicker 3.1s infinite}.flame{animation:flame 1.7s infinite;transform-box:fill-box;transform-origin:50% 100%}.north{animation:drift 19s ease-in-out infinite}</style>"

def icon(x, y, size, sign):
    return (f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="middle" dominant-baseline="central" '
            f'font-family="Segoe UI Emoji,Apple Color Emoji,Noto Color Emoji,sans-serif">{sign}</text>')

def planks(w, h, many, seed):
    """Boards one above the other, each of another brown, with grain and nails"""
    tall, out = h / many, []
    for n in range(many):
        shade = ("#4a2413", "#3f1e10", "#532a17", "#45210f")[(n + seed) % 4]
        out.append(f'<rect y="{n * tall:.1f}" width="{w}" height="{tall:.1f}" fill="{shade}"/><rect y="{n * tall:.1f}" width="{w}" height="1.5" fill="#8a5230" opacity=".55"/><rect y="{(n + 1) * tall - 2:.1f}" width="{w}" height="2" fill="#140803" opacity=".8"/>')
    return "".join(out) + f'<rect width="{w}" height="{h}" filter="url(#g)"/>'

def window(x, y, w, h):
    """A window with leaded panes, and northern lights outside"""
    lead = "".join(f'<path d="M{x + k * w / 4:.0f} {y}L{x + (k + 3) * w / 4:.0f} {y + h}M{x + k * w / 4:.0f} {y + h}L{x + (k + 3) * w / 4:.0f} {y}"/>' for k in range(-2, 4))
    stars = "".join(f'<circle cx="{x + (i * 37 + 11) % w}" cy="{y + (i * 23 + 7) % int(h * .6)}" r="{.6 + i % 3 * .3:.1f}"/>' for i in range(12))
    return (f'<clipPath id="w"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath><rect x="{x - 9}" y="{y - 9}" width="{w + 18}" height="{h + 18}" rx="3" fill="#2a130a" stroke="#6b3a20" stroke-width="2"/>'
            f'<g clip-path="url(#w)"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#n)"/><g fill="#fff" opacity=".8">{stars}</g>'
            f'<path class="north" fill="url(#a)" d="M{x - 20} {y + h * .3:.0f}q{w * .2:.0f} {-h * .3:.0f} {w * .45:.0f} 0t{w * .45:.0f} {-h * .05:.0f}t{w * .4:.0f} 0v{h * .42:.0f}q{-w * .2:.0f} {h * .12:.0f} {-w * .4:.0f} 0t{-w * .45:.0f} {h * .02:.0f}t{-w * .45:.0f} 0z"/>'
            f'<path fill="#0b1418" d="M{x} {y + h}v{-h * .16:.0f}q{w * .25:.0f} {-h * .16:.0f} {w * .5:.0f} 0t{w * .5:.0f} {-h * .04:.0f}v{h * .2:.0f}z"/><g stroke="#1b120c" stroke-width="2.4" fill="none">{lead}</g></g>')

def lantern(x, y):
    """Hanging from the beam, with a flame that flickers"""
    return (f'<circle class="glow" cx="{x}" cy="{y + 24}" r="120" fill="url(#l)"/><path d="M{x} 0V{y}" stroke="#17100c" stroke-width="3"/><path d="M{x - 13} {y + 8}L{x} {y - 4}L{x + 13} {y + 8}Z" fill="#241811" stroke="#5c4028"/>'
            f'<rect x="{x - 11}" y="{y + 8}" width="22" height="32" fill="#ffb347" opacity=".28"/><path class="flame" d="M{x} {y + 14}c7 9 6 14 5 17q-5 6 -10 0c-1 -3 -1 -8 5 -17z" fill="#ffd36b"/><path class="flame" d="M{x} {y + 22}c4 5 3 8 2.500 10q-2.500 3 -5 0c-.5 -2 -.5 -5 2.500 -10z" fill="#fff6cf"/>'
            f'<path d="M{x - 12} {y + 8}V{y + 40}M{x + 12} {y + 8}V{y + 40}M{x - 15} {y + 41}H{x + 15}M{x - 13} {y + 8}H{x + 13}" stroke="#1d1410" stroke-width="3.500"/>')

DEFS = ('<defs><filter id="g" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".005 .19" numOctaves="4" seed="{seed}"/><feColorMatrix values="0 0 0 0 .06 0 0 0 0 .02 0 0 0 0 .005 0 0 0 -2.1 1.25"/></filter>'
        '<linearGradient id="n" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#0b0f2c"/><stop offset="1" stop-color="#24306c"/></linearGradient>'
        '<linearGradient id="a" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#7b5cc4" stop-opacity="0"/><stop offset=".35" stop-color="#7b5cc4" stop-opacity=".75"/><stop offset=".7" stop-color="#2fd49a" stop-opacity=".95"/><stop offset="1" stop-color="#2fd49a" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="t" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#ffe9b8"/><stop offset=".55" stop-color="#f0c069"/><stop offset="1" stop-color="#c98a33"/></linearGradient>'
        '<linearGradient id="b" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#7a4325"/><stop offset=".3" stop-color="#4f2814"/><stop offset="1" stop-color="#241008"/></linearGradient>'
        '<radialGradient id="l"><stop offset="0" stop-color="#ffb54a" stop-opacity=".62"/><stop offset=".45" stop-color="#ff9a2e" stop-opacity=".2"/><stop offset="1" stop-color="#ff8a1e" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="p" cx=".35" cy=".3"><stop offset="0" stop-color="#f6d58c"/><stop offset=".6" stop-color="#b9802f"/><stop offset="1" stop-color="#5f3a12"/></radialGradient>'
        '<filter id="s" x="-5%" y="-20%" width="110%" height="150%"><feDropShadow dx="1.500" dy="2.500" stdDeviation="1.500" flood-color="#000" flood-opacity=".85"/></filter></defs>')

def wall(width, height, body, label, many=4):
    w, h, seed = width, height, zlib.crc32(label.encode()) % 97
    beam = lambda y, tall: f'<rect y="{y}" width="{w}" height="{tall}" fill="url(#b)"/><rect y="{y}" width="{w}" height="{tall}" filter="url(#g)" opacity=".7"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">{STILL}{DEFS.format(seed=seed)}<clipPath id="c"><rect width="{w}" height="{h}" rx="8"/></clipPath>'
            f'<g clip-path="url(#c)">{planks(w, h, many, seed)}{beam(0, 13)}{beam(h - 13, 13)}{body}</g></svg>\n')

def plate(x, y, r, sign):
    nails = "".join(f'<circle cx="{x + dx * r * .8:.1f}" cy="{y + dy * r * .8:.1f}" r="2.200" fill="#3a220c"/>' for dx, dy in ((-.75, -.75), (.75, -.75), (-.75, .75), (.75, .75)))
    return f'<g filter="url(#s)"><circle cx="{x}" cy="{y}" r="{r}" fill="url(#p)"/><circle cx="{x}" cy="{y}" r="{r * .8:.1f}" fill="#2b1409" stroke="#7b4d1c" stroke-width="1.500"/></g>{icon(x, y + 2, r * 1.02, sign)}'

def header(sign, title, about):
    """A wall of the inn with a page's name on it, a lantern, and a window with the northern lights"""
    size = 42 if len(title) < 26 else 34 if len(title) < 33 else 28
    lines = [about]
    if len(about) > 62:
        cut = about.rfind(" ", 0, len(about) // 2 + 9); lines = [about[:cut], about[cut + 1:]]
    up = 72 if len(lines) == 1 else 62
    said = "".join(f'<text x="157" y="{up + 34 + n * 25}" font-size="{21 if len(lines) == 1 else 19}" fill="#f4e4cb" {WORDS}>{escape(line)}</text>' for n, line in enumerate(lines))
    return wall(1000, 150, lantern(792, 22) + window(850, 28, 122, 92) + plate(82, 76, 50, sign)
                + f'<text x="155" y="{up}" font-size="{size}" font-weight="700" fill="url(#t)" filter="url(#s)" {WORDS}>{escape(title)}</text>' + said, f"{title}: {about}")

def card(sign, title):
    """A board that leads to a page"""
    size = 26 if len(title) < 20 else 22 if len(title) < 27 else 19 if len(title) < 32 else 16
    return wall(360, 130, f'<circle class="glow" cx="180" cy="52" r="105" fill="url(#l)"/>' + plate(180, 54, 32, sign)
                + f'<text x="180" y="108" font-size="{size}" font-weight="700" text-anchor="middle" fill="url(#t)" filter="url(#s)" {WORDS}>{escape(title)}</text>', title, 3)

# ---- the search bar: drawn, for GitHub runs nothing in a wiki. It leads to GitHub's own search in this wiki -----------
BARS = {"search_wide": (1000, 92, 24, "Search this wiki: ships, shops, a door that stays shut ..."), "search_side": (260, 48, 15, "Search this wiki ...")}
SHADES = {"light": ("#c9925a", "#a96f3c", "#fbf0d9", "#6b4a2c"), "dark": ("#3f1e10", "#241008", "#2b1a10", "#e8cfa4")}  # wood above and below, the field, its words


def search(kind, shade):
    """A field to type into, in a frame of wood, with a looking glass of brass. kind: of BARS"""
    (w, h, size, words), (above, below, field, ink) = BARS[kind], SHADES[shade]
    pad = h // 6
    r = (h - 2 * pad) * .24
    x = w - pad - r * 2.4
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Search this wiki">'
            f'<linearGradient id="o" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="{above}"/><stop offset="1" stop-color="{below}"/></linearGradient>'
            f'<rect width="{w}" height="{h}" rx="10" fill="url(#o)"/><rect x="{pad}" y="{pad}" width="{w - 2 * pad}" height="{h - 2 * pad}" rx="{(h - 2 * pad) / 2:.0f}" fill="{field}" stroke="#d9a44e" stroke-width="2"/>'
            f'<text x="{pad + h * .34:.0f}" y="{h / 2 + size * .36:.0f}" font-size="{size}" font-style="italic" fill="{ink}" opacity=".85" {WORDS}>{escape(words)}</text>'
            f'<g fill="none" stroke="#d9a44e" stroke-width="{max(2.5, r * .36):.1f}" stroke-linecap="round"><circle cx="{x:.1f}" cy="{h / 2 - r * .2:.1f}" r="{r:.1f}"/><path d="M{x + r * .72:.1f} {h / 2 + r * .52:.1f}l{r * .8:.1f} {r * .8:.1f}"/></g></svg>\n')


def bars():
    """{file name in the wiki's images folder: svg}"""
    return {f"{kind}_{shade}.svg": search(kind, shade) for kind in BARS for shade in SHADES}


def live(url):
    """The page that answers while one types: GitHub runs no program in a wiki, so it lies beside it (workflow wiki.yml puts it out). url: of the repository, or "" """
    owner, _, name = url.removeprefix("https://github.com/").partition("/")
    return f"https://{owner}.github.io/{name}/" if name else "Find-it"


def bar(url, kind):
    """The bar as a link, in the colours of who looks. url: of the repository, or "": then it leads to the page with all topics"""
    there = f"{url}/search?type=wikis" if url else "Find-it"
    dark = f'<source media="(prefers-color-scheme: dark)" srcset="{url}/wiki/images/{kind}_dark.svg">' if url else ""
    return f'[<picture>{dark}<img src="images/{kind}_light.svg" alt="A search bar: search this wiki" width="100%"></picture>]({there})'
