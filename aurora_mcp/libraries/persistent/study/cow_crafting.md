<!-- study: feature | ⚒️ | Crafting for a persistent world | From the ore in the rock to the sword: chances, levels, tools, improving a thing, and a bench of our own to begin with | none | flow_crafting.svg -->
# Crafting for a persistent world

Whoever makes swords has a reason to come back tomorrow. This page tells how crafting works in [City of Winds](city_of_winds.md): with the numbers, with what is clever about it, and with a small bench of our own that you can put into any module today.

> [!NOTE]
> **Credit: David Bobeck (Festyx)** wrote Craftable Natural Resources, on which these crafts stand, with **Gary Corcoran** and others. **Mithreas** and all who worked on [City of Winds](https://github.com/Mithreas/CoW) made it their own, and **Cara** wrote many of its recipes. Learned from with the consent of Mithreas, and told in our own words. All names: [CREDITS_CITY_OF_WINDS.txt](../CREDITS_CITY_OF_WINDS.txt).

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_crafting_tall.svg">
  <img src="../../../../docs/images/flow_crafting.svg" alt="Ore is broken out of the rock, the forge makes ingots of it, the anvil makes parts, parts of several crafts become a sword, and at last the sword is improved" width="100%">
</picture>

## Say it like this

| You say | What you get |
|---|---|
| *"A smith's bench at which players make swords from iron and leather"* | The bench below, with your recipes |
| *"An ore vein beside the pond that gives iron ore, 40 %"* | Made with [the ready parts](persistent.md) of your module, if it has them |
| *"How likely is it that a smith of level 5 makes this?"* | The table below |
| *"Three crafts that need each other"* | A plan: who makes what, and who needs it |
| *"The builders' trade needs all of them"* | [Houses that players build](building.md), made from a sentence |

## From the rock to the sword

| Step | What happens | Numbers there |
|---|---|---|
| **1. Gather** | One strikes at the rock with a pickaxe until a piece breaks off. Trees with an axe, clay with a shovel, plants by hand, hides with a knife | A second piece in 20 of 100 cases |
| **2. The rock is used up** | Seldom, and not for long | 1 of 100. It is back after 60 minutes, a plant after 15 |
| **3. Make it useful** | Ore becomes ingots, wood becomes boards, hides become leather. This nearly always works | The forge burns a piece of coal each minute |
| **4. Parts** | A blade, a handle, plates, rings, padding | From level 1 to 3 on |
| **5. The thing** | Parts of **several** crafts together: a shield needs wood, armor needs cloth | Up to level 20 |
| **6. Improve it** | Properties are added to a finished thing | See below |
| **Tools break** | Now and then, so somebody has to make tools, too | 1 of 500 |

<div align="center">
<img src="../../../../docs/images/shop_smithy.webp" alt="A smithy with an anvil, a forge and its owner" width="90%">
</div>

*A smithy is made with a sentence. The bench goes beside the anvil.*

## Does it work?

There is one throw of a die with twenty sides. What it has to reach:

> **18 + 2 x (level of the recipe - level of the crafter) - half of the ability**

The ability is the score and its bonus together, 14 counts as 16. Each craft asks for two of them, half and half: a weaponsmith for strength and dexterity, a tailor for dexterity and intelligence. With an ability of 14 that means:

| The recipe is ... | It works in | Experience for it |
|---|---|---|
| 6 levels above | never | |
| 5 levels above | 5 of 100 | 1.9 times what stands in the recipe |
| 2 levels above | 35 | 1.3 times |
| **as high as the crafter** | **55** | **0.9 times** |
| 2 levels below | 75 | 0.5 times |
| 4 levels below | 95 | 0.1 times |
| 5 levels below | always | nothing |

- **What is hard teaches more.** So nobody makes three hundred daggers.
- **A failure teaches, too:** three times the own level. Bad luck is not a lost evening.
- **The first piece of each kind** gives experience for the character, ten times its level. So people try everything once.
- **Potions don't help:** the ability counts as the character was born with it.

## How long does it take?

| Level | 2 | 3 | 5 | 10 | 15 | 20 |
|---|---|---|---|---|---|---|
| Experience for it | 250 | 500 | 1,750 | 9,250 | 23,000 | 43,000 |

Recipes there give ten for each level. That makes **about 35 attempts for each level** from the third on, always the same, and about 650 to the top. We counted that with an ability of 14 and recipes as high as the crafter.

**One at a time.** Mithreas left out a way to make many at once, on purpose: material is plentiful, time is what is short. Half a minute at the anvil, and somebody comes by for a talk.

## Improving a thing

A crafted sword can do nothing special. What it can do is added afterwards, for gold:

> **What it costs = the usual worth x 5 / (material x skill)**

| Material | Good for the work of a smith | Good for magic |
|---|---|---|
| Bronze, hide | 2 | 1 |
| Iron, leather | 3 | 1 |
| Silver, ironwood | 2 | 2 |
| Gold, silk | 1 | 3 |
| Steel | 4 | 1 |
| Mithril | 4 | 3 |

- **Skill** is the level, the bonus of the ability, and up to 7 for a gem that is set in it. At least 3.
- **So it isn't gold alone that makes a good sword,** but steel, a master and a ruby. With skill 15 and steel a property costs a twelfth.
- **What is the work of a smith?** Attack, damage of a blade, keen, armor. **What is magic?** Abilities, fire and ice, saves, resistance, light. Each belongs to another craft, so the smith needs the mage.

## Step by step

1. **Three crafts, not ten:** smith, carpenter, tailor.
2. **Ten recipes for each,** from level 1 to 10. More only when somebody has reached the end.
3. **Let each finished thing need a part of another craft.** That one rule makes a market.
4. **Two places to gather,** one safe and poor, one dangerous and rich.
5. **Set up the bench** below, one for each craft.
6. **Something that uses things up:** tools that break, food, arrows, [houses](building.md). Without it everybody has everything after a month.
7. **Make it yourself once,** from the rock to the sword, and take the time.

<details>
<summary><b>A bench of our own: one script for each craft and each recipe</b></summary>

It is the OnClosed of a chest. Recipes are variables on it, so a new one needs no script. Experience is kept in the database of the game, no NWNX.

```c
// A bench for one craft: its OnClosed. The bench is a placeable with an inventory.
// Variables on it: CRAFT (text, "smith"), ABILITY (number, 0 strength to 5 charisma), and for each recipe
// MAKES_1 (blueprint), NEEDS_1 ("iron_ingot:2,leather:1", tags), LEVEL_1 (1 to 20), then MAKES_2 and so on
int LevelOf(int nXP)
{
    int n = 1;
    while (n < 20 && nXP >= 250 * (1 + n * (n - 1) / 2)) n++;
    return n;
}

// How much is there of each thing in "tag:number,tag:number"? With bTake they are used up
int Enough(string sNeeds, int bTake)
{
    while (sNeeds != "")
    {
        int nEnd = FindSubString(sNeeds + ",", ",");
        string sOne = GetSubString(sNeeds, 0, nEnd);
        sNeeds = GetSubString(sNeeds, nEnd + 1, 999);
        int nColon = FindSubString(sOne, ":");
        string sTag = GetSubString(sOne, 0, nColon);
        int nLeft = StringToInt(GetSubString(sOne, nColon + 1, 9));
        object oItem = GetFirstItemInInventory();
        while (nLeft > 0 && GetIsObjectValid(oItem))
        {
            if (GetTag(oItem) == sTag)
            {
                int nStack = GetItemStackSize(oItem);
                if (bTake && nStack > nLeft) SetItemStackSize(oItem, nStack - nLeft);
                else if (bTake) DestroyObject(oItem);
                nLeft -= nStack;
            }
            oItem = GetNextItemInInventory();
        }
        if (nLeft > 0) return FALSE;
    }
    return TRUE;
}

void main()
{
    object oPC = GetLastClosedBy();
    if (!GetIsPC(oPC)) return;
    string sCraft = GetLocalString(OBJECT_SELF, "CRAFT");
    int n = 1;
    while (GetLocalString(OBJECT_SELF, "MAKES_" + IntToString(n)) != "" && !Enough(GetLocalString(OBJECT_SELF, "NEEDS_" + IntToString(n)), FALSE)) n++;
    string sMakes = GetLocalString(OBJECT_SELF, "MAKES_" + IntToString(n));
    if (sMakes == "") return; // nothing in it that makes something
    int nLevel = GetLocalInt(OBJECT_SELF, "LEVEL_" + IntToString(n));
    int nXP = GetCampaignInt("crafts", sCraft, oPC);
    int nCraft = LevelOf(nXP);
    int nScore = GetAbilityScore(oPC, GetLocalInt(OBJECT_SELF, "ABILITY"), TRUE); // TRUE: no potion helps
    int nNeeds = 18 + 2 * (nLevel - nCraft) - (nScore + (nScore - 10) / 2) / 2;
    if (nNeeds > 20)
    {
        SendMessageToPC(oPC, "This is too hard for you yet.");
        return; // before anything is used up
    }
    Enough(GetLocalString(OBJECT_SELF, "NEEDS_" + IntToString(n)), TRUE);
    int nRoll = d20();
    int nGain = 3 * nCraft;
    if (nRoll >= nNeeds)
    {
        CreateItemOnObject(sMakes, oPC);
        nGain = nNeeds > 1 ? nLevel * (nNeeds - 1) : 0;
    }
    SetCampaignInt("crafts", sCraft, nXP + nGain, oPC);
    SendMessageToPC(oPC, (nRoll >= nNeeds ? "Made. " : "It went wrong. ") + "Rolled " + IntToString(nRoll) + ", needed " + IntToString(nNeeds) + ". Experience as a " + sCraft + ": " + IntToString(nXP + nGain) + ", level " + IntToString(LevelOf(nXP + nGain)) + ".");
}
```

</details>

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| "Too many instructions", and the material is gone | A loop never ends. For recipes that need a spell, one loop in the scripts of July 2025 counts down where it should count up | Read each loop once more. The one for spells: `n++`, not `n--` |
| A named sword became an ordinary one | The stack was destroyed and made anew from its blueprint | `SetItemStackSize`, and never make anew what players had |
| Material is gone, and nothing was made | It was taken before it was clear whether it can work at all | First ask, then take, then throw the die |
| The server stands still for a minute at the start | Hundreds of recipes are written into variables | Only those of a bench when it is used for the first time. Or variables on the bench |
| All have level 20 after a week | Easy recipes give as much as hard ones | The table above |
| Nobody buys anything | Everybody can do everything | One craft up to level 20 for each character, the others to 10 |
| The rock never comes back | Its `DelayCommand` ended with the rock itself | An invisible thing that stays there counts the time |
| A second player gets the sword | Both used the bench at the same time | Give it to whoever closed it, or lock the bench as long as somebody works |

## For agents

```python
guide("study cow_crafting")
make_script(name="bench_smith", code="...")   # the bench above
make_item(what="an iron ingot, a plain bar of iron, tag iron_ingot")
make_shop(what="the smith sells pickaxes, coal and leather")
```

- **Ask in one message:** how many players, which crafts, whether Gigaschatten or another crafting system is in the module. If it is, use that one: `use_ready_part("what does this module have?")`.
- **The bench is a chest,** usable, with an inventory, and this script as its OnClosed. Set `CRAFT`, `ABILITY`, `MAKES_1`, `NEEDS_1`, `LEVEL_1` and so on as variables. `NEEDS_1` takes tags, `MAKES_1` a blueprint.
- **Two abilities:** take the mean of both scores in the script.
- **For the builders' trade** the names decide: whatever has wood, stone, iron, cloth, mortar, glass or food in its name counts at a building site.
- **Give the player the numbers** in the message, as the bench does. Who knows why it failed tries again.
- **Where it stands there:** `cnr_recipe_utils` for all of it, `cnr_config_inc` for the settings, `cnr_trade_init` for the levels, one script for each bench such as `cnranvilwpniro`, and `inc_craft` for improving.
