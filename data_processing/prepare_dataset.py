
import csv
from pathlib import Path
from collections import Counter
from statistics import median

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "dataset" / "FoodGuard_Banana_Synthetic_300.csv"
OUTPUT_FILE = BASE_DIR / "dataset" / "cleaned_dataset.csv"

REQUIRED_COLUMNS = [
    "sample_id",
    "timestamp",
    "fruit_type",
    "mq135",
    "mq3",
    "mq4",
    "temperature",
    "humidity",
    "days_stored",
    "freshness_label"
]

NUMERIC_COLUMNS = [
    "mq135",
    "mq3",
    "mq4",
    "temperature",
    "humidity",
    "days_stored"
]

VALID_LABELS = {"Fresh", "Semi-Fresh", "Spoiled"}


def main():
    if not INPUT_FILE.exists():
        print("ERROR: Input dataset not found:")
        print(INPUT_FILE)
        return

    with open(INPUT_FILE, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            print("ERROR: Dataset is empty.")
            return

        missing = set(REQUIRED_COLUMNS) - set(reader.fieldnames)

        if missing:
            print("ERROR: Missing columns:", ", ".join(sorted(missing)))
            return

        rows = list(reader)

    # Remove duplicate sample IDs
    unique_rows = {}
    for row in rows:
        sample_id = row["sample_id"].strip()
        if sample_id:
            unique_rows[sample_id] = row

    rows = list(unique_rows.values())

    # Normalize text and labels
    for row in rows:
        row["fruit_type"] = row["fruit_type"].strip().title()
        row["freshness_label"] = row["freshness_label"].strip().replace("_", "-").title()

    # Validate labels
    rows = [row for row in rows if row["freshness_label"] in VALID_LABELS]

    # Convert numeric columns and identify missing values
    for row in rows:
        for column in NUMERIC_COLUMNS:
            try:
                row[column] = float(row[column])
            except (ValueError, TypeError):
                row[column] = None

    # Calculate median values for missing numeric data
    medians = {}

    for column in NUMERIC_COLUMNS:
        valid_values = [
            row[column] for row in rows
            if row[column] is not None
        ]

        if not valid_values:
            print(f"ERROR: No valid values found for {column}")
            return

        medians[column] = median(valid_values)

    # Replace missing values with median
    for row in rows:
        for column in NUMERIC_COLUMNS:
            if row[column] is None:
                row[column] = medians[column]

    # Save cleaned dataset
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=REQUIRED_COLUMNS)
        writer.writeheader()

        for row in rows:
            output_row = {column: row[column] for column in REQUIRED_COLUMNS}
            for column in NUMERIC_COLUMNS:
                output_row[column] = round(output_row[column], 3)
            writer.writerow(output_row)

    print("\nDataset preparation completed!")
    print("Total cleaned records:", len(rows))
    print("Class distribution:")

    counts = Counter(row["freshness_label"] for row in rows)
    for label, count in counts.items():
        print(f"{label}: {count}")

    print("\nSaved file:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    main()
