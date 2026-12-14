
import csv
import pickle
import random
import math
from pathlib import Path
from collections import Counter

# ==========================================
# 1. CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_PATH = BASE_DIR / "dataset" / "cleaned_dataset.csv"
MODEL_PATH = BASE_DIR / "models" / "freshness_model.pkl"

LABELS = ["Fresh", "Semi-Fresh", "Spoiled"]

LABEL_TO_NUMBER = {
    "Fresh": 0,
    "Semi-Fresh": 1,
    "Spoiled": 2
}

NUMBER_TO_LABEL = {
    0: "Fresh",
    1: "Semi-Fresh",
    2: "Spoiled"
}

TEST_SIZE = 0.20
RANDOM_SEED = 42


# ==========================================
# 2. LOAD MODEL
# ==========================================

def load_model():

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "Model not found. Train the model first."
        )

    with open(MODEL_PATH, "rb") as file:
        return pickle.load(file)


# ==========================================
# 3. LOAD TEST DATA
# ==========================================

def load_test_data(model_package):

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            "Cleaned dataset not found."
        )

    fruit_map = model_package["fruit_map"]

    X = []
    y = []

    with open(DATASET_PATH, "r", encoding="utf-8-sig",
              newline="") as file:

        reader = csv.DictReader(file)

        for row in reader:

            fruit = row["fruit_type"].strip().title()

            label = (
                row["freshness_label"]
                .strip()
                .replace("_", "-")
                .title()
            )

            if fruit not in fruit_map:
                continue

            if label not in LABEL_TO_NUMBER:
                continue

            try:
                features = [
                    float(fruit_map[fruit]),
                    float(row["mq135"]),
                    float(row["mq3"]),
                    float(row["mq4"]),
                    float(row["temperature"]),
                    float(row["humidity"]),
                    float(row["days_stored"])
                ]

            except (ValueError, TypeError):
                continue

            if not all(math.isfinite(v) for v in features):
                continue

            X.append(features)
            y.append(LABEL_TO_NUMBER[label])

    if not X:
        raise ValueError("No valid test records found.")

    return X, y


# ==========================================
# 4. RECREATE TRAIN/TEST SPLIT
# ==========================================

def create_test_split(X, y):

    combined = list(zip(X, y))

    random.seed(RANDOM_SEED)
    random.shuffle(combined)

    split_index = int(
        len(combined) * (1 - TEST_SIZE)
    )

    test_data = combined[split_index:]

    X_test = [item[0] for item in test_data]
    y_test = [item[1] for item in test_data]

    return X_test, y_test


# ==========================================
# 5. DECISION TREE PREDICTION
# ==========================================

def predict_tree(tree, features):

    if "feature_index" not in tree:
        return tree["prediction"]

    feature_index = tree["feature_index"]
    threshold = tree["threshold"]

    if features[feature_index] <= threshold:

        return predict_tree(
            tree["left"], features
        )

    return predict_tree(
        tree["right"], features
    )


# ==========================================
# 6. RANDOM FOREST PREDICTION
# ==========================================

def predict_forest(forest, features):

    predictions = [
        predict_tree(tree, features)
        for tree in forest
    ]

    return Counter(predictions).most_common(1)[0][0]


# ==========================================
# 7. EVALUATE MODEL
# ==========================================

def evaluate_model(y_actual, y_predicted):

    total = len(y_actual)

    correct = sum(
        actual == predicted
        for actual, predicted
        in zip(y_actual, y_predicted)
    )

    accuracy = correct / total if total else 0

    print("\n========== MODEL ACCURACY ==========")
    print(f"Total test samples: {total}")
    print(f"Correct predictions: {correct}")
    print(f"Incorrect predictions: {total - correct}")
    print(f"Accuracy: {accuracy * 100:.2f}%")

    # Confusion matrix
    print("\n========== CONFUSION MATRIX ==========")
    print("Rows = Actual | Columns = Predicted")

    print(f"{'':>15}", end="")

    for label in LABELS:
        print(f"{label:>15}", end="")

    print()

    for actual_number, actual_label in enumerate(LABELS):

        print(f"{actual_label:>15}", end="")

        for predicted_number in range(3):

            count = sum(
                1
                for actual, predicted
                in zip(y_actual, y_predicted)
                if actual == actual_number
                and predicted == predicted_number
            )

            print(f"{count:>15}", end="")

        print()

    # Precision, recall and F1-score
    print("\n========== CLASSIFICATION REPORT ==========")

    for class_number, class_label in enumerate(LABELS):

        true_positive = sum(
            1 for actual, predicted
            in zip(y_actual, y_predicted)
            if actual == class_number
            and predicted == class_number
        )

        false_positive = sum(
            1 for actual, predicted
            in zip(y_actual, y_predicted)
            if actual != class_number
            and predicted == class_number
        )

        false_negative = sum(
            1 for actual, predicted
            in zip(y_actual, y_predicted)
            if actual == class_number
            and predicted != class_number
        )

        precision_denominator = (
            true_positive + false_positive
        )

        recall_denominator = (
            true_positive + false_negative
        )

        precision = (
            true_positive / precision_denominator
            if precision_denominator else 0
        )

        recall = (
            true_positive / recall_denominator
            if recall_denominator else 0
        )

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0
        )

        print(f"\n{class_label}")
        print(f"Precision: {precision * 100:.2f}%")
        print(f"Recall:    {recall * 100:.2f}%")
        print(f"F1-score:  {f1 * 100:.2f}%")


# ==========================================
# 8. MAIN FUNCTION
# ==========================================

def main():

    print("\n====================================")
    print(" FOODGUARD AI - MODEL TESTING")
    print("====================================")

    try:

        print("\nLoading trained model...")

        model_package = load_model()

        print("Model loaded successfully.")

        print("\nLoading cleaned dataset...")

        X, y = load_test_data(model_package)

        print("Valid records:", len(X))

        X_test, y_test = create_test_split(X, y)

        print("Test records:", len(X_test))

        forest = model_package["model"]

        print("\nRunning predictions...")

        y_predicted = [
            predict_forest(forest, features)
            for features in X_test
        ]

        evaluate_model(y_test, y_predicted)

        print("\n====================================")
        print(" MODEL TESTING COMPLETED")
        print("====================================")

    except Exception as error:
        print("\nERROR:", error)


if __name__ == "__main__":
    main()
