"""A bank in which players leave gold and things: puts it into a module, reads it back, and takes it away again. bankwords.py understands the sentence, scripts/au_bank.nss does it in the game. All of it are some variables of the module,
the script at two of its events, a talk of its own, and one more question that players can ask each banker"""
import re
from pathlib import Path

from nwn import gff

import module_check
import questing
import shared
from bankwords import Rule
from module_check import variables_of, with_variables

SCRIPT, IF, FILE, TOKEN = "au_bank", "au_bank_if", "module.ifo", 47141
SCRIPTS = Path(__file__).with_name("scripts")
EVENTS = {"Mod_OnPlrChat": "AU_NEXT_BANK_CHAT", "Mod_OnPlrTarget": "AU_NEXT_BANK_AIMS"}  # {event: the variable with the script that stood there before}
TALK, ASKS, NEW = "AU_BANK_TALK", "I want to see my account.", "an old man in a fine dark blue robe"
NAMES = ("Banker", "Bank Clerk", "Bank Teller")
STANDS = "Nothing was changed."


def rule_of(module):
    """The rules that are there, or None"""
    had = variables_of(module.root(FILE))
    return Rule(**{field: int(had.get(f"AU_BANK_{field.upper()}", value)) for field, value in Rule()._asdict().items()}) if "AU_BANK_DAYS" in had else None


def bankers(module):
    """[(area, number)]"""
    return [(area, n) for area in sorted(module.titles) for n, one in enumerate(module.those(area)) if int(variables_of(one).get("AU_BANK", 0))]


def entry_of(module, at):
    return module.those(at[0])[at[1]]


def script_files():
    return {**{name: (SCRIPTS / name).read_bytes().replace(b"\r\n", b"\n") if name.endswith(".nss") else (SCRIPTS / name).read_bytes() for name in (f"{SCRIPT}.nss", f"{SCRIPT}.ncs", f"{IF}.nss", f"{IF}.ncs", f"{SCRIPT}_inc.nss")},
            f"{SCRIPT}.dlg": shared.pages(SCRIPT, IF, TOKEN)}


def ruled(module, rule):
    root = module.root(FILE)
    module.changed.add(FILE)
    for event in EVENTS:
        root.setdefault(event, gff.ResRef(""))
        module_check.taken_out(root, event, SCRIPT)
        if rule:
            module_check.in_front(root, event, SCRIPT)
    with_variables(root, {f"AU_BANK_{field.upper()}": value if rule else None for field, value in (rule or Rule())._asdict().items()})


def serves(module, at):
    """Whoever it is, is a banker from now on"""
    entry = entry_of(module, at)
    if int(variables_of(entry).get("AU_BANK", 0)):
        return
    module.git(at[0], changes=True)
    with_variables(entry, {"AU_BANK": 1, "AU_BANK_WAS": f"Plot={int(entry.get('Plot', 0))}"})
    entry["Plot"] = gff.Byte(1)  # who kills the banker would lock everybody out
    shared.speaks(module, at, shared.says(ASKS, do=SCRIPT, do_values={"opens": "1"}), SCRIPT, TALK, "bank")


def serves_no_more(module, at):
    module.git(at[0], changes=True)
    entry = entry_of(module, at)
    shared.speaks_no_more(module, entry, SCRIPT, TALK)
    was = dict(part.split("=") for part in str(variables_of(entry).get("AU_BANK_WAS", "")).split())
    entry["Plot"] = gff.Byte(int(was.get("Plot", 0)))
    with_variables(entry, {"AU_BANK": None, "AU_BANK_WAS": None})


def off(module):
    for at in bankers(module):
        serves_no_more(module, at)
    ruled(module, None)


# ---- what is told ----------------------------------------------------------------------------------------------------------------
def percent(hundredths):
    return f"{hundredths / 100:g} %"


def often(days):
    return {1: "each day", 7: "each week", 30: "each month"}.get(days, f"every {days} days")


def earned(rule, gold=1000, times=4):
    """What becomes of so much gold after so many times"""
    for _ in range(times):
        gold += (min(gold, rule.most) if rule.most else gold) * rule.interest // 10000
    return gold


def told(module):
    rule, those = rule_of(module), bankers(module)
    names = [f"{questing.name_of(entry_of(module, at))} in {module.titles[at[0]]}" for at in those]
    lines = [f"The bank: {' and '.join(names) or 'nobody'}. Players say \"{ASKS}\"{' All bankers know the same accounts.' if len(those) > 1 else ''}",
             "- Each character has an account of their own. It is still there after a restart, and players say any sum in the chat, unheard by others."]
    lines.append(f"- Gold earns {percent(rule.interest)} {often(rule.days)} of real time{f', on up to {rule.most} gold' if rule.most else ''}: 1000 gold are {earned(rule)} after {4 * rule.days} days. Only what lay there all the time counts." if rule.interest
                 else "- Gold earns nothing there. \"2 % interest a week\" changes that.")
    lines.append(f"- Each player can owe up to {rule.lend} gold, all of their characters together. {f'It grows by {percent(rule.costs)} {often(rule.days)}' if rule.costs else 'It costs them nothing'}." if rule.lend
                 else "- Nobody can borrow. \"players can borrow up to 1000 gold, and it grows by 5 % a week\" changes that.")
    lines.append(f"- Up to {rule.things} things are kept for each character. They click on them in their bag. No bags, nothing cursed, and nothing that belongs to the plot." if rule.things else "- Only gold is kept, no things. What lies there already they still get back.")
    return lines


def looked_over(module):
    """[(area, what is wrong)]"""
    those = bankers(module)
    if rule_of(module) is None:
        return [(at[0], f"{questing.name_of(entry_of(module, at))} is a banker, and the module has no rules for a bank") for at in those]
    root = module.root(FILE)
    out = [("", f"there is a bank, but the script {SCRIPT} doesn't run at {event}: {what}") for event, what in (("Mod_OnPlrChat", "nobody can say a sum of their own"), ("Mod_OnPlrTarget", "nobody can leave things there")) if SCRIPT not in module_check.scripts_of(root, event)]
    if not those:
        out.append(("", "there are rules for a bank, and nobody is the banker"))
    for at in those:
        name, data = shared.talk_of(module, entry_of(module, at))
        if not data or not shared.root_line(data, SCRIPT):
            out.append((at[0], f"{questing.name_of(entry_of(module, at))} is a banker, and nobody can ask them about an account: \"{ASKS}\" isn't in their talk {name or '(none)'}"))
    return out
