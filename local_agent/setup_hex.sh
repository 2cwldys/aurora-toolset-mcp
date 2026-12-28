#!/usr/bin/env bash
# The same as setup_hex.cmd, for Linux: how to get Hex, which writes down what you say to your local agent. tools/install_hex.sh does it, and knows the same words.
exec "$(dirname "${BASH_SOURCE[0]}")/../tools/install_hex.sh" "$@"
