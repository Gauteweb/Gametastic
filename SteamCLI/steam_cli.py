#!/usr/bin/env python3
"""
Gametastic for Steam - CLI Edition — shows your recently played games with playtime, achievements,
last played date, genre, latest achievement and release year.

Uses the Steam Web API (requires your own API key in the .steamkey file).
"""

import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

# ──────────────────────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).parent
KEY_FILE = BASE_DIR / ".steamkey"
API_BASE = "https://api.steampowered.com"
STORE_BASE = "https://store.steampowered.com/api"

console = Console()

# ──────────────────────────────────────────────────────────────
# Read API key
# ──────────────────────────────────────────────────────────────

def load_credentials() -> tuple[str, str]:
    """Reads username and API key from the .steamkey file."""
    if not KEY_FILE.exists():
        console.print(f"[red]Error:[/red] Could not find {KEY_FILE}")
        console.print("Create the file with the following contents:")
        console.print("  Username: yourvanityname")
        console.print("  Key: YOUR_STEAM_WEB_API_KEY")
        sys.exit(1)

    username = None
    key = None
    for line in KEY_FILE.read_text().splitlines():
        line = line.strip()
        if line.lower().startswith("username:"):
            username = line.split(":", 1)[1].strip()
        elif line.lower().startswith("key:"):
            key = line.split(":", 1)[1].strip()

    if not username or not key:
        console.print("[red]Error:[/red] .steamkey is missing 'Username:' or 'Key:'")
        sys.exit(1)

    return username, key

# ──────────────────────────────────────────────────────────────
# Steam Web API client
# ──────────────────────────────────────────────────────────────

class SteamAPI:
    def __init__(self, api_key: str):
        self.key = api_key
        self.session = requests.Session()
        self.session.headers["User-Agent"] = "GametasticCLI/1.0"

    def _get(self, url: str, params: dict) -> dict:
        params["key"] = self.key
        params["format"] = "json"
        resp = self.session.get(url, params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()

    def resolve_vanity_url(self, vanity: str) -> str | None:
        """Converts a vanity username to a Steam ID64."""
        url = f"{API_BASE}/ISteamUser/ResolveVanityURL/v1/"
        data = self._get(url, {"vanityurl": vanity})
        result = data.get("response", {})
        if result.get("success") == 1:
            return result.get("steamid")
        return None

    def get_recently_played(self, steam_id: str, count: int = 10) -> list[dict]:
        """Fetches recently played games."""
        url = f"{API_BASE}/IPlayerService/GetRecentlyPlayedGames/v1/"
        data = self._get(url, {"steamid": steam_id, "count": count})
        return data.get("response", {}).get("games", [])

    def get_owned_games(self, steam_id: str) -> dict[int, dict]:
        """Fetches all owned games, indexed by appid. Includes rtime_last_played."""
        url = f"{API_BASE}/IPlayerService/GetOwnedGames/v1/"
        data = self._get(url, {
            "steamid": steam_id,
            "include_appinfo": 1,
            "include_played_free_games": 1,
        })
        games = data.get("response", {}).get("games", [])
        return {g["appid"]: g for g in games}

    def get_badges(self, steam_id: str) -> dict:
        """Fetches Steam level, XP and badges."""
        url = f"{API_BASE}/IPlayerService/GetBadges/v1/"
        try:
            data = self._get(url, {"steamid": steam_id})
            return data.get("response", {})
        except requests.HTTPError:
            return {}

    def get_player_achievements(self, steam_id: str, app_id: int) -> list[dict]:
        """Fetches the player's achievements for a game."""
        url = f"{API_BASE}/ISteamUserStats/GetPlayerAchievements/v1/"
        try:
            data = self._get(url, {"steamid": steam_id, "appid": app_id})
            player = data.get("playerstats", {})
            if player.get("success") is False:
                return []
            return player.get("achievements", [])
        except requests.HTTPError:
            return []

    def get_schema_for_game(self, app_id: int) -> list[dict]:
        """Fetches all available achievements for a game (with names)."""
        url = f"{API_BASE}/ISteamUserStats/GetSchemaForGame/v2/"
        try:
            data = self._get(url, {"appid": app_id})
            game = data.get("game", {})
            available = game.get("availableGameStats", {})
            return available.get("achievements", [])
        except requests.HTTPError:
            return []

    def get_app_details(self, app_id: int) -> dict | None:
        """Fetches game info from the Steam Store (genre, release date, etc.)."""
        url = f"{STORE_BASE}/appdetails"
        try:
            resp = self.session.get(
                url,
                params={"appids": app_id, "l": "english"},
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
            entry = data.get(str(app_id), {})
            if entry.get("success"):
                return entry.get("data", {})
        except (requests.HTTPError, ValueError, KeyError):
            pass
        return None

# ──────────────────────────────────────────────────────────────
# Helper functions
# ──────────────────────────────────────────────────────────────

def format_playtime(minutes: int) -> str:
    """Formats minutes into readable time."""
    if minutes < 60:
        return f"{minutes} min"
    hours = minutes / 60
    if hours < 100:
        return f"{hours:.1f} h"
    return f"{hours:,.0f} h"


def format_last_played(unixtime: int | None) -> str:
    """Formats a Unix timestamp into a compact readable date."""
    if not unixtime:
        return "[dim]—[/dim]"
    dt = datetime.fromtimestamp(unixtime)
    now = datetime.now()
    diff = now - dt

    if diff.days == 0:
        return "[green]Today[/green]"
    elif diff.days == 1:
        return "[green]Yesterday[/green]"
    elif diff.days < 7:
        return f"{diff.days}d"
    elif diff.days < 30:
        weeks = diff.days // 7
        return f"{weeks}w"
    else:
        return dt.strftime("%d %b")


def get_achievement_stats(
    api: SteamAPI, steam_id: str, app_id: int
) -> tuple[int, int, float] | None:
    """Returns (unlocked, total, percentage) for achievements."""
    player_ach = api.get_player_achievements(steam_id, app_id)
    if not player_ach:
        return None

    schema_ach = api.get_schema_for_game(app_id)
    total = len(schema_ach) if schema_ach else len(player_ach)
    if total == 0:
        return None

    unlocked = sum(1 for a in player_ach if a.get("achieved") == 1)
    return (unlocked, total, (unlocked / total) * 100)


def get_latest_achievement(
    api: SteamAPI, steam_id: str, app_id: int
) -> tuple[str, int] | None:
    """Finds the latest unlocked achievement. Returns (name, unlocktime)."""
    player_ach = api.get_player_achievements(steam_id, app_id)
    if not player_ach:
        return None

    unlocked = [a for a in player_ach if a.get("achieved") == 1 and a.get("unlocktime", 0) > 0]
    if not unlocked:
        return None

    latest = max(unlocked, key=lambda a: a.get("unlocktime", 0))
    apiname = latest.get("apiname", "")
    unlocktime = latest.get("unlocktime", 0)

    # Look up display name from schema
    schema = api.get_schema_for_game(app_id)
    display_name = apiname
    for s in schema:
        if s.get("name") == apiname:
            display_name = s.get("displayName", apiname)
            break

    return (display_name, unlocktime)


def get_genres(app_details: dict | None) -> str:
    """Returns the first genre from game details."""
    if not app_details:
        return "[dim]—[/dim]"
    genres = app_details.get("genres", [])
    if not genres:
        return "[dim]—[/dim]"
    return genres[0]["description"]


def get_release_date(app_details: dict | None) -> str:
    """Returns the release year from game details."""
    if not app_details:
        return "—"
    release = app_details.get("release_date", {})
    date_str = release.get("date", "")
    if not date_str:
        return "[dim]soon[/dim]" if release.get("coming_soon") else "—"
    match = re.search(r"\b(19\d{2}|20\d{2})\b", date_str)
    return match.group(0) if match else "—"

def truncate(text: str, max_len: int) -> str:
    """Truncates text with ... if it exceeds max_len."""
    if len(text) <= max_len:
        return text
    return text[:max_len - 3] + "..."


def _run_cmd(cmd: list[str], timeout: int = 5) -> str | None:
    """Runs a command and returns stdout, or None on failure."""
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        pass
    return None


def get_system_info() -> dict[str, str]:
    """Fetches local system information: GPU, CPU, RAM and disk."""
    info: dict[str, str] = {}

    # ── GPU ─────────────────────────────────────────────────
    # NVIDIA
    nvidia = _run_cmd([
        "nvidia-smi",
        "--query-gpu=name,driver_version,memory.total",
        "--format=csv,noheader",
    ])
    if nvidia:
        parts = [p.strip() for p in nvidia.splitlines()[0].split(",")]
        if len(parts) >= 3:
            info["gpu"] = parts[0]
            info["gpu_driver"] = f"NVIDIA {parts[1]}"
            info["vram"] = parts[2]
    else:
        # AMD / Intel via lspci + glxinfo
        lspci = _run_cmd(["lspci"])
        if lspci:
            for line in lspci.splitlines():
                if re.search(r"VGA|3D|Display", line, re.I):
                    name = line.split(": ", 1)[-1]
                    name = re.sub(r"\s*\(rev [0-9a-f]+\)", "", name)
                    info["gpu"] = name
                    break
        glx = _run_cmd(["glxinfo"])
        if glx:
            for line in glx.splitlines():
                if "OpenGL version string" in line:
                    ver = line.split(":", 1)[-1].strip()
                    info["opengl"] = ver
                    mesa = re.search(r"Mesa ([\d.]+)", ver)
                    if mesa:
                        info["gpu_driver"] = f"Mesa {mesa.group(1)}"
                    break
        if "gpu_driver" not in info:
            rpm = _run_cmd(["rpm", "-qa", "--qf", "%{VERSION}\n", "mesa-dri-drivers"])
            if rpm:
                info["gpu_driver"] = f"Mesa {rpm.splitlines()[0]}"

    # ── CPU ─────────────────────────────────────────────────
    lscpu = _run_cmd(["lscpu"])
    if lscpu:
        model = cores = threads = None
        for line in lscpu.splitlines():
            if line.startswith("Model name:"):
                model = line.split(":", 1)[-1].strip()
            elif line.startswith("Core(s) per socket:"):
                cores = line.split(":", 1)[-1].strip()
            elif line.startswith("Thread(s) per core:"):
                threads = line.split(":", 1)[-1].strip()
        if model:
            # Shorten common CPU names
            model = model.replace(" Processor", "")
            info["cpu"] = model
            if cores and threads:
                total_threads = int(cores) * int(threads)
                info["cpu_cores"] = f"{cores}c/{total_threads}t"

    # ── RAM ─────────────────────────────────────────────────
    free = _run_cmd(["free", "-h"])
    if free:
        for line in free.splitlines():
            if line.startswith("Mem:"):
                parts = line.split()
                if len(parts) >= 7:
                    total = parts[1].replace("Gi", " GB").replace("Mi", " MB")
                    used = parts[2].replace("Gi", " GB").replace("Mi", " MB")
                    avail = parts[6].replace("Gi", " GB").replace("Mi", " MB")
                    info["ram"] = f"{used} / {total} used ({avail} free)"
                break

    # ── Disk ────────────────────────────────────────────────
    df = _run_cmd(["df", "-h", "/"])
    if df:
        lines = df.splitlines()
        if len(lines) >= 2:
            parts = lines[1].split()
            if len(parts) >= 6:
                size = parts[1].replace("G", " GB").replace("T", " TB")
                avail = parts[3].replace("G", " GB").replace("T", " TB")
                pct = parts[4]
                info["disk"] = f"{avail} free of {size} ({pct} used)"

    return info


def steam_profile_panel(api: SteamAPI, steam_id: str, owned: dict[int, dict]) -> Panel | None:
    """Builds the panel with Steam level, XP and total library statistics."""
    badges = api.get_badges(steam_id)
    if not badges:
        return None

    lines = []

    # Steam level and XP
    level = badges.get("player_level")
    xp = badges.get("player_xp")
    xp_needed = badges.get("player_xp_needed_to_level_up")
    if level is not None:
        level_str = f"[bold cyan]Level {level}[/bold cyan]"
        if xp is not None:
            level_str += f"  ({xp} XP)"
        if xp_needed is not None:
            level_str += f"  [dim]— {xp_needed} XP to level {level + 1}[/dim]"
        lines.append(level_str)

    # Badge count
    badge_list = badges.get("badges", [])
    if badge_list:
        total_badge_xp = sum(b.get("xp", 0) for b in badge_list)
        lines.append(
            f"[bold]Badges:[/bold]      {len(badge_list)} badges ({total_badge_xp} XP total)"
        )

    # Total library statistics
    if owned:
        total_games = len(owned)
        total_minutes = sum(g.get("playtime_forever", 0) for g in owned.values())
        total_hours = total_minutes / 60
        played_games = sum(1 for g in owned.values() if g.get("playtime_forever", 0) > 0)

        lines.append(
            f"[bold]Library:[/bold]     {total_games} games ({played_games} played)"
        )
        lines.append(
            f"[bold]Total time:[/bold]  {total_hours:,.0f} hours"
        )

        # Most played game
        most_played = max(
            owned.values(),
            key=lambda g: g.get("playtime_forever", 0),
            default=None,
        )
        if most_played and most_played.get("playtime_forever", 0) > 0:
            mp_hours = most_played["playtime_forever"] / 60
            mp_name = truncate(most_played.get("name", "?"), 30)
            lines.append(
                f"[bold]Most played:[/bold] {mp_name} ({mp_hours:,.0f} h)"
            )

    if lines:
        return Panel(
            "\n".join(lines),
            title="[bold cyan]Steam Profile[/bold cyan]",
            border_style="cyan",
        )
    return None


def system_panel() -> Panel | None:
    """Builds the panel with local system info."""
    info = get_system_info()
    if not info:
        return None

    lines = []
    if "cpu" in info:
        cpu_str = info["cpu"]
        if "cpu_cores" in info:
            cpu_str += f"  [{info['cpu_cores']}]"
        lines.append(f"[bold]CPU:[/bold]        {cpu_str}")
    if "ram" in info:
        lines.append(f"[bold]RAM:[/bold]        {info['ram']}")
    if "gpu" in info:
        gpu_str = info["gpu"]
        if "gpu_driver" in info:
            gpu_str += f"  ({info['gpu_driver']})"
        lines.append(f"[bold]GPU:[/bold]        {gpu_str}")
    if "vram" in info:
        lines.append(f"[bold]VRAM:[/bold]       {info['vram']}")
    if "disk" in info:
        lines.append(f"[bold]Disk (/):[/bold]   {info['disk']}")

    if lines:
        return Panel(
            "\n".join(lines),
            title="[bold yellow]Local Gaming Rig[/bold yellow]",
            border_style="yellow",
        )
    return None

# ──────────────────────────────────────────────────────────────
# Helper functions for enrichment and table building
# ──────────────────────────────────────────────────────────────

def enrich_games(api: SteamAPI, steam_id: str, games: list[dict], owned: dict[int, dict]) -> list[dict]:
    """Enriches a list of games with achievements, genre, release year, etc."""
    enriched = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task("Fetching game details...", total=len(games))
        for game in games:
            app_id = game["appid"]
            progress.update(task, description=f"Fetching [bold]{game['name']}[/bold]...")

            app_details = api.get_app_details(app_id)
            ach_stats = get_achievement_stats(api, steam_id, app_id)
            latest_ach = get_latest_achievement(api, steam_id, app_id)
            owned_game = owned.get(app_id, {})

            enriched.append({
                "name": game["name"],
                "app_id": app_id,
                "playtime_forever": game.get("playtime_forever", 0),
                "playtime_2weeks": game.get("playtime_2weeks", 0),
                "ach_stats": ach_stats,
                "latest_ach": latest_ach,
                "last_played": owned_game.get("rtime_last_played"),
                "genres": get_genres(app_details),
                "release_date": get_release_date(app_details),
            })
            progress.advance(task)
            time.sleep(0.2)  # Be nice to the API
    return enriched


def build_games_table(enriched: list[dict]) -> Table:
    """Builds a Rich Table from enriched game data."""
    table = Table(
        show_header=True,
        header_style="bold magenta",
        border_style="dim",
        expand=True,
        pad_edge=False,
        collapse_padding=True,
    )
    table.add_column("#", style="dim", width=2, no_wrap=True)
    table.add_column("Game", style="bold", ratio=4, no_wrap=True, overflow="crop")
    table.add_column("Last", ratio=1, no_wrap=True)
    table.add_column("Time", justify="right", ratio=1, no_wrap=True)
    table.add_column("Ach.", justify="right", ratio=1, no_wrap=True)
    table.add_column("Genre", width=10, no_wrap=True, overflow="ellipsis")
    table.add_column("Latest ach.", ratio=2, no_wrap=True, overflow="ellipsis")
    table.add_column("Year", width=6, no_wrap=True)

    for i, g in enumerate(enriched, 1):
        # Achievements: "12/50" with color coding based on percentage
        if g["ach_stats"]:
            unlocked, total, pct = g["ach_stats"]
            if pct >= 80:
                color = "bold green"
            elif pct >= 40:
                color = "yellow"
            else:
                color = "red"
            ach_str = f"[{color}]{unlocked}/{total}[/{color}]"
        else:
            ach_str = "[dim]—[/dim]"

        # Latest achievement
        if g["latest_ach"]:
            ach_name, unlock_time = g["latest_ach"]
            latest_str = ach_name
        else:
            latest_str = "[dim]—[/dim]"

        table.add_row(
            str(i),
            truncate(g["name"], 30),
            format_last_played(g["last_played"]),
            format_playtime(g["playtime_forever"]),
            ach_str,
            g["genres"],
            latest_str,
            g["release_date"],
        )
    return table


# ──────────────────────────────────────────────────────────────
# Main program
# ──────────────────────────────────────────────────────────────

def main():
    username, api_key = load_credentials()
    api = SteamAPI(api_key)

    console.print()

    # 1. Resolve Steam ID
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task(f"Resolving [bold]{username}[/bold]...", total=None)
        steam_id = api.resolve_vanity_url(username)
        if not steam_id:
            console.print(f"[red]Could not find Steam user '[bold]{username}[/bold]'.[/red]")
            console.print("Check that the username is correct (vanity URL name).")
            sys.exit(1)
        progress.update(task, description=f"Steam ID: [green]{steam_id}[/green]")

        # 2. Fetch recently played games + owned games (for last-played date)
        progress.update(task, description="Fetching recently played games...")
        games = api.get_recently_played(steam_id, count=10)

        progress.update(task, description="Fetching game library...")
        owned = api.get_owned_games(steam_id)

    if not games:
        console.print("[yellow]No recently played games found.[/yellow]")
        console.print("Play something first, or check that your profile is public.")
        sys.exit(0)

    # 3. Sort by last played date (from GetOwnedGames) and keep the 6 newest,
    #    same as SteamKDE. Note: GetRecentlyPlayedGames sorts by playtime in the
    #    last 2 weeks, NOT by last played — which is why we fetch 10 and show 6.
    games.sort(key=lambda g: owned.get(g["appid"], {}).get("rtime_last_played", 0),
               reverse=True)
    games = games[:6]

    # Enrich the selected games
    enriched_recent = enrich_games(api, steam_id, games, owned)
    # Sort: most recently played first (newest at top). Games without a date end up at the bottom.
    enriched_recent.sort(key=lambda g: g["last_played"] or 0, reverse=True)

    # 4. Fetch and enrich the 5 most played games (from the entire library)
    most_played_games = sorted(
        owned.values(),
        key=lambda g: g.get("playtime_forever", 0),
        reverse=True,
    )[:5]
    enriched_most = enrich_games(api, steam_id, most_played_games, owned)
    # Already sorted by playtime_forever (desc)

    # 5. Show "Last games" — header boxes side by side
    console.print()
    games_panel = Panel(
        f"[bold cyan]Last {len(enriched_recent)} games for[/bold cyan] [bold green]{username}[/bold green]",
        subtitle=f"Steam ID: {steam_id}",
        border_style="cyan",
    )
    cli_panel = Panel(
        "[bold cyan]Gametastic for Steam - CLI Edition[/bold cyan]",
        subtitle=f"Fetched {datetime.now():%Y-%m-%d %H:%M}",
        border_style="cyan",
    )
    header_grid = Table.grid(expand=True, padding=(0, 1))
    header_grid.add_column(ratio=1)
    header_grid.add_column(ratio=1)
    header_grid.add_row(games_panel, cli_panel)
    console.print(header_grid)
    console.print()
    console.print(build_games_table(enriched_recent))
    console.print()

    # 6. Show "Most played 5 games"
    most_panel = Panel(
        f"[bold cyan]Most played {len(enriched_most)} games for[/bold cyan] [bold green]{username}[/bold green]",
        border_style="green",
    )
    console.print(most_panel)
    console.print()
    console.print(build_games_table(enriched_most))
    console.print()
    console.print(
        "[dim]Ach. = unlocked/total achievements (color: green ≥80%, yellow ≥40%, red <40%). "
        "Last = last time played. Data: Steam Web API + Steam Store.[/dim]"
    )

    # 7+8. Show Steam profile and local system info side by side (50/50)
    panels = [p for p in (steam_profile_panel(api, steam_id, owned), system_panel()) if p]
    if panels:
        console.print()
        if len(panels) == 2:
            grid = Table.grid(expand=True, padding=(0, 1))
            grid.add_column(ratio=1)
            grid.add_column(ratio=1)
            grid.add_row(*panels)
            console.print(grid)
        else:
            console.print(panels[0])
    console.print()

if __name__ == "__main__":
    main()
