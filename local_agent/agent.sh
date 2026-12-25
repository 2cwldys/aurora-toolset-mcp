#!/usr/bin/env bash
# The same as agent.cmd, for Linux: talk to the local agent.
exec "$(dirname "${BASH_SOURCE[0]}")/../linux/aurora.sh" agent "$@"
