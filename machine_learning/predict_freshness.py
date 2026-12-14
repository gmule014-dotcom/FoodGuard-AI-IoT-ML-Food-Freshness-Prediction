
import pickle
from pathlib import Path
from collections import Counter

# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "freshness_model.pkl"

FEATURE_NAMES = [
    "fruit_type",
    "mq135",
    "mq3",
    "mq4",
    "temperature",
    "humidity",
    "days_stored"
]


# ==========================================
# 2. LOAD TRAINED MODEL
# ==========================================

def load_model():

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "Trained model not found. "
            "Run machine_learning/train_model.py first."
        )

    with open(MODEL_PATH, "rb") as file:
        model_package = pickle.load(file)

    return model_package


# ==========================================
# 3. PREPARE USER INPUT
# ==========================================

def prepare_input(model_package, fruit_type, mq135, mq3,
                  mq4, temperature, humidity, days_stored):

    fruit_map = model_package["fruit_map"]

    fruit_type = fruit_type.strip().title()

    if fruit_type not in fruit_map:
        raise ValueError(
            f"Fruit '{fruit_type}' was not included in training. "
            f"Available fruits: {', '.join(fruit_map.keys())}"
        )

    features = [
        float(fruit_map[fruit_type]),
        float(mq135),
        float(mq3),
        float(mq4),
        float(temperature),
        float(humidity),
        float(days_stored)
    ]

    return features


# ==========================================
# 4. PREDICT USING ONE DECISION TREE
# ==========================================

def predict_tree(tree, features):

    if "feature_index" not in tree:
        return tree["prediction"]

    feature_index = tree["feature_index"]
    threshold = tree["threshold"]

    if features[feature_index] <= threshold:
        return predict_tree(tree["left"], features)

    return predict_tree(tree["right"], features)


# ==========================================
# 5. RANDOM FOREST PREDICTION
# ==========================================

def predict_freshness(model_package, features):

    forest = model_package["model"]

    predictions = [
        predict_tree(tree, features)
        for tree in forest
    ]

    votes = Counter(predictions)

    predicted_class = votes.most_common(1)[0][0]

    label = model_package["labels"][predicted_class]

    total_votes = len(forest)

    vote_percentage = (
        votes[predicted_class] / total_votes
    ) * 100

    return label, vote_percentage, votes


# ==========================================
# 6. DISPLAY RESULTS
# ==========================================

def display_result(label, vote_percentage, votes, total_trees):

    print("\n====================================")
    print("       FOODGUARD AI RESULT")
    print("====================================")

    print("Food Freshness:", label)

    print(
        f"Forest voting agreement: "
        f"{vote_percentage:.2f}%"
    )

    print("\nTree Voting Details:")

    for class_number, class_label in sorted(
        {0: "Fresh", 1: "Semi-Fresh", 2: "Spoiled"}.items()
    ):
        count = votes.get(class_number, 0)

        print(
            f"{class_label}: {count}/{total_trees} trees"
        )

    print("====================================")

    print(
        "\nNote: Voting agreement is not a calibrated "
        "probability or a food-safety guarantee."
    )


# ==========================================
# 7. MAIN PROGRAM
# ==========================================

def main():

    print("\n====================================")
    print("       FOODGUARD AI")
    print(" Food Freshness Prediction System")
    print("====================================")

    try:

        # Load model
        model_package = load_model()

        print("\nModel loaded successfully!")

        print(
            "Supported fruits:",
            ", ".join(model_package["fruit_map"].keys())
        )

        print("\nEnter Food Sensor Readings:")

        # Collect input
        fruit_type = input("Fruit type: ")

        mq135 = float(input("MQ-135 reading: "))
        mq3 = float(input("MQ-3 reading: "))
        mq4 = float(input("MQ-4 reading: "))

        temperature = float(
            input("Temperature (Celsius): ")
        )

        humidity = float(
            input("Humidity (%): ")
        )

        days_stored = float(
            input("Days stored: ")
        )

        if not 0 <= humidity <= 100:
            raise ValueError("Humidity must be between 0 and 100.")

        if days_stored < 0:
            raise ValueError("Days stored cannot be negative.")

        # Prepare features
        features = prepare_input(
            model_package,
            fruit_type,
            mq135,
            mq3,
            mq4,
            temperature,
            humidity,
            days_stored
        )

        # Predict
        label, vote_percentage, votes = predict_freshness(
            model_package,
            features
        )

        # Display
        display_result(
            label,
            vote_percentage,
            votes,
            len(model_package["model"])
        )

    except ValueError as error:
        print("\nInput Error:", error)

    except FileNotFoundError as error:
        print("\nFile Error:", error)

    except Exception as error:
        print("\nUnexpected Error:", error)


if __name__ == "__main__":
    main()
