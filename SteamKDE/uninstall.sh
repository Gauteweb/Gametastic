#!/bin/bash
# uninstall.sh — Remove Gametastic for Steam - KDE Plasma Edition
#
# Removes the widget package. Your configuration (~/.config/steamstats)
# and cached data (~/.cache/steamstats) are kept, so a reinstall keeps
# your settings. Delete those folders manually if you want a clean slate.

set -euo pipefail

PLASMOID_DIR="$HOME/.local/share/plasma/plasmoids/org.kde.steamstats"

echo "Uninstalling Gametastic for Steam - KDE Plasma Edition..."

if [[ -d "$PLASMOID_DIR" ]]; then
    rm -rf "$PLASMOID_DIR"
    echo "  Removed $PLASMOID_DIR"
else
    echo "  Widget not installed."
fi

echo ""
echo "Done. Remove the widget from your desktop/panel if it is still added."
echo "Config kept in ~/.config/steamstats and cache in ~/.cache/steamstats."
echo "Restart Plasma to fully unload it: systemctl --user restart plasma-plasmashell.service"
