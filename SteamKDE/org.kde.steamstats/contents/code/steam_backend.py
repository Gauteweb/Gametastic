#!/usr/bin/env python3
"""
Gametastic for Steam - KDE Plasma Edition backend — fetches data from the Steam Web API + SteamGridDB,
caches images locally, and writes data.json for the Plasma widget.

Runs as a one-shot job (called by the widget via the executable DataSource).
"""

import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

# ──────────────────────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).parent

# Key files: searched in fixed locations (regardless of where the widget is installed)
# 1. ~/.config/steamstats/ (recommended)
# 2. Same folder as the backend script (fallback)
CONFIG_DIR = Path.home() / ".config" / "steamstats"

def _find_key_file(filename: str) -> Path:
    """Finds a key file across the possible locations."""
    candidates = [
        CONFIG_DIR / filename,
        BASE_DIR / filename,
        BASE_DIR.parent / filename,
    ]
    for path in candidates:
        if path.exists():
            return path
    # Return the first candidate even if it doesn't exist (for the error message)
    return candidates[0]

STEAM_KEY_FILE = _find_key_file(".steamkey")
SGDB_KEY_FILE = _find_key_file(".sgdbkey")
CACHE_DIR = Path.home() / ".cache" / "steamstats"
DATA_FILE = CACHE_DIR / "data.json"
IMAGES_DIR = CACHE_DIR / "images"

STEAM_API = "https://api.steampowered.com"
STEAM_STORE = "https://store.steampowered.com/api"
SGDB_API = "https://www.steamgriddb.com/api/v2"

# Make sure the cache directories exist
CACHE_DIR.mkdir(parents=True, exist_ok=True)
IMAGES_DIR.mkdir(parents=True, exist_ok=True)

# ──────────────────────────────────────────────────────────────
# Credentials
# ──────────────────────────────────────────────────────────────

def load_plasma_config() -> dict:
    """Reads the widget config from Plasma's appletsrc file.

    Plasma stores applet config in ~/.config/plasma-org.kde.plasma.desktop-appletsrc:
      [Containments][X][Applets][Y]          -> plugin=org.kde.steamstats*
      [Containments][X][Applets][Y][Configuration][General] -> steamUsername=...
    """
    config_file = Path.home() / ".config" / "plasma-org.kde.plasma.desktop-appletsrc"
    if not config_file.exists():
        return {}

    try:
        content = config_file.read_text()
    except OSError:
        return {}

    # Parse all sections: {section_name: {key: value}}
    sections: dict[str, dict[str, str]] = {}
    current = None
    for line in content.splitlines():
        line = line.strip()
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1]
            sections[current] = {}
        elif current and "=" in line:
            key, _, value = line.partition("=")
            sections[current][key.strip()] = value.strip()

    # Find the applet sections for steamstats and read the associated config
    result = {}
    for section_name, values in sections.items():
        plugin = values.get("plugin", "")
        if not plugin.startswith("org.kde.steamstats"):
            continue
        # Section names in the file look like
        # "Containments][112][Applets][154][Configuration][General"
        for sname, svalues in sections.items():
            if sname.startswith(section_name) and "Configuration" in sname:
                result.update(svalues)

    return result


def load_steam_credentials() -> tuple[str, str]:
    """Reads the Steam username and API key.

    Priority: 1) Plasma widget config, 2) .steamkey file
    """
    # Try the Plasma config first
    plasma = load_plasma_config()
    username = plasma.get("steamUsername", "")
    key = plasma.get("steamApiKey", "")
    if username and key:
        return username, key

    # Fall back to the .steamkey file
    if not STEAM_KEY_FILE.exists():
        print(f"ERROR: Missing Steam credentials. "
              f"Set them in the widget settings or create {STEAM_KEY_FILE}", file=sys.stderr)
        sys.exit(1)

    username = key = None
    for line in STEAM_KEY_FILE.read_text().splitlines():
        line = line.strip()
        if line.lower().startswith("username:"):
            username = line.split(":", 1)[1].strip()
        elif line.lower().startswith("key:"):
            key = line.split(":", 1)[1].strip()

    if not username or not key:
        print("ERROR: .steamkey is missing Username: or Key:", file=sys.stderr)
        sys.exit(1)
    return username, key


def load_sgdb_key() -> str | None:
    """Reads the SteamGridDB API key (optional).

    Priority: 1) Plasma widget config, 2) .sgdbkey file
    """
    plasma = load_plasma_config()
    key = plasma.get("sgdbApiKey", "")
    if key:
        return key

    if not SGDB_KEY_FILE.exists():
        return None
    for line in SGDB_KEY_FILE.read_text().splitlines():
        line = line.strip()
        if line.lower().startswith("key:"):
            return line.split(":", 1)[1].strip()
    return None

# ──────────────────────────────────────────────────────────────
# Steam API
# ──────────────────────────────────────────────────────────────

class SteamAPI:
    def __init__(self, api_key: str):
        self.key = api_key
        self.session = requests.Session()
        self.session.headers["User-Agent"] = "GametasticWidget/1.0"

    def _get(self, url: str, params: dict) -> dict:
        params["key"] = self.key
        params["format"] = "json"
        resp = self.session.get(url, params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()

    def resolve_vanity_url(self, vanity: str) -> str | None:
        url = f"{STEAM_API}/ISteamUser/ResolveVanityURL/v1/"
        data = self._get(url, {"vanityurl": vanity})
        result = data.get("response", {})
        return result.get("steamid") if result.get("success") == 1 else None

    def get_recently_played(self, steam_id: str, count: int = 10) -> list[dict]:
        url = f"{STEAM_API}/IPlayerService/GetRecentlyPlayedGames/v1/"
        data = self._get(url, {"steamid": steam_id, "count": count})
        return data.get("response", {}).get("games", [])

    def get_owned_games(self, steam_id: str) -> dict[int, dict]:
        url = f"{STEAM_API}/IPlayerService/GetOwnedGames/v1/"
        data = self._get(url, {
            "steamid": steam_id,
            "include_appinfo": 1,
            "include_played_free_games": 1,
        })
        games = data.get("response", {}).get("games", [])
        return {g["appid"]: g for g in games}

    def get_badges(self, steam_id: str) -> dict:
        url = f"{STEAM_API}/IPlayerService/GetBadges/v1/"
        try:
            data = self._get(url, {"steamid": steam_id})
            return data.get("response", {})
        except requests.HTTPError:
            return {}

    def get_player_summaries(self, steam_id: str) -> dict:
        """Fetches profile status (now playing / last online)."""
        url = f"{STEAM_API}/ISteamUser/GetPlayerSummaries/v2/"
        try:
            data = self._get(url, {"steamids": steam_id})
            players = data.get("response", {}).get("players", [])
            return players[0] if players else {}
        except requests.HTTPError:
            return {}

    def get_player_achievements(self, steam_id: str, app_id: int) -> list[dict]:
        url = f"{STEAM_API}/ISteamUserStats/GetPlayerAchievements/v1/"
        try:
            data = self._get(url, {"steamid": steam_id, "appid": app_id})
            player = data.get("playerstats", {})
            if player.get("success") is False:
                return []
            return player.get("achievements", [])
        except requests.HTTPError:
            return []

    def get_schema_for_game(self, app_id: int) -> list[dict]:
        url = f"{STEAM_API}/ISteamUserStats/GetSchemaForGame/v2/"
        try:
            data = self._get(url, {"appid": app_id})
            game = data.get("game", {})
            return game.get("availableGameStats", {}).get("achievements", [])
        except requests.HTTPError:
            return []

    def get_app_details(self, app_id: int) -> dict | None:
        url = f"{STEAM_STORE}/appdetails"
        try:
            resp = self.session.get(
                url, params={"appids": app_id, "l": "english"}, timeout=15
            )
            resp.raise_for_status()
            data = resp.json()
            entry = data.get(str(app_id), {})
            return entry.get("data") if entry.get("success") else None
        except (requests.HTTPError, ValueError, KeyError):
            return None

# ──────────────────────────────────────────────────────────────
# SteamGridDB API
# ──────────────────────────────────────────────────────────────

class SteamGridDB:
    def __init__(self, api_key: str):
        self.key = api_key
        self.session = requests.Session()
        self.session.headers["Authorization"] = f"Bearer {api_key}"
        self.session.headers["User-Agent"] = "GametasticWidget/1.0"

    def _get(self, endpoint: str, params: dict | None = None) -> dict:
        url = f"{SGDB_API}{endpoint}"
        resp = self.session.get(url, params=params or {}, timeout=15)
        resp.raise_for_status()
        return resp.json()

    def get_game_by_steam_id(self, steam_app_id: int) -> dict | None:
        """Looks up the SGDB game ID from a Steam app ID."""
        try:
            data = self._get(f"/games/steam/{steam_app_id}")
            return data.get("data")
        except requests.HTTPError:
            return None

    def get_grids(self, game_id: int, dimensions: str = "600x900") -> list[dict]:
        """Fetches grid/cover images for a game."""
        try:
            data = self._get(f"/grids/game/{game_id}", {
                "dimensions": dimensions,
                "types": "static",
            })
            return data.get("data", [])
        except requests.HTTPError:
            return []

    def get_logos(self, game_id: int) -> list[dict]:
        """Fetches logo images for a game."""
        try:
            data = self._get(f"/logos/game/{game_id}", {"types": "static"})
            return data.get("data", [])
        except requests.HTTPError:
            return []

    def download_image(self, url: str, dest: Path) -> bool:
        """Downloads an image to dest. Returns True on success.

        Does not use the session (the CDN rejects the Authorization header)."""
        if dest.exists():
            return True
        try:
            resp = requests.get(url, timeout=30)  # No auth — the CDN is public
            resp.raise_for_status()
            dest.write_bytes(resp.content)
            return True
        except (requests.HTTPError, OSError):
            return False

# ──────────────────────────────────────────────────────────────
# Helper functions
# ──────────────────────────────────────────────────────────────

def format_playtime(minutes: int) -> str:
    if minutes < 60:
        return f"{minutes} min"
    hours = minutes / 60
    if hours < 100:
        return f"{hours:.1f} h"
    return f"{hours:,.0f} h"


def format_last_played(unixtime: int | None) -> str:
    if not unixtime:
        return "—"
    dt = datetime.fromtimestamp(unixtime)
    now = datetime.now()
    diff = now - dt
    if diff.days == 0:
        return "Today"
    elif diff.days == 1:
        return "Yesterday"
    elif diff.days < 7:
        return f"{diff.days}d"
    elif diff.days < 30:
        return f"{diff.days // 7}w"
    return dt.strftime("%d %b")


def get_achievement_stats(api: SteamAPI, steam_id: str, app_id: int) -> tuple[int, int, float] | None:
    player_ach = api.get_player_achievements(steam_id, app_id)
    if not player_ach:
        return None
    schema_ach = api.get_schema_for_game(app_id)
    total = len(schema_ach) if schema_ach else len(player_ach)
    if total == 0:
        return None
    unlocked = sum(1 for a in player_ach if a.get("achieved") == 1)
    return (unlocked, total, (unlocked / total) * 100)


def get_latest_achievement(api: SteamAPI, steam_id: str, app_id: int) -> str | None:
    player_ach = api.get_player_achievements(steam_id, app_id)
    if not player_ach:
        return None
    unlocked = [a for a in player_ach if a.get("achieved") == 1 and a.get("unlocktime", 0) > 0]
    if not unlocked:
        return None
    latest = max(unlocked, key=lambda a: a.get("unlocktime", 0))
    apiname = latest.get("apiname", "")
    schema = api.get_schema_for_game(app_id)
    for s in schema:
        if s.get("name") == apiname:
            return s.get("displayName", apiname)
    return apiname


def get_genres(app_details: dict | None) -> str:
    if not app_details:
        return "—"
    genres = app_details.get("genres", [])
    return genres[0]["description"] if genres else "—"


def get_release_year(app_details: dict | None) -> str:
    if not app_details:
        return "—"
    date_str = app_details.get("release_date", {}).get("date", "")
    match = re.search(r"\b(19\d{2}|20\d{2})\b", date_str)
    return match.group(0) if match else "—"

# ──────────────────────────────────────────────────────────────
# Main function
# ──────────────────────────────────────────────────────────────

def main():
    username, steam_key = load_steam_credentials()
    sgdb_key = load_sgdb_key()

    steam = SteamAPI(steam_key)
    sgdb = SteamGridDB(sgdb_key) if sgdb_key else None

    # 1. Resolve the Steam ID
    steam_id = steam.resolve_vanity_url(username)
    if not steam_id:
        print(f"ERROR: Could not find Steam user '{username}'", file=sys.stderr)
        sys.exit(1)

    # 2. Fetch game data
    recent = steam.get_recently_played(steam_id, count=10)
    owned = steam.get_owned_games(steam_id)
    badges = steam.get_badges(steam_id)
    summaries = steam.get_player_summaries(steam_id)

    recent_ids = {g["appid"] for g in recent}

    # Recently played: the 6 newest from Steam's recent list, sorted by last
    # played. The recent list always comes first (some free games are missing
    # rtime_last_played in the GetOwnedGames response).
    recent.sort(key=lambda g: (g["appid"] in recent_ids,
                               owned.get(g["appid"], {}).get("rtime_last_played", 0)),
                reverse=True)
    recent_games = recent[:6]

    # Most played of all time: top 3 from the library by total playtime.
    # (The Steam Web API has no per-year playtime — only total and last 2 weeks.)
    top_games = sorted(
        (g for g in owned.values() if g.get("playtime_forever", 0) > 0),
        key=lambda g: g.get("playtime_forever", 0),
        reverse=True,
    )[:3]

    if not recent_games and not top_games:
        print("No games found.", file=sys.stderr)
        sys.exit(0)

    # 3. Enrich unique games with details + SteamGridDB images.
    # A game can appear in both lists — only enrich once per app_id.
    seen = set()
    to_enrich = []
    for g in recent_games + top_games:
        if g["appid"] not in seen:
            seen.add(g["appid"])
            to_enrich.append(g)

    enriched = {}
    for idx, game in enumerate(to_enrich):
        app_id = game["appid"]
        app_details = steam.get_app_details(app_id)
        ach_stats = get_achievement_stats(steam, steam_id, app_id)
        latest_ach = get_latest_achievement(steam, steam_id, app_id)
        owned_game = owned.get(app_id, {})

        entry = {
            "app_id": app_id,
            "name": game.get("name", f"App {app_id}"),
            "playtime_forever": game.get("playtime_forever", 0),
            "playtime_2weeks": game.get("playtime_2weeks", 0),
            "playtime_formatted": format_playtime(game.get("playtime_forever", 0)),
            "last_played": owned_game.get("rtime_last_played"),
            "last_played_formatted": format_last_played(owned_game.get("rtime_last_played")),
            "achievements": None,
            "latest_achievement": latest_ach,
            "genre": get_genres(app_details),
            "release_year": get_release_year(app_details),
            "cover_path": None,
            "logo_path": None,
        }

        if ach_stats:
            unlocked, total, pct = ach_stats
            entry["achievements"] = {
                "unlocked": unlocked,
                "total": total,
                "percent": round(pct, 1),
            }

        # SteamGridDB: fetch cover + logo for all games (max 10)
        if sgdb and idx < 10:
            sgdb_game = sgdb.get_game_by_steam_id(app_id)
            if sgdb_game:
                sgdb_id = sgdb_game["id"]

                # Cover (grid 600x900 = 2:3)
                grids = sgdb.get_grids(sgdb_id, "600x900")
                if grids:
                    cover_url = grids[0].get("url")
                    if cover_url:
                        cover_dest = IMAGES_DIR / f"cover_{app_id}.png"
                        if sgdb.download_image(cover_url, cover_dest):
                            entry["cover_path"] = str(cover_dest)

                # Logo
                logos = sgdb.get_logos(sgdb_id)
                if logos:
                    logo_url = logos[0].get("url")
                    if logo_url:
                        logo_dest = IMAGES_DIR / f"logo_{app_id}.png"
                        if sgdb.download_image(logo_url, logo_dest):
                            entry["logo_path"] = str(logo_dest)

        # Fallback: use steamcover.jpg if no cover was found
        if not entry["cover_path"]:
            fallback_src = CONFIG_DIR / "steamcover.jpg"
            if fallback_src.exists():
                fallback_dest = IMAGES_DIR / "cover_fallback.jpg"
                if not fallback_dest.exists():
                    try:
                        fallback_dest.write_bytes(fallback_src.read_bytes())
                    except OSError:
                        pass
                if fallback_dest.exists():
                    entry["cover_path"] = str(fallback_dest)

        enriched[app_id] = entry
        time.sleep(0.3)  # Be nice to the APIs

    recent_out = [enriched[g["appid"]] for g in recent_games]
    top_out = [enriched[g["appid"]] for g in top_games]

    # 5. Profile statistics
    profile = {}
    if badges:
        profile["level"] = badges.get("player_level")
        profile["xp"] = badges.get("player_xp")
        profile["xp_needed"] = badges.get("player_xp_needed_to_level_up")
        profile["badge_count"] = len(badges.get("badges", []))

    if owned:
        total_games = len(owned)
        total_minutes = sum(g.get("playtime_forever", 0) for g in owned.values())
        played_games = sum(1 for g in owned.values() if g.get("playtime_forever", 0) > 0)
        profile["total_games"] = total_games
        profile["played_games"] = played_games
        profile["total_hours"] = round(total_minutes / 60)

        most_played = max(owned.values(), key=lambda g: g.get("playtime_forever", 0), default=None)
        if most_played and most_played.get("playtime_forever", 0) > 0:
            profile["most_played_name"] = most_played.get("name", "?")
            profile["most_played_hours"] = round(most_played["playtime_forever"] / 60)

        # Number of distinct games played in the calendar year (from last-played dates)
        year_start = datetime(datetime.now().year, 1, 1).timestamp()
        profile["games_played_this_year"] = sum(
            1 for g in owned.values()
            if g.get("rtime_last_played", 0) >= year_start
        )

    # Now playing / last online (GetPlayerSummaries)
    if summaries:
        if summaries.get("gameextrainfo"):
            profile["currently_playing"] = summaries["gameextrainfo"]
        elif summaries.get("lastlogoff"):
            profile["last_logged_in"] = format_last_played(summaries["lastlogoff"])

    # 6. Output — write to file AND stdout (for the widget)
    output = {
        "username": username,
        "steam_id": steam_id,
        "updated": datetime.now().isoformat(),
        "recent_games": recent_out,
        "top_games": top_out,
        "profile": profile,
    }

    json_str = json.dumps(output, ensure_ascii=False)
    DATA_FILE.write_text(json.dumps(output, indent=2, ensure_ascii=False))

    # Print ONLY JSON to stdout (the widget reads this directly)
    print(json_str)


if __name__ == "__main__":
    main()
