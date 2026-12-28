#!/usr/bin/env bash
# The same as install_hex.cmd, for Linux, where you install Hex yourself, as its own page says: so this only says so. As soon as there is a program 'hex', it is used.
# install_hex.sh [--yes], --newer, --try "", or --try /home/me/hello.wav writes down what is said in this recording. --remove says who takes it away.
exec "$(dirname "${BASH_SOURCE[0]}")/../linux/aurora.sh" extras hex "$@"
