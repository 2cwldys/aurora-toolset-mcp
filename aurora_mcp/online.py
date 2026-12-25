"""The only way to the internet, only after the user's yes, and only to the places that this yes is for: see allowed.ONLINE, where libraries add theirs. What goes out are the words that are
looked for, nothing about the user, their computer or their module."""
import urllib.parse
import urllib.request

import allowed

LARGE = 8 * 2**20  # bytes of one answer


def right(url, what):
    """The address, if it is one of ours and nobody can read along"""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in allowed.ONLINE[what].hosts or parts.port not in (None, 443) or parts.username:
        raise ValueError(f"The agent doesn't go to {parts.hostname or 'that address'}")
    return url


class Stay(urllib.request.HTTPRedirectHandler):
    def __init__(self, what):
        self.what = what

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, right(newurl, self.what))


def fetch(url, most=LARGE, *, what, told=None):
    """what: which of allowed.ONLINE. told: a dict that gets the headers of the answer, in small letters"""
    allowed.online(what)
    request = urllib.request.Request(right(url, what), headers={"User-Agent": allowed.ONLINE[what].who, "Accept": "*/*"})
    with urllib.request.build_opener(Stay(what)).open(request, timeout=20) as answer:
        data = answer.read(most + 1)
        if told is not None:
            told.update({name.lower(): value for name, value in answer.headers.items()})
    if len(data) > most:
        raise ValueError("That is too large")
    return data


