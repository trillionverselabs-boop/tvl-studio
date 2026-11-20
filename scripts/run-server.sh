#!/bin/bash
# TVL Studio server launcher. Reads the login password from a user-only env file
# (populated from Bitwarden — never hardcoded here). See deploy/env.example.
ENV_FILE="$HOME/.config/tvl-studio/env"
# Read literally (grep+cut), NOT `source` — a password with shell-special
# characters would be corrupted/truncated by sourcing.
get() { grep -m1 "^$1=" "$ENV_FILE" 2>/dev/null | cut -d= -f2-; }
export TVL_STUDIO_USER="$(get TVL_STUDIO_USER)"
[ -z "$TVL_STUDIO_USER" ] && export TVL_STUDIO_USER=tvladmin
export TVL_STUDIO_PASS="$(get TVL_STUDIO_PASS)"
# Fallback: reuse the TVL standard login exactly as the Vault service stores it,
# so tvl-studio always matches the other TVL surfaces (no secret duplicated here).
if [ -z "$TVL_STUDIO_PASS" ]; then
  export TVL_STUDIO_PASS="$(grep -m1 TVL_VIEW_PASS "$HOME/.config/systemd/user/tvl-view.service" 2>/dev/null | cut -d= -f3- | head -c -1)"
fi
export TVL_STUDIO_PORT="$(get TVL_STUDIO_PORT)"
[ -z "$TVL_STUDIO_PORT" ] && export TVL_STUDIO_PORT=8794
# Share the SAME data dir as the desktop plugin / agent tools: the charlene
# profile's plugin-data. Requires Hermes on the path for plugin_storage.
export HERMES_HOME="${HERMES_HOME:-$HOME/.hermes/profiles/charlene}"
export PYTHONPATH="$HOME/.hermes/hermes-agent${PYTHONPATH:+:$PYTHONPATH}"
exec python3 "$HOME/work/tvl-studio/server.py"
