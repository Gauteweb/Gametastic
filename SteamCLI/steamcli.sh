#!/bin/bash
# steamcli.sh — Gametastic for Steam (CLI Edition) with interactive menu
# Space = refresh data, Enter = quit

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

while true; do
    clear
    python3 "$SCRIPT_DIR/steam_cli.py"

    echo ""
    echo "[Space] Refresh  [Enter] Quit"

    IFS= read -rsn1 key
    echo ""

    if [ "$key" = " " ]; then
        continue  # Refresh: run steam_cli.py again
    else
        break     # Enter or any other key: exit
    fi
done
