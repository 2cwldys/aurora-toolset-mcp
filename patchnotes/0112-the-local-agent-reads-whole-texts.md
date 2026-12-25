# Update 112: The local agent reads whole texts

2026-12-25 · follows [update 111](0111-the-local-agent-and-the-save-question.md)

## What changed

- **A local agent has the whole text of a tool in front of it,** also where the tool's text is sent to Claude in short.

## What it does for you

Short texts save room for Claude. A small model needs the examples, and has them.

## Good to know

- See [update 101](0101-many-libraries-short-texts.md) for the short texts.
- **Local agents** only get a few tools at a time, so whole texts cost them little.

## Commits in it

- Engine: a local agent has the same texts in front of it, also where the server sends short ones
