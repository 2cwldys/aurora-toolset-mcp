"""look_up(question, where="wiki"): the pages of the wiki about a question, each with its address and with the calls of the tools it needs. So an agent answers "can it do that?" with a link, and knows the call.
It goes by the same list as the search bar (findindex.py), which lies in this copy. The list of the project's search page is the same, only newer: with the user's yes it is read once an hour, and what this copy
doesn't have yet is marked. No word of a question goes out for it."""
import functools
import json
import time

import examples
import findindex
import lookup

SITE = "https://2cwldys.github.io/aurora-toolset-mcp/"
LIVE = SITE + "find/find.json"  # the list, and each page as text lies in SITE/wiki/NAME.md: findindex.site
FRESH = 3600  # seconds
MOST, CALLS = 5, 3  # so many pages are named, and so many calls for each
kept = {}  # {"live": (when it was read, the list)}


@functools.lru_cache(1)
def here():
    return findindex.index()


def right(index):
    """The list as this program knows it. What comes from the net may be anything, so only what has the right form is taken"""
    texts = lambda row, many: isinstance(row, list) and len(row) >= many and all(isinstance(one, str) for one in row[:many])
    rows = [[*(one[:4000] for one in row[:5]), [one for one in (row[5] if len(row) > 5 and isinstance(row[5], list) else ()) if one in examples.takes()]] for row in index["pages"] if texts(row, 5)]
    if not rows:
        raise ValueError("it has no pages")
    return rows


def live(fetch):
    """The pages of the search page. fetch(url) -> bytes, or an error"""
    when, rows = kept.get("live", (0, None))
    if rows is None or time.time() - when > FRESH:
        rows = right(json.loads(fetch(LIVE)))
        kept["live"] = time.time(), rows
    return rows


def best(rows, question, most=MOST):
    """The rows about it, the best first, each page once"""
    finds = [lookup.Find(address, "", f"{title}. {line}", " ".join([title, words, led])) for title, address, line, words, led, _ in rows]
    by, out, search = {row[1]: row for row in rows}, {}, lookup.Search(finds)
    question = search.heard(question)
    question = " ".join(word for word in lookup.telling(question) if lookup.stem(word) in search.known) or question  # the names of the user's own things stand in no page, and would only make all pages fit less
    weighed = [(much * (0.8 if "#" in find.where else 1) * (0.8 if find.where.startswith("Guide-") else 1), find.where) for much, find in search.best(question) if much > 0.3]
    top = max((much for much, _ in weighed), default=0)
    for _, address in sorted((one for one in weighed if one[0] > top / 2), key=lambda one: -one[0]):  # a part counts less than its page, and what is written for agents less than the long page, as in find.js
        page = address.split("#")[0]
        if page not in out:
            out[page] = by[address]
        if len(out) == most:
            break
    return list(out.values())


def page(name, fetch=None):
    """(title, text) of a page by its address, or None. A page that this copy doesn't have is read from the site, if fetch is given"""
    name = name.removeprefix(findindex.WIKI).removeprefix(f"{SITE}wiki/").removesuffix(".md").split("#")[0].strip().replace(" ", "-")
    own = {address.lower(): (one["title"], one["text"]) for address, one in json.loads(findindex.of_now(findindex.state())).items()}
    if name.lower() in own:
        return own[name.lower()]
    if fetch and (row := next((row for row in live(fetch) if row[1].lower() == name.lower()), None)):  # only what the list names, so nothing else is ever asked for
        return row[0], fetch(f"{SITE}wiki/{row[1]}.md").decode("utf-8", "replace")
    return None


def data(question, fetch=None):
    """For a program (aurora://wiki/...): "all" is the whole list, "page NAME" the text of one page, and anything else the pages about it with their calls. fetch: only if the user has allowed the net"""
    if name := question[5:] if question.lower().startswith("page ") else "":
        if not (got := page(name, fetch)):
            raise ValueError(f"The wiki has no page {name!r}. aurora://wiki/all names them all.")
        return {"title": got[0], "url": f"{findindex.WIKI}{name}", "text": got[1]}
    own, newer = right(here()), live(fetch) if fetch else ()
    known, calls = {row[1] for row in own}, examples.of_tools()
    rows = [*own, *(row for row in newer if row[1] not in known)]
    told_of = lambda row: {"title": row[0], "address": row[1], "url": findindex.WIKI + row[1], "about": row[2], "tools": row[5], "newer": row[1] not in known}
    if question.lower() == "all":
        return {"site": SITE, "list": LIVE, "live": bool(fetch), "pages": [told_of(row) for row in rows]}
    return {"question": question, "live": bool(fetch), "pages": [{**told_of(row), "calls": [calls[one] for one in row[5][:CALLS] if one in calls]} for row in best(rows, question)]}


def told(question, newer=(), trouble=""):
    """newer: the rows of the list on the net, or nothing"""
    own = right(here())
    known = {row[1] for row in own}
    found = best([*own, *(row for row in newer if row[1] not in known)], question)
    if not found:
        return f"No page of the wiki is about that. look_up without where looks through all that is known here.{trouble}"
    out, calls = [], examples.of_tools()
    for title, address, line, _, _, tools in found:
        there = address in known
        out.append(f"- {title}: {line.rstrip('.')}. {findindex.WIKI}{address}" + ("" if there else " (NEWER than this copy: what it tells of is here after an update of it)"))
        out += [f"    {calls[one]}" for one in tools[:CALLS] if there and one in calls]
    return "\n".join([*out, *([trouble.strip()] if trouble else [])])
