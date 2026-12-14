
import json
import pickle
import urllib.request
import urllib.parse
import os
import math
from pathlib import Path
from collections import Counter


# ==========================================
# 1. PROJECT PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = BASE_DIR / "models" / "freshness_model.pkl"


# ==========================================
# 2. THINGSPEAK CONFIGURATION
# ==========================================

CHANNEL_ID = "3614253"

# Set these as environment variables.
READ_API_KEY = os.getenv("THINGSPEAK_READ_API_KEY", "")
WRITE_API_KEY = os.getenv("THINGSPEAK_WRITE_API_KEY", "")

RESULTS = 20

# Current dataset supports Banana.
FRUIT_TYPE = "Banana"

# Input field mapping
FIELD_MAPPING = {
    "mq135": "field1",
    "mq3": "field2",
    "mq4": "field3",
    "temperature": "field4",
    "humidity": "field5",
    "days_stored": "field6"
}

# Output fields
PREDICTION_FIELD = "field7"
AGREEMENT_FIELD = "field8"


# ==========================================
# 3. LOAD RANDOM FOREST MODEL
# ==========================================

def load_model():

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "Trained model not found. "
            "Run machine_learning/train_model.py first."
        )

    with open(MODEL_PATH, "rb") as file:
        model_package = pickle.load(file)

    required_keys = {
        "model",
        "fruit_map",
        "labels",
        "feature_names"
    }

    if not required_keys.issubset(model_package):
        raise ValueError(
            "The saved model has an unexpected format. "
            "Retrain using the latest train_model.py."
        )

    return model_package


# ==========================================
# 4. DECISION TREE PREDICTION
# ==========================================

def predict_tree(tree, features):

    if "feature_index" not in tree:
        return tree["prediction"]

    feature_index = tree["feature_index"]
    threshold = tree["threshold"]

    if features[feature_index] <= threshold:

        return predict_tree(
            tree["left"],
            features
        )

    return predict_tree(
        tree["right"],
        features
    )


# ==========================================
# 5. RANDOM FOREST PREDICTION
# ==========================================

def predict_freshness(model_package, sensor_data):

    fruit_map = model_package["fruit_map"]

    if FRUIT_TYPE not in fruit_map:
        raise ValueError(
            f"{FRUIT_TYPE} was not included in model training."
        )

    # Seven model input features
    features = [
        float(fruit_map[FRUIT_TYPE]),
        float(sensor_data["mq135"]),
        float(sensor_data["mq3"]),
        float(sensor_data["mq4"]),
        float(sensor_data["temperature"]),
        float(sensor_data["humidity"]),
        float(sensor_data["days_stored"])
    ]

    if not all(math.isfinite(value) for value in features):
        raise ValueError("Sensor readings contain invalid values.")

    forest = model_package["model"]

    if not forest:
        raise ValueError("Random Forest contains no trees.")

    # Collect predictions from all trees
    predictions = [
        predict_tree(tree, features)
        for tree in forest
    ]

    votes = Counter(predictions)

    predicted_class = min(
        votes,
        key=lambda value: (-votes[value], value)
    )

    label = model_package["labels"][predicted_class]

    agreement = (
        votes[predicted_class] / len(forest)
    ) * 100

    return label, agreement, votes


# ==========================================
# 6. FETCH THINGSPEAK SENSOR DATA
# ==========================================

def fetch_sensor_data():

    url = (
        f"https://api.thingspeak.com/channels/"
        f"{CHANNEL_ID}/feeds.json"
        f"?results={RESULTS}"
    )

    if READ_API_KEY:
        url += "&api_key=" + urllib.parse.quote(READ_API_KEY)

    try:

        request = urllib.request.Request(
            url,
            headers={"User-Agent": "FoodGuard-AI"}
        )

        with urllib.request.urlopen(
            request,
            timeout=15
        ) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

        feeds = result.get("feeds", [])

        if not feeds:
            print("No sensor records found.")
            return None

        # Find latest complete sensor record
        for feed in reversed(feeds):

            try:

                sensor_data = {
                    "mq135": float(feed[FIELD_MAPPING["mq135"]]),
                    "mq3": float(feed[FIELD_MAPPING["mq3"]]),
                    "mq4": float(feed[FIELD_MAPPING["mq4"]]),
                    "temperature": float(
                        feed[FIELD_MAPPING["temperature"]]
                    ),
                    "humidity": float(
                        feed[FIELD_MAPPING["humidity"]]
                    ),
                    "days_stored": float(
                        feed[FIELD_MAPPING["days_stored"]]
                    ),
                    "timestamp": feed.get("created_at"),
                    "entry_id": feed.get("entry_id")
                }

                values = [
                    sensor_data[key]
                    for key in [
                        "mq135",
                        "mq3",
                        "mq4",
                        "temperature",
                        "humidity",
                        "days_stored"
                    ]
                ]

                if not all(math.isfinite(value) for value in values):
                    continue

                if not 0 <= sensor_data["humidity"] <= 100:
                    continue

                if sensor_data["days_stored"] < 0:
                    continue

                return sensor_data

            except (ValueError, TypeError, KeyError):
                continue

        print("No complete and valid sensor record found.")
        return None

    except Exception as error:

        print("ThingSpeak retrieval error:", error)
        return None


# ==========================================
# 7. UPLOAD PREDICTION TO THINGSPEAK
# ==========================================

def upload_prediction(label, agreement):

    label_to_number = {
        "Fresh": 0,
        "Semi-Fresh": 1,
        "Spoiled": 2
    }

    if label not in label_to_number:
        print("Unknown prediction:", label)
        return False

    if not WRITE_API_KEY:
        print("ThingSpeak Write API Key is not configured.")
        return False

    data = {
        "api_key": WRITE_API_KEY,
        PREDICTION_FIELD: label_to_number[label],
        AGREEMENT_FIELD: round(agreement, 2)
    }

    url = "https://api.thingspeak.com/update"

    encoded_data = urllib.parse.urlencode(data).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=encoded_data,
        method="POST"
    )

    try:

        with urllib.request.urlopen(
            request,
            timeout=15
        ) as response:

            result = response.read().decode("utf-8").strip()

        if result and result != "0":

            print("\nPrediction uploaded successfully!")
            print("ThingSpeak Entry ID:", result)
            print("Predicted freshness:", label)
            print("Voting agreement:", f"{agreement:.2f}%")

            return True

        print("ThingSpeak rejected the update.")
        print("Check the channel update interval and field settings.")

        return False

    except Exception as error:

        print("Prediction upload error:", error)
        return False


# ==========================================
# 8. MAIN PROGRAM
# ==========================================

def main():

    print("\n====================================")
    print("       FOODGUARD AI")
    print(" RANDOM FOREST + THINGSPEAK")
    print("====================================")

    try:

        if not WRITE_API_KEY:
            print("Configure THINGSPEAK_WRITE_API_KEY first.")
            return

        print("\nLoading Random Forest model...")

        model_package = load_model()

        print("Model loaded successfully.")
        print("Number of trees:", len(model_package["model"]))

        print("\nFetching latest sensor readings...")

        sensor_data = fetch_sensor_data()

        if sensor_data is None:
            return

        print("\nSENSOR READINGS")
        print("------------------------------------")
        print("Entry ID:", sensor_data["entry_id"])
        print("Timestamp:", sensor_data["timestamp"])
        print("Fruit:", FRUIT_TYPE)
        print("MQ-135:", sensor_data["mq135"])
        print("MQ-3:", sensor_data["mq3"])
        print("MQ-4:", sensor_data["mq4"])
        print("Temperature:", sensor_data["temperature"], "°C")
        print("Humidity:", sensor_data["humidity"], "%")
        print("Days stored:", sensor_data["days_stored"])

        print("\nRunning Random Forest prediction...")

        label, agreement, votes = predict_freshness(
            model_package,
            sensor_data
        )

        print("\nFOOD FRESHNESS RESULT")
        print("------------------------------------")
        print("Predicted freshness:", label)
        print("Voting agreement:", f"{agreement:.2f}%")

        print("\nTree voting details:")

        for class_number, class_label in sorted(
            model_package["labels"].items()
        ):

            print(
                f"{class_label}: "
                f"{votes.get(class_number, 0)} trees"
            )

        print("\nUploading result to ThingSpeak...")

        upload_prediction(label, agreement)

    except Exception as error:

        print("\nERROR:", error)

    print("\n====================================")
    print("       PROCESS COMPLETED")
    print("====================================")


if __name__ == "__main__":
    main()
