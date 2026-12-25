#!/usr/bin/env bash
# The same as window.cmd, for Linux: the local agent in a window, with the living preview beside your talk. It opens in your browser.
exec "$(dirname "${BASH_SOURCE[0]}")/linux/aurora.sh" window "$@"
