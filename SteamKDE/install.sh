#!/bin/bash
# install.sh — Install Gametastic for Steam - KDE Plasma Edition
#
# This script only copies files to your own home directory:
#   ~/.local/share/plasma/plasmoids/org.kde.steamstats  (the widget)
#   ~/.config/steamstats/                               (config + fallback cover)
# No API keys are read from or written to this folder.

set -euo pipefail

WIDGET_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLASMOID_DIR="$HOME/.local/share/plasma/plasmoids/org.kde.steamstats"
CONFIG_DIR="$HOME/.config/steamstats"

echo "Installing Gametastic for Steam - KDE Plasma Edition..."

mkdir -p "$PLASMOID_DIR" "$CONFIG_DIR"

# Copy the widget files
cp -r "$WIDGET_DIR/org.kde.steamstats/." "$PLASMOID_DIR/"
chmod +x "$PLASMOID_DIR/contents/code/steam_backend.py"

# Copy the fallback cover image (used when SteamGridDB has no cover for a game)
if [[ -f "$WIDGET_DIR/org.kde.steamstats/contents/images/steamcover.jpg" ]]; then
    cp "$WIDGET_DIR/org.kde.steamstats/contents/images/steamcover.jpg" "$CONFIG_DIR/"
    echo "  Copied fallback cover image"
fi

# Copy the key file TEMPLATES (inert — the backend only reads files named
# exactly ".steamkey" / ".sgdbkey", so these are never used as credentials)
for example in .steamkey.example .sgdbkey.example; do
    if [[ -f "$WIDGET_DIR/$example" ]]; then
        cp "$WIDGET_DIR/$example" "$CONFIG_DIR/"
    fi
done

# Remove any obsolete generated data file from older versions
rm -f "$PLASMOID_DIR/contents/ui/SteamData.qml"

echo ""
echo "Done! Add the widget via: Right-click the desktop -> Add Widgets -> 'Gametastic for Steam - KDE Plasma Edition'"
echo ""
echo "Next steps:"
echo "  1. Right-click the widget -> Configure, and enter your Steam username"
echo "     and Steam Web API key (https://steamcommunity.com/dev/apikey)."
echo "  2. Optionally add a SteamGridDB key for cover images"
echo "     (https://www.steamgriddb.com/profile/preferences/api)."
echo "  3. Click the refresh button in the widget."
echo ""
echo "Alternative: copy .steamkey.example to ~/.config/steamstats/.steamkey"
echo "and fill in your own values."
echo ""
echo "NOTE: If the widget shows old content, log out/in to clear the Plasma QML cache."
