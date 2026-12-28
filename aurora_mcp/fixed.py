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


def refused(entry, title, names):
    """Why it can't have these settings now, or "". names: those that are asked for, in small letters without spaces"""
    names = {*names}
    if not is_so(entry) or not MOVES & names or {*CALLED} & names:
        return ""
    return f'{title} is fixed in place: somebody wants it to stay as it stands. If the user wants it moved nevertheless, {{"Fixed in Place": false}} lets it go. Nothing was changed.'


def let_go(entry):
    """Another one like it, or its blueprint, is not fixed itself"""
    if is_so(entry):
        with_variables(entry, {MARK: None})
    return entry
