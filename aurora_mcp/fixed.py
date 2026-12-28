"""What somebody has fixed in place stays there: no hand and no agent moves, turns, sizes or takes it away until it is let go. The mark is a variable of the thing itself, so it is in the module and counts for
everybody who works on it, and the game never looks at it. Engine."""
from module_check import variables_of, with_variables

MARK = "AU_FIXED"
CALLED = ("fixedinplace", "fixed", "heldinplace", "lockedinplace")  # what the setting may be called, without its spaces
MOVES = {"x", "y", "z", "facing", "nextto", "scale", "tilt", "remove", "takeaway", "delete", "corners", "outline", "polygon", "arrange", "translationx", "translationy", "translationz", "rotationx", "rotationy", "rotationz"}


def is_so(entry):
    return bool(variables_of(entry).get(MARK))


def put(entry, title, on):
    with_variables(entry, {MARK: 1 if on else None})
    return f"{title} is fixed in place" if on else f"{title} can be moved again"


def meant(on):
    return str(on).strip().lower() in ("true", "yes", "1", "on")


def refused(entry, title, values):
    """Why it can't have these settings now, or "". values: {name in small letters without spaces: what is asked for}. One that is let go in the same call can be moved in it"""
    if not is_so(entry) or not MOVES & values.keys() or any(name in values and not meant(values[name]) for name in CALLED):
        return ""
    return f'{title} is fixed in place: somebody wants it to stay as it stands. If the user wants it moved nevertheless, {{"Fixed in Place": false}} lets it go. Nothing was changed.'


def let_go(entry):
    """Another one like it, or its blueprint, is not fixed itself"""
    if is_so(entry):
        with_variables(entry, {MARK: None})
    return entry
