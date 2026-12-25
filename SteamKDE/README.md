# Gametastic for Steam - KDE Plasma Edition

A KDE Plasma 6 widget that shows your recently played Steam games and your most played games of all time, with cover images from SteamGridDB, plus a summary box with your Steam profile statistics.

## Features

- **Recently played** — your 6 most recently played games with cover images (2 rows × 3)
- **Most played of all time** — top 3 games by total playtime (the Steam Web API has no per-year playtime, only total and last 2 weeks)
- **Summary box** — level and XP to next level, library size, total playtime, badges, now playing / last online, and games played this year
- **Logos** for games (when available on SteamGridDB)
- **Achievements** with color coding (green ≥80%, yellow ≥40%, red <40%)
- **Playtime** and **last played** date on each game
- **Automatic refresh** with a configurable interval (set in the widget settings), plus a manual refresh button

## Screenshot

![Screenshot](screenshot.jpg)

## Requirements

- KDE Plasma 6 (Wayland or X11)
- Python 3 with `requests` (`pip install requests` or your distro's package, e.g. `sudo pacman -S python-requests`)
- A Steam Web API key — get one free at https://steamcommunity.com/dev/apikey
- Optional: a SteamGridDB API key for cover images — https://www.steamgriddb.com/profile/preferences/api
- Your Steam profile must be **public** (game details and playtime are read via the Web API)

## Installation

```bash
# 1. Download/extract this folder, then run:
chmod +x install.sh
./install.sh

# 2. Add the widget:
#    Right-click the desktop -> Add Widgets -> search "Gametastic for Steam - KDE Plasma Edition" -> add it

# 3. Configure it:
#    Right-click the widget -> Configure -> enter your Steam username
#    (vanity URL) and Steam Web API key. Optionally add a SteamGridDB key.

# 4. Click the refresh button (top right of the widget).
```

The install script copies the widget to `~/.local/share/plasma/plasmoids/org.kde.steamstats/` and creates `~/.config/steamstats/` for configuration. Nothing is installed system-wide, and no files outside your home directory are touched.

### Alternative: key files instead of widget settings

Instead of entering keys in the widget settings, you can use key files:

```bash
cp .steamkey.example ~/.config/steamstats/.steamkey
cp .sgdbkey.example ~/.config/steamstats/.sgdbkey   # optional
# Edit the files and fill in your own values
```

`.steamkey` format:

```
Username: yourvanityname
Key: YOUR_STEAM_WEB_API_KEY
```

`.sgdbkey` format:

```
Key: YOUR_SGDB_API_KEY
```

> **Keep your keys private!** `.steamkey` and `.sgdbkey` are listed in `.gitignore` and must never be committed or shared. This folder contains only `.example` templates — never real keys.

## Configuration

Right-click the widget → **Configure**:

| Setting | Default | Description |
|---|---|---|
| Steam username (vanity URL) | — | Your Steam custom URL name |
| Steam Web API key | — | From steamcommunity.com/dev/apikey |
| SteamGridDB API key | — | Optional, for cover images |
| Update interval (minutes) | 60 | How often the widget fetches new data (5–1440) |
| Number of games | 10 | (reserved) |
| Show cover images | on | Toggle cover images |

The widget fetches data on startup, on every update interval, and when you click the refresh button. Cached data is shown instantly at startup while fresh data is fetched.

## Uninstall

```bash
./uninstall.sh
# Then remove the widget from your desktop/panel and restart Plasma:
systemctl --user restart plasma-plasmashell.service
```

Your config (`~/.config/steamstats`) and cache (`~/.cache/steamstats`) are kept. Delete them manually if you want a clean slate.

## How it works

- `org.kde.steamstats/contents/code/steam_backend.py` — fetches data from the Steam Web API (recently played, owned games, badges, player summary, achievements, store details) and SteamGridDB (covers, logos), caches images in `~/.cache/steamstats/images/`, writes `~/.cache/steamstats/data.json`, and prints the JSON to stdout.
- `org.kde.steamstats/contents/ui/main.qml` — runs the backend via Plasma's `executable` DataSource, parses the JSON from stdout, and refreshes on a timer (`updateInterval`).
- `FullRepresentation.qml` / `CompactRepresentation.qml` / `GameCell.qml` — the UI.

## Troubleshooting

- **Widget shows "Loading data..." forever**: check that your Steam profile is public and that the username/API key are correct. Run the backend manually to see errors:
  ```bash
  python3 ~/.local/share/plasma/plasmoids/org.kde.steamstats/contents/code/steam_backend.py
  ```
- **Widget shows old content after updating**: restart Plasma to clear the QML cache:
  ```bash
  systemctl --user restart plasma-plasmashell.service
  ```
- **No cover images**: add a SteamGridDB API key, or place a `steamcover.jpg` in `~/.config/steamstats/` as a fallback cover.
- **Logs**: `journalctl --user -u plasma-plasmashell.service -f`

## License

GPL-3.0 — see [LICENSE](../LICENSE) for details.
