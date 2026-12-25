# Gametastic for Steam - CLI Edition

A command-line application that shows your recently played Steam games with playtime, achievements, last played date, genre and release year — plus an overview of your Steam profile and your local gaming rig.

## Screenshot

```
╭─────────────────────────────────────────────────────────╮ ╭──────────────────────────────────────────────────────────╮
│ Last 10 games for yourusername                          │ │ Gametastic for Steam - CLI Edition                       │
╰────────────── Steam ID: 76561198000000000 ──────────────╯ ╰──────────────── Fetched 2026-12-22 13:58 ────────────────╯

┏━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━┳━━━━━━┓
┃#  ┃Game                                     ┃Last      ┃     Time ┃     Ach. ┃Genre      ┃Latest ach.         ┃Year  ┃
┡━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━╇━━━━━━┩
│1  │FINAL FANTASY VII REMAKE IN...           │2d        │    3.2 h │     6/63 │Action     │Gotta Start Somewh… │2022  │
│2  │Cloudpunk                                │3d        │   19.4 h │    38/79 │Adventure  │A Song about Home   │2020  │
│3  │Call of Juarez Gunslinger                │3d        │    2.2 h │     3/26 │Action     │For Massive Damage  │2013  │
│4  │No Rest for the Wicked                   │1w        │   12.5 h │        — │Action     │—                   │2024  │
│5  │Screamer                                 │1w        │    4.2 h │     2/50 │Racing     │Smooth race         │2026  │
│6  │Spyro™ Reignited Trilogy                 │1w        │   34 min │    2/105 │Action     │Light My Fire       │2019  │
│7  │Ultros                                   │1w        │   50 min │     0/31 │Adventure  │—                   │2024  │
│8  │Path of Exile 2                          │—         │   17 min │     0/25 │Action     │—                   │2026  │
│9  │Eldkin Demo                              │—         │   10 min │        — │Adventure  │—                   │2026  │
│10 │The Vast White Demo                      │—         │    2 min │        — │Adventure  │—                   │2025  │
└───┴─────────────────────────────────────────┴──────────┴──────────┴──────────┴───────────┴────────────────────┴──────┘

Ach. = unlocked/total achievements (color: green ≥80%, yellow ≥40%, red <40%). Last = last time played. Data: Steam Web API + Steam Store.

╭───────────────────── Steam Profile ─────────────────────╮ ╭──────────────────── Local Gaming Rig ────────────────────╮
│ Level 9  (969 XP)  — 31 XP to level 10                  │ │ CPU:        AMD Ryzen 7 5800X 8-Core  [8c/16t]           │
│ Badges:      7 badges (969 XP total)                    │ │ RAM:        6.6 GB / 31 GB used (24 GB free)             │
│ Library:     186 games (164 played)                     │ │ GPU:        NVIDIA GeForce RTX 4060 Ti  (NVIDIA          │
│ Total time:  1,275 hours                                │ │ 620.85.02)                                               │
│ Most played: Days Gone (102 h)                          │ │ VRAM:       8188 MiB                                     │
╰─────────────────────────────────────────────────────────╯ │ Disk (/):   948 GB free of 1.9 TB (50% used)             │
                                                            ╰──────────────────────────────────────────────────────────╯
```

The table is **responsive** — it fills the entire terminal window and adjusts column widths automatically. The boxes at the top and bottom are shown side by side (50/50) and stack vertically on narrow terminals.

## Features

- Shows your **recently played games** (from the Steam Web API) with total playtime, achievements, last played date, genre, latest unlocked achievement and release year
- **Steam Profile**: level, XP, badges and total library statistics
- **Local Gaming Rig**: CPU, RAM, GPU, VRAM and disk space (Linux)
- Color-coded achievements (green ≥80%, yellow ≥40%, red <40%)

## Requirements

- Python 3.10+
- A [Steam Web API key](https://steamcommunity.com/dev/apikey)
- A public Steam profile (otherwise the API cannot fetch your game data)
- Linux for the "Local Gaming Rig" panel (uses `lscpu`, `free`, `df` and `nvidia-smi`)

## Installation

```bash
git clone https://github.com/YOURUSERNAME/steam-cli.git
cd steam-cli
pip3 install -r requirements.txt
cp .steamkey.example .steamkey
chmod +x steamcli.sh
```

Then edit `.steamkey` and fill in your own username and API key:

```
Username: yourvanityname
Key: YOUR_STEAM_WEB_API_KEY
```

- **Username**: The custom name in your Steam profile URL (e.g. `gauteweb` from `steamcommunity.com/id/gauteweb`)
- **Key**: You get an API key from [steamcommunity.com/dev/apikey](https://steamcommunity.com/dev/apikey)

> **Important:** `.steamkey` contains your API key and is listed in `.gitignore` — it must never be uploaded to GitHub.

## Usage

**Option 1 — Interactive wrapper (recommended):**

```bash
./steamcli.sh
```

Shows the stats, then waits for a keypress:
- **Space** = refresh data (re-runs `steam_cli.py`)
- **Enter** = quit

**Option 2 — Direct:**

```bash
python3 steam_cli.py
```

## Columns

| Column | Description |
|--------|-------------|
| **Game** | The game's name |
| **Last** | Last played: `Today`, `Yesterday`, `2d` (days), `1w` (weeks), or a date. `—` = not registered |
| **Time** | Total playtime, e.g. `19.4 h` or `34 min` |
| **Ach.** | Unlocked/total achievements, e.g. `38/79`. Color: green ≥80%, yellow ≥40%, red <40%. `—` = no achievements |
| **Genre** | Up to 2 genres from the Steam Store |
| **Latest ach.** | Name of the most recently unlocked achievement |
| **Year** | Release year, e.g. `2024` |

## Data sources

- **Recently played games**: `IPlayerService/GetRecentlyPlayedGames` (Steam Web API)
- **Last played date**: `IPlayerService/GetOwnedGames` → `rtime_last_played`
- **Achievements**: `ISteamUserStats/GetPlayerAchievements` + `GetSchemaForGame`
- **Steam level and badges**: `IPlayerService/GetBadges`
- **Genre and release year**: Steam Store API (`store.steampowered.com/api/appdetails`)

## Limitations

- `GetRecentlyPlayedGames` only returns games played in the **last 2 weeks**.
- **"Last played"** is missing for games not registered as "owned" on Steam (e.g. some free-to-play titles and demos). These are shown with `—`.
- **Achievements** are only available for games that have Steam achievements. Games without show `—`.
- Some early access games show the planned 1.0 release year instead of the early access year. This comes from the Steam Store API.
- The "Local Gaming Rig" panel is only tested on Linux with NVIDIA GPUs.

## Appendix: Launching Gametastic for Steam (CLI Edition) from OpenDeck (Stream Deck)

[OpenDeck](https://github.com/nekename/OpenDeck) is open-source Linux software for Elgato Stream Deck devices. Since Gametastic for Steam (CLI Edition) is a **terminal application**, a deck button must open a terminal window that runs the script — a bare `python3 steam_cli.py` command would run invisibly in the background.

> **Tip:** Test any command in a regular terminal first, and replace `/home/YOU/...` with your actual paths (find them with `realpath steam_cli.py`).

### Option A: Wrapper script (recommended)

Use the included `steamcli.sh` — it already has the interactive menu (Space = refresh, Enter = quit) built in.

Make sure it's executable:

```bash
chmod +x /home/YOU/Code/steam-cli/steamcli.sh
```

Then in OpenDeck, left-click a button to open its property inspector, add a **Run command** action, and paste the command for your desktop environment:

| Desktop | Terminal | Command |
|---------|----------|---------|
| **KDE Plasma** | Konsole | `konsole --noclose -e /home/YOU/Code/steam-cli/steamcli.sh` |
| **GNOME** (47+, Ptyxis) | Ptyxis | `ptyxis -x /home/YOU/Code/steam-cli/steamcli.sh` |
| **GNOME** (older, GNOME Terminal) | GNOME Terminal | `gnome-terminal -- /home/YOU/Code/steam-cli/steamcli.sh` |
| **COSMIC** | COSMIC Term | `cosmic-term -e /home/YOU/Code/steam-cli/steamcli.sh` |

Notes:
- On older Konsole versions, use `--hold` instead of `--noclose`.
- Terminal flags vary between versions — check `man <terminal>` if a command doesn't work.

### Option B: .desktop file + `gtk-launch` (most desktop-agnostic)

With a `.desktop` file and `Terminal=true`, your desktop environment picks the default terminal automatically — no per-desktop commands needed.

Create `~/.local/share/applications/steam-cli.desktop`:

```ini
[Desktop Entry]
Type=Application
Name=Gametastic for Steam - CLI Edition
Comment=Show recently played Steam games
Exec=/home/YOU/Code/steam-cli/steamcli.sh
Terminal=true
Icon=utilities-terminal
Categories=Utility;Game;
```

Then in OpenDeck, use a **Run command** action with:

```bash
gtk-launch steam-cli
```

(`steam-cli` is the file name of the `.desktop` file without the extension.) Alternatively, install the [opendeck-app-launcher](https://github.com/alanmur/opendeck-app-launcher) plugin, which adds a dedicated application-launcher button type.

### Interactive wrapper: `steamcli.sh`

The included `steamcli.sh` script wraps `steam_cli.py` with an interactive menu:

- **Space** = refresh data (clears the terminal and re-fetches everything)
- **Enter** = quit

```bash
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
```

### Troubleshooting

- **Nothing happens when pressing the button**: OpenDeck runs commands through your shell — test the exact command in a terminal first, and check that the wrapper script is executable (`chmod +x`).
- **Terminal flashes and closes**: the `read` pause is missing from the wrapper script.
- **"Command not found"**: use absolute paths everywhere; OpenDeck may not inherit your interactive shell's `$PATH`.

## License

GPL-3.0 — see [LICENSE](../LICENSE) for details.
