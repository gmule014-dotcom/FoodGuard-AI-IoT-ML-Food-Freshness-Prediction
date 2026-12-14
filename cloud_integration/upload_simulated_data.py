import csv
import os
import requests
import time

print("AI Smart Refrigerator - ThingSpeak Uploader")

# ThingSpeak Write API Key
WRITE_API_KEY = "3D1NCOJ8JNXHBW7F"

# CSV file location
CSV_FILE = "dataset/simulated_data.csv"

# ThingSpeak URL
URL = "https://api.thingspeak.com/update"

# Check CSV file
if not os.path.exists(CSV_FILE):
    print("ERROR: CSV file not found!")
    exit()

# Check API key
if WRITE_API_KEY == "PASTE_YOUR_WRITE_API_KEY_HERE":
    print("ERROR: Please enter your ThingSpeak Write API Key!")
    exit()

# Read CSV
with open(CSV_FILE, "r", newline="") as file:
    reader = csv.DictReader(file)
    rows = list(reader)

print("CSV loaded successfully!")
print("Total records:", len(rows))

# Convert food categories to numeric codes
categories = sorted(set(row["food_category"] for row in rows))

category_mapping = {
    category: index + 1
    for index, category in enumerate(categories)
}

print("Food category mapping:", category_mapping)

# Upload first 3 records for testing
for index, row in enumerate(rows[:3]):

    payload = {
        "api_key": WRITE_API_KEY,
        "field1": row["gas_adc"],
        "field2": row["temperature_c"],
        "field3": row["humidity_pct"],
        "field4": category_mapping[row["food_category"]],
        "field5": index + 1
    }

    try:
        response = requests.post(
            URL,
            data=payload,
            timeout=15
        )

        if response.status_code == 200 and response.text.strip() != "0":
            print(f"Record {index + 1} uploaded successfully!")
            print("ThingSpeak Entry ID:", response.text)
        else:
            print(f"Record {index + 1} upload failed!")
            print("Response:", response.text)

    except requests.exceptions.RequestException as error:
        print("Connection error:", error)

    if index < min(3, len(rows)) - 1:
        time.sleep(15)

print("ThingSpeak upload testing completed!")
