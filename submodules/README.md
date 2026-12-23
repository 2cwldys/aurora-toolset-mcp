# Blender tools for agents

Two other projects, linked here so that an agent can model buildings for your own [tilesets](../nwntilemaker). Neither is needed for anything else.

| Folder | What it is | License |
|---|---|---|
| [rust-blender-mcp](https://github.com/EL4CTEO/rust-blender-mcp) by EL4CTEO | Drives a Blender that you can watch: modeling, materials, pictures, export | Apache 2.0 |
| [baku](https://github.com/anomalyco/baku) by anomalyco | Drives a Blender without a window, through a small language of its own | GPLv3 or later |

One is enough. Both need [Blender](https://www.blender.org).

## Set up rust-blender-mcp

With [Node.js](https://nodejs.org) installed:

```text
npm install -g @el4cteo/rust-blender-mcp
rust-blender-mcp install
claude mcp add --scope user blender -- rust-blender-mcp
```

Start a new Claude session, then ask for a building. `rust-blender-mcp doctor` tells you what is missing.<br>
If it doesn't find Blender, add `--env BLENDER_PATH="C:\path\to\blender.exe"` before the `--` in the last command.

For baku, follow the setup in its own README.

## Get the source

You don't need it for the setup above.

A download of this repository leaves these folders empty. To fill them in a clone:

```text
git submodule update --init --depth 1
```
