"""
FoodGuard AI - Pure Python Random Forest training pipeline
Multi-food-ready, but only learns foods actually present in the labelled CSV.
No pandas, NumPy, scikit-learn, or external ML dependencies required.
"""
import csv
import math
import json
import pickle
import random   
import shutil
from collections import Counter
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = BASE_DIR / "dataset" / "cleaned_dataset.csv"
MODEL_PATH = BASE_DIR / "models" / "freshness_model.pkl"
REPORT_PATH = BASE_DIR / "models" / "training_report.json"

NUMERIC_FEATURES = [
    "mq135", "mq3", "mq4", "temperature", "humidity", "days_stored"
]
FEATURE_PREFIX = "fruit_type="
LABELS = ["Fresh", "Semi-Fresh", "Spoiled"]
LABEL_TO_NUMBER = {label: i for i, label in enumerate(LABELS)}
NUMBER_TO_LABEL = {i: label for label, i in LABEL_TO_NUMBER.items()}

NUMBER_OF_TREES = 100
MAX_DEPTH = 7
MIN_SAMPLES_SPLIT = 8
MIN_SAMPLES_LEAF = 3
TEST_SIZE = 0.20
RANDOM_SEED = 42


def normalize_food(value):
    return " ".join(value.strip().lower().split())


def normalize_label(value):
    cleaned = value.strip().replace("_", "-").replace(" ", "-").lower()
    aliases = {
        "fresh": "Fresh",
        "semi-fresh": "Semi-Fresh",
        "semifresh": "Semi-Fresh",
        "spoiled": "Spoiled",
    }
    return aliases.get(cleaned)


def load_dataset():
    if not DATASET_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")

    with DATASET_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"fruit_type", *NUMERIC_FEATURES, "freshness_label"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing dataset columns: {sorted(missing)}")
        rows = list(reader)

    if not rows:
        raise ValueError("Dataset contains no records.")

    valid, rejected = [], []
    for row_number, row in enumerate(rows, start=2):
        food = normalize_food(row.get("fruit_type", ""))
        label = normalize_label(row.get("freshness_label", ""))
        try:
            values = [float(row[name]) for name in NUMERIC_FEATURES]
        except (TypeError, ValueError):
            rejected.append(row_number)
            continue

        if not food or label is None or not all(math.isfinite(v) for v in values):
            rejected.append(row_number)
            continue
        if values[4] < 0 or values[4] > 100 or values[5] < 0:
            rejected.append(row_number)
            continue

        valid.append({"food": food, "values": values, "label": label})

    if len(valid) < 10:
        raise ValueError(f"Only {len(valid)} valid rows; at least 10 are required.")

    counts = Counter(row["label"] for row in valid)
    if len(counts) < 2:
        raise ValueError("At least two freshness classes are required.")
    if any(count < 2 for count in counts.values()):
        raise ValueError("Each freshness class needs at least two records for a holdout split.")

    foods = sorted({row["food"] for row in valid})
    return valid, foods, rejected


def make_features(row, foods):
    # One-hot encoding avoids treating food names as an ordered number.
    return [1.0 if row["food"] == food else 0.0 for food in foods] + row["values"]


def gini(labels):
    if not labels:
        return 0.0
    counts = Counter(labels)
    n = len(labels)
    return 1.0 - sum((count / n) ** 2 for count in counts.values())


def majority_class(labels):
    counts = Counter(labels)
    return min(counts, key=lambda label: (-counts[label], label))


def find_best_split(X, y, indices, feature_indices, rng):
    best_score, best = float("inf"), None
    for feature_index in feature_indices:
        unique = sorted({X[i][feature_index] for i in indices})
        if len(unique) < 2:
            continue
        if len(unique) > 21:
            positions = [round(i * (len(unique) - 1) / 20) for i in range(21)]
            unique = [unique[i] for i in positions]
        thresholds = [(unique[i] + unique[i + 1]) / 2 for i in range(len(unique) - 1)]

        for threshold in thresholds:
            left = [i for i in indices if X[i][feature_index] <= threshold]
            right = [i for i in indices if X[i][feature_index] > threshold]
            if len(left) < MIN_SAMPLES_LEAF or len(right) < MIN_SAMPLES_LEAF:
                continue
            score = (len(left) * gini([y[i] for i in left]) +
                     len(right) * gini([y[i] for i in right])) / len(indices)
            if score < best_score:
                best_score = score
                best = (feature_index, threshold, left, right)
    return best


def build_tree(X, y, indices, depth, rng):
    labels = [y[i] for i in indices]
    prediction = majority_class(labels)
    if depth >= MAX_DEPTH or len(indices) < MIN_SAMPLES_SPLIT or len(set(labels)) == 1:
        return {"prediction": prediction}

    feature_count = len(X[0])
    candidate_count = max(1, int(math.sqrt(feature_count)))
    candidates = rng.sample(range(feature_count), min(candidate_count, feature_count))
    split = find_best_split(X, y, indices, candidates, rng)
    if split is None:
        return {"prediction": prediction}

    feature_index, threshold, left, right = split
    return {
        "feature_index": feature_index,
        "threshold": threshold,
        "left": build_tree(X, y, left, depth + 1, rng),
        "right": build_tree(X, y, right, depth + 1, rng),
        "prediction": prediction,
    }


def predict_tree(tree, features):
    if "feature_index" not in tree:
        return tree["prediction"]
    if features[tree["feature_index"]] <= tree["threshold"]:
        return predict_tree(tree["left"], features)
    return predict_tree(tree["right"], features)


def predict_forest(forest, features):
    votes = [predict_tree(tree, features) for tree in forest]
    counts = Counter(votes)
    return min(counts, key=lambda label: (-counts[label], label)), counts


def stratified_split(rows, test_size, seed):
    rng = random.Random(seed)
    by_label = {}
    for row in rows:
        by_label.setdefault(row["label"], []).append(row)
    train, test = [], []
    for label, group in sorted(by_label.items()):
        rng.shuffle(group)
        n_test = max(1, round(len(group) * test_size))
        if len(group) - n_test < 1:
            n_test = len(group) - 1
        test.extend(group[:n_test])
        train.extend(group[n_test:])
    rng.shuffle(train)
    rng.shuffle(test)
    return train, test


def metrics(y_true, y_pred):
    matrix = {label: {pred: 0 for pred in LABELS} for label in LABELS}
    for actual, predicted in zip(y_true, y_pred):
        matrix[NUMBER_TO_LABEL[actual]][NUMBER_TO_LABEL[predicted]] += 1

    per_class = {}
    for label in LABELS:
        tp = matrix[label][label]
        fp = sum(matrix[other][label] for other in LABELS if other != label)
        fn = sum(matrix[label][other] for other in LABELS if other != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[label] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
            "support": sum(matrix[label].values()),
        }
    accuracy = sum(matrix[label][label] for label in LABELS) / len(y_true)
    return round(accuracy, 4), matrix, per_class


def main():
    print("\n=== FoodGuard AI: Random Forest Training ===")
    rows, foods, rejected = load_dataset()
    print(f"Valid rows: {len(rows)} | Rejected rows: {len(rejected)}")
    print(f"Foods actually represented in labelled data: {foods}")
    print("Class distribution:", dict(Counter(r["label"] for r in rows)))

    train_rows, test_rows = stratified_split(rows, TEST_SIZE, RANDOM_SEED)
    X_train = [make_features(r, foods) for r in train_rows]
    y_train = [LABEL_TO_NUMBER[r["label"]] for r in train_rows]
    X_test = [make_features(r, foods) for r in test_rows]
    y_test = [LABEL_TO_NUMBER[r["label"]] for r in test_rows]

    forest = []
    for tree_no in range(NUMBER_OF_TREES):
        rng = random.Random(RANDOM_SEED + tree_no)
        bootstrap = [rng.randrange(len(X_train)) for _ in range(len(X_train))]
        forest.append(build_tree(X_train, y_train, bootstrap, 0, rng))
        if (tree_no + 1) % 10 == 0:
            print(f"Training trees: {tree_no + 1}/{NUMBER_OF_TREES}")

    y_pred = [predict_forest(forest, features)[0] for features in X_test]
    accuracy, confusion, per_class = metrics(y_test, y_pred)

    print(f"\nHoldout accuracy: {accuracy * 100:.2f}%")
    print("Confusion matrix (rows=actual, columns=predicted):")
    print(json.dumps(confusion, indent=2))
    print("Per-class metrics:")
    print(json.dumps(per_class, indent=2))

    feature_names = [f"{FEATURE_PREFIX}{food}" for food in foods] + NUMERIC_FEATURES
    package = {
        "model_version": 2,
        "model": forest,
        "food_types": foods,
        "feature_names": feature_names,
        "numeric_features": NUMERIC_FEATURES,
        "labels": NUMBER_TO_LABEL,
        "algorithm": "Custom Pure Python Random Forest",
        "tree_count": NUMBER_OF_TREES,
        "training_rows": len(train_rows),
        "testing_rows": len(test_rows),
        "dataset_food_types": foods,
        "accuracy": accuracy,
        "evaluation": {
            "accuracy": accuracy,
            "confusion_matrix": confusion,
            "per_class": per_class,
        },
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "synthetic_data_warning": "Metrics on synthetic data do not establish real-world food freshness accuracy.",
    }

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    if MODEL_PATH.exists():
        backup = MODEL_PATH.with_suffix(MODEL_PATH.suffix + ".bak")
        shutil.copy2(MODEL_PATH, backup)
        print(f"Previous model backed up to: {backup}")
    temp_path = MODEL_PATH.with_suffix(".tmp")
    with temp_path.open("wb") as f:
        pickle.dump(package, f, protocol=pickle.HIGHEST_PROTOCOL)
    temp_path.replace(MODEL_PATH)

    report = {
        "model_version": package["model_version"],
        "algorithm": package["algorithm"],
        "foods_in_training_data": foods,
        "training_rows": len(train_rows),
        "testing_rows": len(test_rows),
        "rejected_rows": rejected,
        "evaluation": package["evaluation"],
        "synthetic_data_warning": package["synthetic_data_warning"],
        "trained_at_utc": package["trained_at_utc"],
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nModel saved: {MODEL_PATH}")
    print(f"Training report saved: {REPORT_PATH}")
    print("Important: only foods in the labelled CSV are prediction-enabled.")


if __name__ == "__main__":
    main()
