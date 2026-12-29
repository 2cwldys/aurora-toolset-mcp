# Update 597: Choose from a list what somebody does all day

2026-12-29 · follows [update 596](0596-a-frame-with-the-keys-catches-what-it-covers-right.md)

## What changed

- **What they do.** Choose somebody in an area of our own toolset and press *What they do*. Take their day and their night from a list: sit, stand guard, read, sweep, hammer, walk a round, sleep in a bed, and more.
- **Only what fits is asked.** Who sits is asked for the seat, who walks a round for its two places. An empty hand gets what it needs, a staff for sweeping or a hammer.
- **"At night sleeps in the Old Mill" goes to that area.** A second Rolf was put into the mill before, because only names such as inn or barracks counted.
- **"Where she stands" leaves her there**, turned as she is. And x and y count for somebody who is there already. They were left out before, and nothing said so.

## What it does for you

A tavern full of people comes to life with a few clicks, and you see them do it at once. The same works with fingers on a phone.

## Good to know

- All of it is one step for Undo.
- The movements of the library, such as *Hammer* and *Sweep the floor*, stand in the same list.
- A library gives our own toolset such a button with `shelf.BUTTONS`, and says in it which calls it makes.
- **Local agents** The button makes the calls that you make: `make_person(name="Rolf", who="sweeps where he is, at night sleeps in the Old Mill")`, then `make_movement("sweep", who="Rolf")`
- **Pitfalls** [A second Rolf in the mill, and a place that was left out in silence](../docs/PITFALLS.md#people-and-their-things)
- **Wiki** feature: [Give somebody something to do](../aurora_mcp/study/toolset.md#give-somebody-something-to-do)

## Commits in it

- What somebody does by day and at night is chosen from a list in our own toolset
