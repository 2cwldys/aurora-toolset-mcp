#!/usr/bin/env bash
# The same as setup_stable_diffusion.cmd, for Linux: gets Stable Diffusion, the painter for image help, which the local agent and Claude share. tools/install_pictures.sh does it, and knows the same words.
exec "$(dirname "${BASH_SOURCE[0]}")/../tools/install_pictures.sh" "$@"
