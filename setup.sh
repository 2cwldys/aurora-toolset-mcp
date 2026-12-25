#!/usr/bin/env bash
# The same as setup.cmd, for Linux: see docs/LINUX.md.
exec "$(dirname "${BASH_SOURCE[0]}")/linux/aurora.sh" setup "$@"
