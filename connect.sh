#!/usr/bin/env bash
# The same as connect.cmd, for Linux: adds Aurora MCP to Claude Code, or with --remove takes it out.
exec "$(dirname "${BASH_SOURCE[0]}")/linux/aurora.sh" connect "$@"
