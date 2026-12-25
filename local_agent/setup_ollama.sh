#!/usr/bin/env bash
# The same as setup_ollama.cmd, for Linux: gets only Ollama, without a model.
exec "$(dirname "${BASH_SOURCE[0]}")/../linux/aurora.sh" setup-ollama "$@"
