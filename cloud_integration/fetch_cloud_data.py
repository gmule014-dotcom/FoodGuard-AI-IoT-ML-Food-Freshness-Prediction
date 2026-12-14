
import requests

CHANNEL_ID = "3614253"
READ_API_KEY = "1FQCHNVSNRJAX8KB"

URL = f"https://api.thingspeak.com/channels/{CHANNEL_ID}/feeds.json"

params = {
    "results": 3
}

# Add key only for private channels
if READ_API_KEY != "YOUR_READ_API_KEY":
    params["api_key"] = READ_API_KEY

print("Testing ThingSpeak connection...")

try:
    response = requests.get(URL, params=params, timeout=20)

    print("HTTP Status:", response.status_code)
    print("Response:", response.text[:1000])

    if response.status_code == 200:
        data = response.json()
        print("Connection successful!")
        print("Records received:", len(data.get("feeds", [])))
    else:
        print("ThingSpeak rejected the request.")

except requests.exceptions.RequestException as error:
    print("Connection error:", error)
