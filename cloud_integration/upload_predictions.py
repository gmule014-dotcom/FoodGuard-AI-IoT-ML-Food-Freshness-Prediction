
import csv
from pathlib import Path
from datetime import datetime

# ==========================================
# PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

OUTPUT_DIR = BASE_DIR / "dataset"
OUTPUT_FILE = OUTPUT_DIR / "foodguard_predictions.csv"

FIELDNAMES = [
    "timestamp",
    "fruit_type",
    "mq135",
    "mq3",
    "mq4",
    "temperature",
    "humidity",
    "days_stored",
    "predicted_freshness",
    "vote_agreement"
]


# ==========================================
# SAVE PREDICTION
# ==========================================

def save_prediction(
    fruit_type,
    mq135,
    mq3,
    mq4,
    temperature,
    humidity,
    days_stored,
    predicted_freshness,
    vote_agreement
):

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    file_exists = OUTPUT_FILE.exists()

    prediction = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "fruit_type": fruit_type,
        "mq135": mq135,
        "mq3": mq3,
        "mq4": mq4,
        "temperature": temperature,
        "humidity": humidity,
        "days_stored": days_stored,
        "predicted_freshness": predicted_freshness,
        "vote_agreement": round(float(vote_agreement), 2)
    }

    with open(
        OUTPUT_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=FIELDNAMES
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow(prediction)

    print("\nPrediction saved successfully!")
    print("File:", OUTPUT_FILE)


# ==========================================
# MAIN PROGRAM - DEMO
# ==========================================

if __name__ == "__main__":

    save_prediction(
        fruit_type="Banana",
        mq135=250,
        mq3=120,
        mq4=100,
        temperature=25,
        humidity=60,
        days_stored=1,
        predicted_freshness="Fresh",
        vote_agreement=95.0
    )
