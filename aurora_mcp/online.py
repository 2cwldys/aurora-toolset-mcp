"""The only way to the internet: free sounds, and what others know about a fault of the toolset (see pitfalls.py), each only after the user's yes, see allowed.online.
What goes out are the words that are looked for, nothing about the user, their computer or their module. What comes in is only sound, which is read and written anew
before anything uses it, and text, of which a few lines are shown."""
import json
import re
import urllib.error
import urllib.parse
import urllib.request

import allowed

HOSTS = {"sounds": {"api.openverse.org", "commons.wikimedia.org", "upload.wikimedia.org", "freesound.org", "cdn.freesound.org"},
         "faults": {"api.github.com", "nwn.wiki", "forums.beamdog.com"}}
LARGE = 8 * 2**20  # bytes of one sound
WHO = {"sounds": "free-sound-search/1.0", "faults": "toolset-fault-search/1.0"}  # says nothing about anybody
FREE = {"cc0": "CC0", "pdm": "public domain"}  # nobody has to be named
left = {}  # {place: so many searches it still allows today}


def right(url, what="sounds"):
    """The address, if it is one of ours and nobody can read along"""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in HOSTS[what] or parts.port not in (None, 443) or parts.username:
        raise ValueError(f"The agent doesn't go to {parts.hostname or 'that address'}")
    return url


class Stay(urllib.request.HTTPRedirectHandler):
    def __init__(self, what):
        self.what = what

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, right(newurl, self.what))


def fetch(url, most=LARGE, what="sounds"):
    allowed.online(what)
    request = urllib.request.Request(right(url, what), headers={"User-Agent": WHO[what], "Accept": "*/*"})
    with urllib.request.build_opener(Stay(what)).open(request, timeout=20) as answer:
        data = answer.read(most + 1)
        if (more := answer.headers.get("x-ratelimit-available-anon_search", "")).isdigit():
            left["Openverse"] = int(more)
    if len(data) > most:
        raise ValueError("That is too large" + " for a sound" * (what == "sounds"))
    return data


def asked(place, **words):
    answer = json.loads(fetch(f"{place}?{urllib.parse.urlencode(words)}"))
    if "error" in answer:
        raise ValueError(answer["error"])
    return answer


def plain(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>|\.(?:wav|mp3|ogg|oga|flac|aiff?)\b", "", str(text or ""))).strip()[:80]


def openverse(words):
    """The search of WordPress for free pictures and sounds, which knows Freesound and Wikimedia. Without an account it answers ten searches a day"""
    rows = asked("https://api.openverse.org/v1/audio/", q=words, license="cc0,pdm,by", length="shortest,short", source="freesound,wikimedia_audio", page_size=20)["results"]
    return [{"name": plain(row["title"]) or words, "by": plain(row.get("creator")) or "somebody unknown", "free": row["license"] in FREE, "page": row["foreign_landing_url"],
             "license": FREE.get(row["license"]) or f"CC {row['license'].upper()} {row.get('license_version') or ''}".strip(), "from": "Freesound" if row["source"] == "freesound" else "Wikimedia Commons",
             "url": as_mp3(row["url"]), "seconds": (row.get("duration") or 5000) / 1000} for row in rows if row.get("url") and row["license"] in (*FREE, "by")]


def commons(words):
    """Wikimedia Commons itself"""
    answer = asked("https://commons.wikimedia.org/w/api.php", action="query", format="json", generator="search", gsrnamespace=6, gsrlimit=20, gsrsearch=f"{words} filetype:audio",
                   prop="videoinfo", viprop="url|size|extmetadata", viextmetadatafilter="LicenseShortName|Artist")
    out = []
    for row in sorted(answer.get("query", {}).get("pages", {}).values(), key=lambda row: row.get("index", 0)):
        info = (row.get("videoinfo") or [{}])[0]
        meta = {key: plain(value.get("value")) for key, value in (info.get("extmetadata") or {}).items()}
        license, free = meta.get("LicenseShortName", ""), re.match(r"public domain|cc0|pd\b", meta.get("LicenseShortName", ""), re.I)
        if info.get("url") and (free or re.fullmatch(r"CC BY \d\.\d.*", license)):
            out.append({"name": plain(re.sub(r"^File:", "", row["title"])), "by": meta.get("Artist") or "somebody unknown", "free": bool(free), "license": license, "from": "Wikimedia Commons",
                        "page": info["descriptionurl"], "url": as_mp3(info["url"]), "seconds": info.get("duration") or 5})
    return out


def freesound(words, key):
    """Freesound itself, for users with a key of their own from https://freesound.org/apiv2/apply"""
    rows = asked("https://freesound.org/apiv2/search/text/", query=words, token=key, page_size=20, fields="name,username,license,duration,previews,url,avg_rating",
                 filter='license:("Creative Commons 0" OR "Attribution") duration:[0.1 TO 60]')["results"]
    return [{"name": plain(row["name"]), "by": plain(row["username"]), "free": "zero" in row["license"] or "Commons 0" in row["license"], "page": row["url"], "from": "Freesound",
             "license": "CC0" if "zero" in row["license"] or "Commons 0" in row["license"] else "CC BY" + "".join(f" {n}" for n in re.findall(r"/(\d\.\d)", row["license"])),
             "url": row["previews"]["preview-hq-mp3"], "seconds": row["duration"], "liked": row.get("avg_rating") or 0} for row in rows]


def as_mp3(url):
    """Wikimedia has each of its sounds as .mp3 as well, which every Windows reads"""
    found = re.fullmatch(r"(https://upload\.wikimedia\.org/wikipedia/commons/)(\w/\w\w/)([^/]+)", url)
    return f"{found[1]}transcoded/{found[2]}{found[3]}/{found[3]}.mp3" if found and not url.lower().endswith(".mp3") else url


def search(words, key=""):
    """[{name, by, license, free: nobody has to be named, page, from, url, seconds}] from the first places that have enough"""
    allowed.online()
    found, trouble = [], []
    for name, ask in (*((("Freesound", lambda: freesound(words, key)),) if key else ()), ("Openverse", lambda: openverse(words)), ("Wikimedia Commons", lambda: commons(words))):
        try:
            found += ask()
        except urllib.error.HTTPError as err:
            trouble.append(f"{name} has had enough searches for today" if err.code == 429 else f"{name} answered {err.code}")
        except OSError as err:
            trouble.append(f"{name} can't be reached ({getattr(err, 'reason', '') or type(err).__name__})")
        except (ValueError, KeyError, TypeError):
            trouble.append(f"{name} has no answer right now")
        if len(found) >= 8:
            break
    if trouble and not found:
        raise ConnectionError(". ".join(trouble) + ".")
    return list({row["page"]: row for row in found}.values())
