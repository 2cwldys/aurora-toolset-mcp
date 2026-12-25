#!/usr/bin/env bash
# The same as make_wiki.cmd, for Linux: writes the wiki into build/wiki.
exec "$(dirname "${BASH_SOURCE[0]}")/../linux/aurora.sh" wiki "$@"
