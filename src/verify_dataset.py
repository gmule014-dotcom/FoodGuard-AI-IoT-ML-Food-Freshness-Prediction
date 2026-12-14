
import csv
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent.parent

FILE_PATH = (
    BASE_DIR / "dataset" /
    "synthetic_food_freshness.csv"
)

if not FILE_PATH.exists():
    print("Dataset file not found!")
    print(FILE_PATH)
    raise SystemExit

with open(FILE_PATH, "r", encoding="utf-8") as file:
    reader = csv.DictReader(file)
    rows = list(reader)

print("DATASET VERIFICATION")
print("--------------------")

print("Total records:", len(rows))

print("\nFood category distribution:")
print(Counter(row["food_category"] for row in rows))

print("\nFreshness distribution:")
print(Counter(row["freshness_label"] for row in rows))

print("\nData source distribution:")
print(Counter(row["data_source"] for row in rows))

print("\nMissing values:")

for column in reader.fieldnames:
    missing = sum(
        1 for row in rows
        if not row[column].strip()
    )
    print(column, ":", missing)

print("\nFirst five records:")

for row in rows[:5]:
    print(row)

print("\nVerification completed!")
