#!/usr/bin/env bash
# The same as install_node.cmd, for Linux, where Node.js comes from your package manager: so this only says so.
# install_node.sh [--yes], --newer, --try "", or --remove deletes what lies in tools/node.
exec "$(dirname "${BASH_SOURCE[0]}")/../linux/aurora.sh" extras node "$@"
