# Blender tools for agents

Two other projects, linked here so that an agent can model buildings for your own [tilesets](../nwntilemaker). Neither is needed for anything else.

| Folder | What it is | License |
|---|---|---|
| [rust-blender-mcp](https://github.com/EL4CTEO/rust-blender-mcp) by EL4CTEO | Drives a Blender that you can watch: modeling, materials, pictures, export | Apache 2.0 |
| [baku](https://github.com/anomalyco/baku) by anomalyco | Drives a Blender without a window, through a small language of its own | GPLv3 or later |

One is enough. Follow the setup in its own README; it needs [Blender](https://www.blender.org).

A download of this repository leaves these folders empty. To fill them in a clone:

```text
git submodule update --init --depth 1
```
