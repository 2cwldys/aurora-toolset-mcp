<!-- study: feature | 🖋️ | Worldbuilding by players | Homes, furniture, shops, books, notices, factions and towns of their own: what players may add to a world, how it is kept, and where it ends | none | build_houses.webp -->
# Worldbuilding by players

You build the valley. What happened in it, they build. A tavern that a player opened, a book that somebody wrote about the war, a grave with fresh flowers: that is why people stay for years. This page shows what players can add to a world while it runs, as in [City of Winds](city_of_winds.md), and how to keep it from getting out of hand.

> [!NOTE]
> **Credit: Mithreas** and all who worked on [City of Winds](https://github.com/Mithreas/CoW). Furniture, homes, shops and boards for notices began with **Gigaschatten,** the factions are by **Fireboar** and **Morderon,** after a design by Mithreas. Learned from with the consent of Mithreas, and told in our own words. All names: [CREDITS_CITY_OF_WINDS.txt](../CREDITS_CITY_OF_WINDS.txt).

<div align="center">
<img src="../../../../docs/images/build_houses.webp" alt="Six medieval houses and a stone tower side by side on a meadow" width="90%">
</div>

*Houses that a script can put up while people play. They come with the game.*

## Say it like this

| You say | What you get |
|---|---|
| *"Six plots by the river where players can build houses"* | Made from that sentence, see [Houses that players build](building.md) |
| *"Two store fronts that players can rent"* | Made from that sentence, with a [settlement](settlements.md) |
| *"The door of the mill becomes a home for rent, 500 gold, 7 days"* | Made with [the ready parts](persistent.md) of your module |
| *"A board on which players pin notices"* | A plan and scripts, or the board of a settlement |
| *"What should players be allowed to build?"* | The ladder below |

## What players can add

| What | How it works there | How much |
|---|---|---|
| **Furniture** | An item in the bag becomes a thing in the room, and an item again. With typed commands it is moved, turned and picked up, within 4 yards | 60 in an area |
| **A home** | Bought. A new name, better locks, a trap, keys, open for all or not. It can be sold | A hundredth of its worth each month |
| **A shop** | A front with an own sign, own prices and goods of one's own | 20 things |
| **A notice, a letter, a book** | Written in the game, with title and author. Also without a name | 4 pages of about 500 characters, 35 notices on a board |
| **Copies of a book** | A press takes a blank book, ink, a woodcut and the book | One more each time |
| **The words of the crier** | One gold for each hour, twenty for all towns | An hour or a day |
| **A faction** | Anybody founds one. Ranks, pay, messages to all, and about fifty rights that can be given one by one | As many as they like |
| **A town** | They are elected, set taxes, build stores, banish people | One year in office |
| **The looks of a character** | Description, portrait, outfits that are kept, a disguise | |
| **A grave, a ruin, a stain of blood** | What happened stays to be seen for a while | Until somebody cleans it |

<div align="center">
<img src="../../../../docs/images/ready_home.webp" alt="A taproom: beside the door to a room stands the sign where players pay the rent for it, and beside the bar a chest that keeps what is in it" width="90%">
</div>

*A room for rent and a chest that keeps everything: made with two sentences.*

## The ladder

Give it in steps. Each one shows who can be trusted with the next.

| Step | Who | What | If it goes wrong |
|---|---|---|---|
| **1** | Everybody, from the first day | A notice, a letter, a description | It is taken down |
| **2** | Whoever pays | A home, furniture inside of it | It is theirs alone |
| **3** | Whoever has a trade | A shop, a plot, a house on it | Others see it every day |
| **4** | Whoever has friends | A faction with a hall | It has rules of its own |
| **5** | Whoever is elected | A town, its taxes and its laws | Everybody feels it. So for a year only |
| **6** | Whoever the dungeon masters know | A word in the history, a new area | That is made in the toolset, with them |

## Step by step

1. **Begin with a board for notices** in the middle of the town. It costs you an hour, and it is the first thing that players fill.
2. **Then homes,** few of them, so that an address is worth something.
3. **Furniture only inside at first.** On the street it stands in the way.
4. **Upkeep for everything that takes up room.** Whoever stays away makes room for the next one, and their things go into a storage.
5. **Write down who made what,** with the time. Not to punish, but to ask.
6. **Take something of theirs into your own story each month.** The book that somebody wrote lies in the library. The guard mentions the new tavern. Nothing makes people build more.
7. **A backup of the database each day.** It is their work, not yours.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| The square is full of chairs | Nobody pays for them, and no number ends it | 60 in an area, and none outside without a plot |
| Somebody is walled in | A thing with a hard edge was set in front of a door | Things without a walkmesh, or none within 3 m of a door |
| Ugly words on the board | Everybody may write | Keep the real author, even of a letter without a name. Dungeon masters can take it down |
| A faction with one member owns half the town | They were quicker | Count by the key of the game, and one hall for five members |
| Furniture floats or is inside a wall | It was moved by numbers | Within 4 yards, a little at a time, and picking it up always works |
| All furniture is gone after an update | It is kept under the tag of the area, and that was changed | Never change the tag of an area in which players live |
| Text with a `'` can't be saved | It was put into the SQL as it is | `SqlBindString`, always |
| Nobody builds anything | It is too dear, or nobody sees it | Cheaper, and beside the road that all take |

## For agents

```python
guide("study cow_players")
use_ready_part(what="Millbrook becomes a settlement: a mayor, 10 % tax, two store fronts, six plots where players can build houses")
use_ready_part(what="the door of the mill becomes a home for rent, 500 gold, 7 days")
use_ready_part(what="look over what is set up")
```

- **First what a sentence makes:** settlements, store fronts, plots, homes. Then what needs scripts: furniture, boards, books, factions.
- **Furniture:** an item whose script calls `EnterTargetingMode`. The answer comes in OnPlayerTarget with `GetTargetingModeSelectedPosition`. Then `CreateObject`, and one row in the database: area, blueprint, place, facing, owner, name. At the start of the module the rows are read, 5 at a time.
- **Writing:** listen in OnPlayerChat, and take the line only while that player holds the pen (a variable on them). Or a window with `NuiCreate`.
- **Everything that players write goes through `SqlBindString`,** and is cut to a length before it is kept.
- **Rights are bits in one number:** read, write, invite, spend. Four are enough at first.
- **Never take away what players made** without the owner of the module saying so. Offer a storage.
- **Where it stands there:** `inc_fixture`, `inc_quarter`, `inc_shop`, `inc_message`, `inc_messageboard`, `inc_criers`, `inc_factions`, `inc_facranks`, `mi_printbook`, and `chat_move_fixtur` for moving.
