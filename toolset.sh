#!/usr/bin/env bash
# The same as toolset.cmd, for Linux: a toolset of our own, in a window. It needs Node.js 22 or newer, and Wine for the engine. See docs/LINUX.md.
exec "$(dirname "${BASH_SOURCE[0]}")/linux/aurora.sh" toolset "$@"
