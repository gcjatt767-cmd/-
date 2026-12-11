import os
import json
import requests
import subprocess
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

API_KEY = os.getenv("CRICWIX_API_KEY")
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHANNEL = "@IronTossLine"

BASE = "https://api.cricwix.com/ext/v1"
STATE_FILE = "sent_matches.json"

HEADERS = {"x-api-key": API_KEY}
IST = ZoneInfo("Asia/Kolkata")


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {"pre": [], "toss": []}


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

    subprocess.run(["git", "config", "user.name",
                    "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email",
                    "41898282+github-actions[bot]@users.noreply.github.com"],
                   check=True)
    subprocess.run(["git", "add", STATE_FILE], check=True)

    changed = subprocess.run(
        ["git", "diff", "--cached", "--quiet"]
    ).returncode

    if changed != 0:
        subprocess.run(
            ["git", "commit", "-m", "Save sent match notifications"],
            check=True
        )
        subprocess.run(["git", "push"], check=True)


def send_message(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    response = requests.post(
        url,
        json={"chat_id": CHANNEL, "text": message},
        timeout=30
    )
    response.raise_for_status()
    result = response.json()

    if not result.get("ok"):
        raise RuntimeError(str(result))

    print("TELEGRAM MESSAGE SENT")


def get_fixtures(status):
    response = requests.get(
        f"{BASE}/fixtures",
        headers=HEADERS,
        params={"status": status, "limit": 100},
        timeout=30
    )
    response.raise_for_status()

    result = response.json()
    data = result.get("data", result)

    if isinstance(data, dict):
        return data.get("fixtures", [])

    return data if isinstance(data, list) else []


def team_name(team):
    if isinstance(team, dict):
        return (
            team.get("name")
            or team.get("team_name")
            or team.get("short_name")
            or "TBC"
        )
    return str(team) if team else "TBC"


def get_toss_text(data):
    found = []

    def scan(obj):
        if isinstance(obj, dict):
            for key, value in obj.items():
                k = key.lower().replace("-", "_")

                if k in ("toss", "toss_result", "toss_details"):
                    if isinstance(value, str) and value.strip():
                        found.append(value.strip())

                if isinstance(value, dict):
                    scan(value)
                elif isinstance(value, list):
                    for item in value:
                        scan(item)

        elif isinstance(obj, list):
            for item in obj:
                scan(item)

    scan(data)

    for value in found:
        if "toss" in value.lower() or "elected" in value.lower():
            return value

    return None


def get_live_data(match_id):
    response = requests.get(
        f"{BASE}/live/{match_id}",
        headers=HEADERS,
        timeout=30
    )
    response.raise_for_status()
    return response.json()


def main():
    if not API_KEY or not BOT_TOKEN:
        raise ValueError("GitHub Secrets missing")

    state = load_state()
    now = datetime.now(timezone.utc)

    # 90-minute match notification
    upcoming = get_fixtures("upcoming")

    for match in upcoming:
        match_id = str(match.get("fixture_id", ""))
        start = match.get("scheduled_start")

        if not match_id or not start or match_id in state["pre"]:
            continue

        try:
            start_time = datetime.fromisoformat(
                start.replace("Z", "+00:00")
            )
        except (ValueError, AttributeError):
            continue

        minutes_left = (start_time - now).total_seconds() / 60

        if 85 <= minutes_left <= 95:
            home = team_name(match.get("home_team"))
            away = team_name(match.get("away_team"))
            league = match.get("league") or "Not available"
            venue = match.get("venue")

            if isinstance(venue, dict):
                venue = venue.get("name")
            venue = venue or "Not available"

            local_time = start_time.astimezone(IST).strftime(
                "%d %b %Y, %I:%M %p"
            )

            message = (
                "🤖 JARVIS AI — MATCH ALERT\n\n"
                f"🏏 {home} vs {away}\n"
                f"🏆 League: {league}\n"
                f"🏟 Venue: {venue}\n"
                f"🕒 Start: {local_time} IST\n\n"
                "📊 Match details received from Cricwix.\n"
                "Detailed player and pitch analysis will be "
                "included when verified data is available."
            )

            send_message(message)
            state["pre"].append(match_id)
            save_state(state)

    # Toss notification: only when the API supplies a toss result
    live_matches = get_fixtures("live")

    for match in live_matches:
        match_id = str(match.get("fixture_id", ""))

        if not match_id or match_id in state["toss"]:
            continue

        toss_text = get_toss_text(match)

        if not toss_text:
            try:
                live_data = get_live_data(match_id)
                toss_text = get_toss_text(live_data)
            except requests.RequestException as error:
                print("LIVE DATA ERROR:", error)
                continue

        if toss_text:
            home = team_name(match.get("home_team"))
            away = team_name(match.get("away_team"))

            message = (
                "🪙 JARVIS AI — OFFICIAL TOSS UPDATE\n\n"
                f"🏏 {home} vs {away}\n\n"
                f"✅ {toss_text}\n\n"
                "Source: Cricwix API"
            )

            send_message(message)
            state["toss"].append(match_id)
            save_state(state)

    print("JARVIS BOT RUN COMPLETED")


if __name__ == "__main__":
    main()
