<!-- study: feature | 🔥 | What keeps a world alive | Land that sides claim, guards for hire, fines and prison, hunger, tasks, people who answer, travel: how City of Winds does it, and what it needs | none | flow_claim.svg -->
# What keeps a world alive

A world is alive when something has changed since yesterday, and somebody did it. This page goes through the systems with which [City of Winds](city_of_winds.md) manages that when no dungeon master is there.

> [!NOTE]
> **Credit: Mithreas** and all who worked on [City of Winds](https://github.com/Mithreas/CoW). Hunger, thefts and the first encounters are by **Gigaschatten,** the traces of blood by **Barking_Mad.** Learned from with the consent of Mithreas, and told in our own words. All names: [CREDITS_CITY_OF_WINDS.txt](../CREDITS_CITY_OF_WINDS.txt).

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_claim_tall.svg">
  <img src="../../../../docs/images/flow_claim.svg" alt="A side claims a mine and posts guards there. Every minute ore comes into its chest, its smiths make weapons of it, and the other side comes to take the mine" width="100%">
</picture>

## Say it like this

| You say | What you get |
|---|---|
| *"Two sides fight over the old mine. Whoever holds it gets the ore"* | A sign to claim it, guards, a chest for each side |
| *"Whoever steals in Millbrook has to pay a fine or goes to prison"* | A fine that grows, guards who know it, a cell |
| *"Tasks that can be done once a day"* | [Writs](../../writs/study/writs.md), made from a sentence |
| *"Ambushes on the road to the mine"* | [Ambushes](../../encounters/study/ambushes.md), made from a sentence |
| *"The innkeeper answers what players write"* | A person who listens for words, or who asks a language model |

## Land that sides claim

| Part | How it is done there |
|---|---|
| **The claim** | A sign in the area. A click takes it for one's side, if nobody of the owner's side is there, neither a player nor a guard. For land without an owner, the wild guards have to be gone |
| **What it gives** | Once a real minute the chest in the hall of each side is **emptied and filled anew:** five of the main thing and two of the other from each area. So nobody can hoard |
| **And honor** | One point for the side, each minute and each area |
| **When all are asleep** | A captain sells guards. They stay until somebody kills them, and are there again after a restart |
| **Why it is good** | Players hurt each other without killing each other. A guard costs gold, not a character |

<details>
<summary><b>A script of our own for the sign</b></summary>

```c
// A sign that claims its area for a side: its OnUsed. The side of a player is the number SIDE on them, that of a guard the number SIDE on the guard.
// Who owns the area is kept in the database, under the tag of the area
void main()
{
    object oPC = GetLastUsedBy();
    int nSide = GetLocalInt(oPC, "SIDE");
    string sArea = GetTag(GetArea(OBJECT_SELF));
    int nOwner = GetCampaignInt("claims", sArea);
    if (!GetIsPC(oPC) || nSide == 0 || nSide == nOwner) return;
    object oOne = GetFirstObjectInArea(GetArea(OBJECT_SELF));
    while (GetIsObjectValid(oOne))
    {
        if (GetObjectType(oOne) == OBJECT_TYPE_CREATURE && !GetIsDead(oOne) && nOwner != 0 && GetLocalInt(oOne, "SIDE") == nOwner)
        {
            FloatingTextStringOnCreature(GetName(oOne) + " still holds this place.", oPC);
            return;
        }
        oOne = GetNextObjectInArea(GetArea(OBJECT_SELF));
    }
    SetCampaignInt("claims", sArea, nSide);
    FloatingTextStringOnCreature("This place is yours now.", oPC);
}
```

</details>

## Fines, guards and prison

| Deed | Fine |
|---|---|
| Murder | 2,000 |
| Attack | 200 |
| Theft, also a lock that was picked | 100, and what the thing is worth |
| Disobedience, such as where one may not be | 50 |

- **Each side has its own list.** Who is hunted in the city is a guest among the elves.
- **From 3,000 on the guards call out** and attack. Below that they only know the face.
- **Whoever stops can pay,** go to a cell for a while, or fight their way out.
- **A disguise helps,** as long as nobody sees through it.
- **Somebody has to see the theft.** A thing that is taken gets the name of its owner, so it can be found and given back.

## The body

| Meter | Goes down | What brings it back |
|---|---|---|
| **Food, water** | Each hour of the game. Heat makes thirsty | Eating and drinking |
| **Rest** | Each hour | Sleep, in an inn at any time, elsewhere only below half |
| **Stamina** | Running, some blows, each spell of a wizard | Sleep |
| **Favor of the gods** | Slowly, always | Prayer and deeds. The only one that may be empty |

Below nothing the abilities sink, and at -100 % one dies. **In a tavern nothing goes down.** That is the trick: whoever is hungry sits down with others.

## Getting better by doing something else than killing

- **Each area, passage and kind of monster gives experience once,** when a character sees it for the first time: 25 for an area, 150 for a kind of monster.
- **It goes into a pool,** and each hour about a tenth of it is paid out, 500 at most, in a tavern 1,000. So sitting and talking is worth as much as hunting.
- **Crafting pays into the same pool,** most of all for the first piece of each kind.

## Tasks without a dungeon master

Each side has somebody who gives tasks, drawn from a table: fetch, kill, carry a message, help another one, walk a patrol, thin out a kind of animal, find out which of five people is a spy. Each has a span of levels, and some can be done again each day for less. People who are needed for a task only appear when somebody has it. Ours are the [writs](../../writs/study/writs.md) and the [quests](../../campaigns/study/quests.md).

## Secrets, traces and people who answer

- **To investigate:** whoever writes a word beside a statue is told what is known of it, in up to three steps. **No dice:** search and lore have to be high enough, both. So asking twice doesn't help, but coming back later does.
- **Who was here?** A guard can tell whom they saw. Blood on the ground tells what kind of weapon it was, and somebody can wash it away.
- **To study in a library** gives a little experience and now and then an old document.
- **People who answer:** some listen for words that are written. City of Winds also began to ask a **language model on the same computer,** through NWNX and Ollama.

> [!TIP]
> For a model that answers as a person: keep it short (45 tokens there), send only what this person can know, never wait for it in the script, since the answer comes as an event later, and take the quotation marks out of what players wrote before it goes into the request.

## Travel, weather and small things

| | How |
|---|---|
| **Caravans and ships** | A ticket is bought, and at the departure all who have one and are there travel together. They talk on the way |
| **Town criers** | A player pays, and the crier calls the sentence each minute, for hours. Twenty times the price, and the criers of all towns call it |
| **Weather** | Three numbers from 1 to 10: heat, wetness, wind. The next ones come after 11 hours less the wind. A storm can throw fighters down, lightning strikes seldom |
| **Ten deaths** | Only a death by another player counts, and not where fighting is expected. After ten the character is gone |
| **A reward for the end** | Whoever gives up an old character gets something for the next one |

## Step by step

1. **Choose two sides** and give each a hall with a chest.
2. **One area between them** with what both need: ore, wood, herbs. Not more than one at first.
3. **The sign,** and the owner written down in the database.
4. **The chest is filled** by the heartbeat of the module, once a minute, only if somebody is in the game.
5. **Guards for hire** at a captain, dear enough that nobody buys them each evening.
6. **A notice** that says who owns what, and who lost it last night.
7. **Look after a week who always wins,** and give the other side a reason: a shorter way, cheaper guards.

<div align="center">
<img src="../../../../docs/images/patrols_village.webp" alt="A village in which guards walk their round" width="90%">
</div>

*Guards who walk their round come from a sentence, too: see [Patrols](../../waypoints/study/patrols.md).*

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| The chest is full for a moment, then empty | `DestroyObject` only works when the script is over, and takes the new stacks with it | Clear first, and fill 0.1 seconds later with `DelayCommand` |
| The mine changes its owner while everybody sleeps | Nobody was there to hold it | Guards for hire, or claims only while somebody of the owner's side is in the game |
| The rich side gets richer | It has the ore, so it has the swords | A chest that is emptied. More mines cost more guards |
| Guards attack the whole group | The game changes the feeling of the faction, not only for one | Feelings for one player, and a fine that belongs to that character |
| Everybody has the numbers of somebody else in the talk | `SetCustomToken` is the same for all players | Keep the text on the player, and set it in the condition script of that very line |
| "Too many instructions" once a month | All taxes and all homes in one script | A few at a time, each with a `DelayCommand` of its own |
| People log in only to eat | Hunger goes too fast | A meal for each two hours of play. And nothing goes down in the tavern |
| A person says what they can't know | The model got no limits | Tell it who it is, what it knows and what it never says. Five sentences |

## For agents

```python
guide("study cow_alive")
make_writs(what="the captain has three jobs once a day: ...")
use_ready_part(what="Millbrook becomes a settlement: a mayor, 10 % tax")
make_script(name="claim_mine", code="...")
```

- **First what a tool makes:** writs, ambushes, patrols, settlements, shops. For the rest write a script with the user.
- **Claimed land:** the script above for the sign. For the chest one script at the heartbeat of the module that counts to ten, a waypoint in each area with the two blueprints as variables, and `GetCampaignInt` for the owner.
- **Sides:** a number on the character, set again at each login from the database. Between players feelings have to be set again as well, with `SetPCDislike`.
- **Fines:** a number for each side in the database of the character. The guards look at it in OnPerception, and speak before they strike.
- **Where it stands there:** `inc_resource`, `resource_claim`, `zdlg_mercenaries`, `inc_perspeople`, `inc_crime`, `inc_state`, `inc_adv_xp`, `inc_randomquest`, `inc_weather`, `inc_caravan`, `inc_criers`, `inc_aichat`.
