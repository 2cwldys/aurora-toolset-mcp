# Update 598: A busy toolset gets the time it needs

2026-12-29 · follows [update 597](0597-choose-from-a-list-what-somebody-does-all-day.md)

## What changed

- **The name of a new blueprint is no longer called too long when it isn't.** The Aurora toolset takes letters one after the other, and slowly when it is busy. We looked after a fixed pause, found half of the name, and gave up.
- **An area is found right after its module was opened.** The list of areas is filled a moment later, and we looked before that.

## What it does for you

Longer work in the Aurora toolset stops less often on the way.

## Good to know

- Two of our own tests had skipped themselves for a while. They run again.
- **Local agents** Nothing to do. If an answer says that a box holds only a part of your text, the box really has a limit now
- **Pitfalls** [Letters that are still on their way, and a list that is still empty](../docs/PITFALLS.md#the-toolsets-windows)
- **Wiki** none: nothing that one does is done in another way

## Commits in it

- A busy toolset is given the time it needs: for the letters of a name, and for its list of areas
