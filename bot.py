
import os
import requests

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHANNEL = "@IronTossLine"

if os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch":
    if not BOT_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN secret missing")

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    response = requests.post(
        url,
        json={
            "chat_id": CHANNEL,
            "text": "🤖 JARVIS AI is connected!\nTelegram bot test successful."
        },
        timeout=30
    )

    print(response.text)
    response.raise_for_status()
    print("TEST MESSAGE SENT SUCCESSFULLY")
else:
    print("Scheduled run: test skipped.")
