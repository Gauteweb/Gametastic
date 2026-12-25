# Gametastic for Steam

Two ways to keep track of your Steam gaming — pick the one that fits your workflow.

## Variants

### 🖥️ SteamCLI — Command Line Interface

A terminal application that shows your recently played Steam games with playtime, achievements, last played date, genre, and release year — plus an overview of your Steam profile and your local gaming rig.

**Perfect for:** Terminal enthusiasts, quick checks, scripting, and Stream Deck integration via [OpenDeck](https://github.com/nekename/OpenDeck).

```bash
cd SteamCLI
pip3 install -r requirements.txt
cp .steamkey.example .steamkey
# Edit .steamkey with your credentials
./steamcli.sh
```

**[→ Full documentation](SteamCLI/README.md)**

---

### 🎨 SteamKDE — KDE Plasma Widget

A KDE Plasma 6 widget that lives on your desktop, showing your recently played games and most played games of all time with cover images from SteamGridDB, plus a summary box with your Steam profile statistics.

**Perfect for:** KDE Plasma users who want gaming stats visible at a glance on their desktop.

```bash
cd SteamKDE
chmod +x install.sh
./install.sh
# Then: Right-click desktop → Add Widgets → search "Gametastic"
```

**[→ Full documentation](SteamKDE/README.md)**

---

## Quick Comparison

| Feature | SteamCLI | SteamKDE |
|--------|----------|----------|
| **Interface** | Terminal | Desktop widget |
| **Recently played** | ✅ Table view | ✅ Cover images (2×3 grid) |
| **Most played all time** | ❌ | ✅ Top 3 with covers |
| **Steam profile stats** | ✅ Level, XP, badges | ✅ Level, XP, library, badges |
| **Local rig info** | ✅ CPU, RAM, GPU, disk | ❌ |
| **Cover images** | ❌ | ✅ Via SteamGridDB |
| **Auto-refresh** | ❌ Manual | ✅ Configurable interval |
| **Stream Deck support** | ✅ Via OpenDeck | ❌ |
| **Requirements** | Python 3.10+ | KDE Plasma 6 |

## Requirements (both)

- A [Steam Web API key](https://steamcommunity.com/dev/apikey) — free
- A **public** Steam profile (game details and playtime are read via the Web API)
- Python 3 with `requests`

### Optional

- A [SteamGridDB API key](https://www.steamgriddb.com/profile/preferences/api) for cover images (SteamKDE only)

## Configuration

Both variants use the same `.steamkey` format:

```
Username: yourvanityname
Key: YOUR_STEAM_WEB_API_KEY
```

- **Username**: Your Steam custom URL name (e.g. `gauteweb` from `steamcommunity.com/id/gauteweb`)
- **Key**: From [steamcommunity.com/dev/apikey](https://steamcommunity.com/dev/apikey)

> **Keep your keys private!** `.steamkey` and `.sgdbkey` are listed in `.gitignore` and must never be committed or shared.

## Project Structure

```
Gametastic/
├── README.md           # This file
├── SteamCLI/           # Command-line interface
│   ├── README.md       # CLI documentation
│   ├── steam_cli.py    # Main CLI script
│   ├── steamcli.sh     # Interactive wrapper
│   └── ...
└── SteamKDE/           # KDE Plasma widget
    ├── README.md       # Widget documentation
    ├── install.sh      # Installation script
    ├── org.kde.steamstats/
    └── ...
```

## License

GPL-3.0 — see [LICENSE](LICENSE) for details.
