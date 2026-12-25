#!/usr/bin/env bash
# The same as install_agent.cmd, for Linux: gets Ollama and a model into local_agent/ollama. install_agent.sh NAME, or --model NAME: that model. --remove deletes both again.
aurora="$(dirname "${BASH_SOURCE[0]}")/../linux/aurora.sh"
case "${1:-}" in
	--remove) exec "$aurora" remove-agent ;;
	--model) shift ;;
	--yes) echo "  --yes is only for Windows. Here give the model: install_agent.sh NAME" >&2; exit 1 ;;
esac
exec "$aurora" install-agent "$@"
