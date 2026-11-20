#!/bin/bash
# TVL Studio server launcher. Reads the login password from a user-only env file
# (populated from Bitwarden — never hardcoded here). See deploy/env.example.
ENV_FILE="$HOME/.config/tvl-studio/env"
if [ -f "$ENV_FILE" ]; then
  set -a; . "$ENV_FILE"; set +a
fi
export TVL_STUDIO_USER="${TVL_STUDIO_USER:-tvladmin}"
export TVL_STUDIO_PORT="${TVL_STUDIO_PORT:-8794}"
exec python3 "$HOME/work/tvl-studio/server.py"
