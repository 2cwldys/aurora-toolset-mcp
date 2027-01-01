# Update 719: A server can run with Anvil, for plugins in C#

2026-12-31 · follows [update 718](0718-the-rats-are-in-the-cellar-and-not-beside-the-cook.md)

## What changed

- **A server of yours can run with Anvil if you wish it.** "Run my module with Anvil" prepares it with the image of Anvil's makers instead of the plain one.
- **Your own plugins go into it.** What was built in `workspace/anvil` is put where the server looks for it.
- **You hear what is different there:** the NWNX parts that Anvil's makers left out are named, so a script that needs one of them doesn't fail in silence.

## What it does for you

Say *"make an Anvil plugin called Bells that greets players"*, and later *"run my module with Anvil"*. "Without Anvil" goes back.

## Good to know

- Nothing changes for a server that you run already. Anvil is used only for the one you say it for.
- Image, number and what is left out are read from Anvil's own project beside this one, so they are right after each update of it.
- **Local agents** `nwnx_server("run my module with Anvil")`
- **Pitfalls** none: new, and nothing had been wrong before
- **Wiki** small: [Projects of others, used as they are](../aurora_mcp/study/projects.md)

## Commits in it

- A server can run with Anvil, for plugins in C#
- The pages, a kept result and an example for nasher and for a server with Anvil
