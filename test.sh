#!/usr/bin/env bash
# The same as test.cmd, for Linux: runs the tests under Wine.
exec "$(dirname "${BASH_SOURCE[0]}")/linux/aurora.sh" test "$@"
