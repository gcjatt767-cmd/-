
import os
import requests
import time

API_KEY = os.environ["CRICWIX_API_KEY"]
BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHANNEL = "@IronTossLine"

API = "https://api.cricwix.com/ext/v1"

def send_message(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(url, data={
        "chat_id": CHANNEL,
        "text": message,
        "parse_mode": "HTML"
    }, timeout=20)

def get_fixtures(status):
    response = requests.get(
        f"{API}/fixtures",
        headers={"X-Api-Key": API_KEY},
        params={"status": status, "limit": 100},
        timeout=30
    )
    response.raise_for_status()
    return response.json().get("data", {}).get("fixtures", [])

def main():
    for status in ["upcoming", "live"]:
        try:
            matches = get_fixtures(status)
            print(status, len(matches), "matches found")
            for match in matches:
                print(match)
        except Exception as error:
            print("API error:", error)

if __name__ == "__main__":
    main()

