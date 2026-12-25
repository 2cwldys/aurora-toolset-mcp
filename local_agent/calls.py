"""Reads a tool call that a small model wrote with a slip in it.

Small models sometimes write <=new_area> or <new_area> where <function=new_area> belongs. Ollama refuses such an answer as a whole
("expected element type <function> but have <parameter>"), though what the model wants is plain to see. This reads it from the model's own words,
which Ollama passes on beside its answer. What is not plain is not guessed: then the model is asked again.
"""
import ast
import json
import re

FORM = "<tool_call> <function=NAME> <parameter=KEY> value </parameter> </function> </tool_call>"
REMINDER = f"\n- Every tool call has exactly this form, with <function=NAME> first: {FORM}"
MARK = re.compile(r"</?tool_call>|<function\b|</function>|<parameter\b|</parameter>")
REFUSED = re.compile(r"element type|XML syntax|call to tool|tool call|invalid character|unexpected (?:end|EOF)|unmarshal|pars(?:e|ing)", re.I)
CLOSED = re.compile(r"\s*</\s*[\w=.-]*\s*>")
WORD = r"[\"']?([A-Za-z_][\w.-]*)[\"']?"
FUNCTION = re.compile(rf"\s*<\s*function\s*(?:name)?\s*[=:]\s*{WORD}\s*/?\s*>?")
PARAMETER = re.compile(rf"\s*<\s*parameter\s*(?:name)?\s*[=:]\s*{WORD}\s*>?")
VALUE_ENDS = re.compile(r"\s*(?:</\s*(?:parameter|param|function|tool_call)\s*>|<\s*parameter\s*(?:name)?\s*[=:]|<\s*function\s*(?:name)?\s*[=:]|\Z)")


def loose(kinds, names):
    """One of the names with whatever is left of its tag: <=name>, <name>, function=name>, <function name>."""
    names = "|".join(map(re.escape, sorted(names, key=len, reverse=True)))
    return re.compile(rf"\s*(?:<\s*(?:{kinds})?\s*(?:name)?|(?:{kinds}))\s*[=:>]?\s*[\"']?({names})[\"']?\s*/?\s*>") if names else re.compile(r"(?!)")


def kinds_of(shape):
    """{"array", "null"}: what a parameter may be"""
    return {kind for one in shape.get("anyOf", [shape]) for kind in ([one["type"]] if isinstance(one.get("type"), str) else one.get("type") or [])}


def begun(text):
    """The list or object that a text starts with, if only closing brackets are left behind it: a small model closes one too many, and does so again each time it is told"""
    value, end = json.JSONDecoder().raw_decode(text)
    if text[end:].strip("]} \n"):
        raise ValueError
    return value


def slip(args, shapes):
    """What is wrong with a list or object that is still a text, in words that help, or \"\""""
    for key, text in args.items():
        if isinstance(text, str) and text.lstrip()[:1] in ("[", "{") and "string" not in (kinds := kinds_of(shapes.get(key, {"type": "string"}))) and kinds & {"array", "object"}:
            try:
                json.loads(text)
            except ValueError as err:
                at = getattr(err, "pos", 0)
                return f"{key} can't be read, so nothing was changed: {getattr(err, 'msg', err)} after {text[max(0, at - 40):at]!r}. Give {key} again, with all its brackets and quotation marks closed, or shorter."
    return ""


def typed(text, shape):
    """The words of one parameter as the tool wants them, by the same rules as Ollama's own reader."""
    text = text.removeprefix("\n").removesuffix("\n")
    kinds = kinds_of(shape)
    plain = text.strip()
    if plain.lower() in ("null", "none") and kinds != {"string"}:
        return None
    if "boolean" in kinds and plain.lower() in ("true", "false"):
        return plain.lower() == "true"
    for kind, sort in (("integer", int), ("number", float)):
        if kind in kinds:
            try:
                return sort(plain)
            except ValueError:
                pass
    if kinds & {"array", "object"}:
        for reader in (json.loads, ast.literal_eval, begun):
            try:
                if isinstance(value := reader(plain), (list, dict)):
                    return value
            except (ValueError, SyntaxError, MemoryError, RecursionError):
                pass
    return text


def from_json(part, shapes):
    """{"name": "look", "arguments": {}}, the form other models use."""
    calls, at = [], part.find("{")
    while at >= 0:
        try:
            asked, at = json.JSONDecoder().raw_decode(part, at)
        except ValueError:
            break
        args = asked.get("arguments", asked.get("parameters", {})) if isinstance(asked, dict) else None
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except ValueError:
                break
        if not isinstance(args, dict) or asked.get("name") not in shapes:
            break
        calls.append((asked["name"], args))
        at = part.find("{", at)
    return calls


def by_keys(args, tools):
    """The only tool that takes all of these, when its name is missing. One alone says too little."""
    fits = [t["name"] for t in tools if len(args) > 1 and args.keys() <= t["parameters"].get("properties", {}).keys()
            and set(t["parameters"].get("required", ())) <= args.keys()]
    return fits[0] if len(fits) == 1 else None


def from_tags(part, tools, shapes):
    names, calls, at = loose("function|invoke|tool|call", shapes), [], 0
    name, args, begun = None, {}, False

    def done():
        """False if nobody can tell which tool this was to be."""
        nonlocal name, args, begun
        found = name or by_keys(args, tools)
        if begun and found:
            calls.append((found, {key: typed(text, shapes.get(found, {}).get(key, {})) for key, text in args.items()}))
        fine, name, args, begun = not begun or bool(found), None, {}, False
        return fine
    while at < len(part):
        keys = loose("parameter|param|arg", shapes.get(name, {}))
        if key := PARAMETER.match(part, at) or begun and keys.match(part, at):
            end = VALUE_ENDS.search(part, key.end())
            begun = True
            args[key[1]] = part[key.end():end.start()]
            at = end.start()
            if closed := re.compile(r"\s*</\s*param(?:eter)?\s*>").match(part, at):
                at = closed.end()
        elif head := FUNCTION.match(part, at) or names.match(part, at):
            if begun and not args and name == head[1]:  # written twice
                at = head.end()
                continue
            if not done():
                break
            name, begun, at = head[1], True, head.end()
        elif closed := CLOSED.match(part, at):
            at = closed.end()
        else:  # words between the tags
            at = part.find("<", at + 1)
            if at < 0:
                break
    done()
    return calls


def read(text, tools, known=()):
    """The calls in a model's own words, as Ollama would give them. tools: what it was given to choose from. known: others it may call by their name.
    Empty if there is nothing plain."""
    tools = [t["function"] for t in tools]
    shapes = {t["name"]: t["parameters"].get("properties", {}) for t in [*(one["function"] for one in known), *tools]}
    text = text.rsplit("</think>", 1)[-1]
    parts = [part.split("</tool_call>")[0] for part in text.split("<tool_call>")[1:]] if "<tool_call>" in text else [text]
    if parts == [text] and not MARK.search(text) and not text.lstrip("` \njson").startswith("{"):
        return []
    found = []
    for part in parts:
        found += from_json(part, shapes) if part.lstrip("` \njson").startswith("{") else from_tags(part, tools, shapes)
    return [{"function": {"name": name, "arguments": args}} for name, args in found]
