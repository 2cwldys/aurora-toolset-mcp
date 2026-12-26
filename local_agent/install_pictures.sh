#!/usr/bin/env bash
# The same as install_pictures.cmd, for Linux: gets the painter for image help, which the local agent and Claude share. The script in tools does it, and knows the same words.
exec "$(dirname "${BASH_SOURCE[0]}")/../tools/install_pictures.sh" "$@"
