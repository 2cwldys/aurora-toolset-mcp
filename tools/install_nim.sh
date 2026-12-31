#!/usr/bin/env bash
# The same as install_nim.cmd, for Linux. There Nim comes from your package manager or from choosenim, and this script says so.
# install_nim.sh [--yes], --try "nasher --version", or --remove deletes all of it again.
exec "$(dirname "${BASH_SOURCE[0]}")/../linux/aurora.sh" extras nim "$@"
