# Update 717: A lever that opens a door is tried on the door as it stands

2026-12-31 · follows [update 716](0716-the-node-toolset-has-checks-of-its-own-and-its-bad.md)

## What changed

- **When a script is tried without the game, it finds your doors as they are.** A lever that opens a locked storeroom was said to do nothing, because the door was taken for an open one. Now you read that the bolt slides back and the door opens.
- **A shop asks the same price everywhere.** What you heard when it was made and what you paid in Play could differ by a coin.
- **Names in color and letters such as ö are readable** when your agent shows all fields of an item.

## What it does for you

Ask your agent to check a script that opens, locks or looks at a door of your module.

## Good to know

- What the module can't know, such as whether it is night, is still taken for granted and named. You can turn each answer round on the preview page.
- **Local agents** `verify_script`, `inspect_module`
- **Pitfalls** [The trial run of a script took a locked door for an open one](../docs/PITFALLS.md), and two more
- **Wiki** none: no page is different, for they all said it this way already

## Commits in it

- The trial run of a script sees that a door is locked, prices agree, and colors in fields are words
