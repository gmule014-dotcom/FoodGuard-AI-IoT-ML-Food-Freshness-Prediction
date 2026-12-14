
"""
FoodGuard AI - Shelf-Life Prediction
Separate Random Forest Regression Model

IMPORTANT:
The current 4,200-row dataset contains synthetic shelf-life targets.
This model is for software pipeline testing only, not real-world
food shelf-life or food-safety predictions.
"""

import csv
import json
import math
import pickle
import random
import shutil

from pathlib import Path
from datetime import datetime, timezone
from collections import Counter


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_PATH = BASE_DIR / "dataset" / "cleaned_dataset.csv"

MODEL_PATH = BASE_DIR / "models" / "shelf_life_model.pkl"

REPORT_PATH = BASE_DIR / "models" / "shelf_life_training_report.json"


# --------------------------------------------------
# 2. MODEL CONFIGURATION
# --------------------------------------------------

NUM_TREES = 60
MAX_DEPTH = 7

MIN_SAMPLES_SPLIT = 10
MIN_SAMPLES_LEAF = 4

TEST_SIZE = 0.20
RANDOM_SEED = 42

NUMERIC_FEATURES = [
    "mq135",
    "mq3",
    "mq4",
    "temperature",
    "humidity",
    "days_stored"
]

TARGET = "remaining_shelf_life_days"


# --------------------------------------------------
# 3. LOAD DATASET
# --------------------------------------------------

def load_dataset():

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    with open(
        DATASET_PATH,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        required_columns = {
            "fruit_type",
            TARGET,
            *NUMERIC_FEATURES
        }

        missing = required_columns - set(
            reader.fieldnames or []
        )

        if missing:
            raise ValueError(
                f"Missing columns: {sorted(missing)}"
            )

        raw_rows = list(reader)

    rows = []
    rejected = 0

    for row in raw_rows:

        try:

            food = row["fruit_type"].strip().lower()

            features = [
                float(row[column])
                for column in NUMERIC_FEATURES
            ]

            target = float(row[TARGET])

            if not food:
                raise ValueError("Missing food type")

            if not all(math.isfinite(x) for x in features):
                raise ValueError("Invalid feature")

            if not math.isfinite(target) or target < 0:
                raise ValueError("Invalid target")

            if not 0 <= features[4] <= 100:
                raise ValueError("Invalid humidity")

            if features[5] < 0:
                raise ValueError("Invalid storage days")

            rows.append({
                "food": food,
                "features": features,
                "target": target
            })

        except (ValueError, TypeError, KeyError):
            rejected += 1

    if len(rows) < 30:
        raise ValueError(
            "At least 30 valid records are required."
        )

    return rows, rejected


# --------------------------------------------------
# 4. FEATURE PREPARATION
# --------------------------------------------------

def prepare_features(rows, food_types):

    X = []
    y = []

    for row in rows:

        food_encoding = [
            1.0 if row["food"] == food else 0.0
            for food in food_types
        ]

        features = food_encoding + row["features"]

        X.append(features)
        y.append(row["target"])

    return X, y


# --------------------------------------------------
# 5. MEAN SQUARED ERROR
# --------------------------------------------------

def calculate_mse(values):

    if not values:
        return 0

    mean_value = sum(values) / len(values)

    return sum(
        (value - mean_value) ** 2
        for value in values
    ) / len(values)


# --------------------------------------------------
# 6. FIND BEST TREE SPLIT
# --------------------------------------------------

def find_best_split(X, y, indices, feature_indices):

    best_score = float("inf")
    best_split = None

    for feature_index in feature_indices:

        unique_values = sorted({
            X[i][feature_index]
            for i in indices
        })

        if len(unique_values) < 2:
            continue

        if len(unique_values) > 19:

            positions = [
                round(i * (len(unique_values) - 1) / 18)
                for i in range(19)
            ]

            unique_values = [
                unique_values[i]
                for i in positions
            ]

        thresholds = [
            (unique_values[i] + unique_values[i + 1]) / 2
            for i in range(len(unique_values) - 1)
        ]

        for threshold in thresholds:

            left = [
                i for i in indices
                if X[i][feature_index] <= threshold
            ]

            right = [
                i for i in indices
                if X[i][feature_index] > threshold
            ]

            if (
                len(left) < MIN_SAMPLES_LEAF
                or len(right) < MIN_SAMPLES_LEAF
            ):
                continue

            left_error = calculate_mse(
                [y[i] for i in left]
            )

            right_error = calculate_mse(
                [y[i] for i in right]
            )

            score = (
                len(left) * left_error
                + len(right) * right_error
            ) / len(indices)

            if score < best_score:

                best_score = score

                best_split = (
                    feature_index,
                    threshold,
                    left,
                    right
                )

    return best_split


# --------------------------------------------------
# 7. BUILD DECISION TREE
# --------------------------------------------------

def build_tree(X, y, indices, depth, rng):

    values = [y[i] for i in indices]

    prediction = sum(values) / len(values)

    if (
        depth >= MAX_DEPTH
        or len(indices) < MIN_SAMPLES_SPLIT
    ):

        return {
            "prediction": prediction
        }

    feature_count = len(X[0])

    candidate_count = max(
        1,
        int(math.sqrt(feature_count))
    )

    candidate_features = rng.sample(
        range(feature_count),
        min(candidate_count, feature_count)
    )

    split = find_best_split(
        X,
        y,
        indices,
        candidate_features
    )

    if split is None:

        return {
            "prediction": prediction
        }

    feature_index, threshold, left, right = split

    return {

        "feature_index": feature_index,

        "threshold": threshold,

        "left": build_tree(
            X, y, left, depth + 1, rng
        ),

        "right": build_tree(
            X, y, right, depth + 1, rng
        ),

        "prediction": prediction
    }


# --------------------------------------------------
# 8. TREE PREDICTION
# --------------------------------------------------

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


# --------------------------------------------------
# 9. RANDOM FOREST PREDICTION
# --------------------------------------------------

def predict_forest(forest, features):

    predictions = [
        predict_tree(tree, features)
        for tree in forest
    ]

    return sum(predictions) / len(predictions)


# --------------------------------------------------
# 10. MODEL EVALUATION
# --------------------------------------------------

def calculate_mae(actual, predicted):

    return sum(
        abs(a - p)
        for a, p in zip(actual, predicted)
    ) / len(actual)


def calculate_rmse(actual, predicted):

    return math.sqrt(
        sum(
            (a - p) ** 2
            for a, p in zip(actual, predicted)
        ) / len(actual)
    )


# --------------------------------------------------
# 11. MAIN TRAINING FUNCTION
# --------------------------------------------------

def main():

    print("\n====================================")
    print(" FOODGUARD AI - SHELF LIFE MODEL")
    print("====================================")

    rows, rejected = load_dataset()

    print("Valid records:", len(rows))
    print("Rejected records:", rejected)

    food_types = sorted({
        row["food"]
        for row in rows
    })

    print("Supported foods:", food_types)

    X, y = prepare_features(
        rows,
        food_types
    )

    # Random train-test split
    indices = list(range(len(X)))

    random.seed(RANDOM_SEED)
    random.shuffle(indices)

    test_count = max(
        1,
        round(len(indices) * TEST_SIZE)
    )

    test_indices = indices[:test_count]
    train_indices = indices[test_count:]

    X_train = [X[i] for i in train_indices]
    y_train = [y[i] for i in train_indices]

    X_test = [X[i] for i in test_indices]
    y_test = [y[i] for i in test_indices]

    # Train Random Forest
    forest = []

    print("\nTraining Random Forest Regressor...")

    for tree_number in range(NUM_TREES):

        rng = random.Random(
            RANDOM_SEED + tree_number
        )

        bootstrap_indices = [
            rng.randrange(len(X_train))
            for _ in range(len(X_train))
        ]

        tree = build_tree(
            X_train,
            y_train,
            bootstrap_indices,
            0,
            rng
        )

        forest.append(tree)

        if (tree_number + 1) % 10 == 0:

            print(
                f"Trees trained: {tree_number + 1}/{NUM_TREES}"
            )

    # Evaluate
    predictions = [
        predict_forest(forest, features)
        for features in X_test
    ]

    mae = calculate_mae(
        y_test,
        predictions
    )

    rmse = calculate_rmse(
        y_test,
        predictions
    )

    print("\nModel Evaluation")
    print("-------------------------")
    print(f"MAE:  {mae:.4f} days")
    print(f"RMSE: {rmse:.4f} days")

    # Check data provenance
    with open(
        DATASET_PATH,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        sources = Counter(
            (row.get("shelf_life_target_source") or "unspecified").strip()
            for row in reader
        )

    synthetic_only = (
        not sources
        or all(
            "synthetic" in source.lower()
            or "simulat" in source.lower()
            for source in sources
        )
    )

    feature_names = [
        f"fruit_type={food}"
        for food in food_types
    ] + NUMERIC_FEATURES

    # Model package
    model_package = {

        "model_type": "random_forest_regressor",

        "model_version": 1,

        "model": forest,

        "food_types": food_types,

        "feature_names": feature_names,

        "numeric_features": NUMERIC_FEATURES,

        "target": TARGET,

        "tree_count": NUM_TREES,

        "evaluation": {
            "mae_days": mae,
            "rmse_days": rmse
        },

        "synthetic_only": synthetic_only,

        "validated_for_food_safety": False,

        "target_sources": dict(sources),

        "trained_at": datetime.now(
            timezone.utc
        ).isoformat()
    }

    # Create models directory
    MODEL_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Back up existing shelf-life model only
    if MODEL_PATH.exists():

        shutil.copy2(
            MODEL_PATH,
            MODEL_PATH.with_suffix(".pkl.bak")
        )

    with open(MODEL_PATH, "wb") as file:

        pickle.dump(
            model_package,
            file
        )

    # Save report
    report = {

        "total_records": len(rows),

        "training_records": len(train_indices),

        "testing_records": len(test_indices),

        "rejected_records": rejected,

        "supported_foods": food_types,

        "target_sources": dict(sources),

        "MAE_days": round(mae, 4),

        "RMSE_days": round(rmse, 4),

        "synthetic_only": synthetic_only,

        "warning": (
            "Synthetic target values: pipeline testing only. "
            "Metrics do not represent real-world shelf-life accuracy."
            if synthetic_only else
            "Experimental target data detected. Validate on independent "
            "physical samples before making performance claims."
        )
    }

    with open(
        REPORT_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4
        )

    print("\n====================================")
    print(" TRAINING COMPLETED")
    print("====================================")

    print("Model saved:", MODEL_PATH)

    print("Report saved:", REPORT_PATH)

    if synthetic_only:

        print("\nWARNING:")
        print(
            "This model was trained using synthetic shelf-life "
            "targets. Do not treat its output as a real food "
            "shelf-life or safety prediction."
        )


if __name__ == "__main__":

    main()
