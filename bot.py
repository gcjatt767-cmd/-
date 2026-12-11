import os
import requests
import json

API = "https://api.cricwix.com/ext/v1"
HEADERS = {
    "X-Api-Key": os.environ["CRICWIX_API_KEY"]
}

def main():
    for status in ["upcoming", "live"]:
        print("\nCHECKING:", status)

        response = requests.get(
            f"{API}/fixtures",
            headers=HEADERS,
            params={"status": status, "limit": 2},
            timeout=30
        )
        response.raise_for_status()

        data = response.json()
        fixtures = data.get("data", {}).get("fixtures", [])

        print("TOTAL MATCHES:", len(fixtures))

        for match in fixtures:
            print("\nMATCH FIELDS:")
            print(list(match.keys()))

            print("\nCOMPLETE MATCH DATA:")
            print(json.dumps(match, indent=2))

            match_id = match.get("fixture_id")

            if status == "live" and match_id:
                live = requests.get(
                    f"{API}/live/{match_id}",
                    headers=HEADERS,
                    timeout=30
                )
                print("\nLIVE ENDPOINT STATUS:", live.status_code)
                print(live.text[:5000])

if __name__ == "__main__":
    main()
