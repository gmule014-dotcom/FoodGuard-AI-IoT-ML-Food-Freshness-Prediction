
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

# Reproducible synthetic data
random.seed(42)

# Project directory
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_FILE = BASE_DIR / "dataset" / "synthetic_food_freshness.csv"

# Food categories
food_categories = ["vegetables", "dairy", "meat"]

# Freshness labels
freshness_labels = {
    0: "Fresh",
    1: "Moderate",
    2: "Spoiled"
}

# Synthetic sensor profiles.
# These values are for software testing, not real food thresholds.
sensor_profiles = {
    "vegetables": {
        0: (180, 24, 62),
        1: (360, 26, 70),
        2: (560, 28, 78)
    },
    "dairy": {
        0: (220, 4, 55),
        1: (430, 7, 65),
        2: (650, 12, 78)
    },
    "meat": {
        0: (260, 3, 58),
        1: (480, 6, 68),
        2: (720, 10, 80)
    }
}

# CSV columns
fieldnames = [
    "sample_id",
    "timestamp",
    "food_category",
    "gas_adc",
    "temperature_c",
    "humidity_pct",
    "freshness_status",
    "freshness_label",
    "reference_method",
    "notes",
    "data_source"
]

print("===================================")
print(" AI SMART REFRIGERATOR")
print(" SYNTHETIC DATASET GENERATOR")
print("===================================")

# Dataset statistics
total_records = 1500
category_count = {category: 0 for category in food_categories}
status_count = {0: 0, 1: 0, 2: 0}

# Starting timestamp
start_time = datetime(2026, 1, 1, 8, 0, 0)

# Generate dataset
with open(
    OUTPUT_FILE,
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=fieldnames
    )

    writer.writeheader()

    for i in range(1, total_records + 1):

        # Select food category
        category = food_categories[(i - 1) % 3]

        # Select freshness status
        # Balanced distribution across the three classes
        freshness_status = ((i - 1) // 3) % 3

        # Get synthetic sensor profile
        gas_mean, temp_mean, humidity_mean = (
            sensor_profiles[category][freshness_status]
        )

        # Generate sensor readings
        gas_adc = max(
            0,
            min(1023, round(random.gauss(gas_mean, 65)))
        )

        temperature = round(
            random.gauss(temp_mean, 1.5), 2
        )

        humidity = round(
            max(20, min(100,
                random.gauss(humidity_mean, 5)
            )), 2
        )

        # Generate timestamp
        timestamp = start_time + timedelta(
            minutes=10 * (i - 1)
        )

        # Unique sample ID
        sample_id = f"SYN-{i:04d}"

        # Create record
        record = {
            "sample_id": sample_id,
            "timestamp": timestamp.strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            "food_category": category,
            "gas_adc": gas_adc,
            "temperature_c": temperature,
            "humidity_pct": humidity,
            "freshness_status": freshness_status,
            "freshness_label": freshness_labels[
                freshness_status
            ],
            "reference_method": (
                "synthetic_demo_label_not_verified"
            ),
            "notes": (
                "Synthetic data generated for ML practice"
            ),
            "data_source": "synthetic"
        }

        writer.writerow(record)

        category_count[category] += 1
        status_count[freshness_status] += 1

# Display results
print("\nDataset generation completed!")

print("\nTotal records:", total_records)

print("\nFood category distribution:")
for category, count in category_count.items():
    print(category, ":", count)

print("\nFreshness distribution:")
for status, count in status_count.items():
    print(freshness_labels[status], ":", count)

print("\nSaved file:")
print(OUTPUT_FILE)

print("\n===================================")
print(" DATASET GENERATION SUCCESSFUL")
print("===================================")
