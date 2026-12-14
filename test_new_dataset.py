
import csv
import pickle
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "freshness_model.pkl"
DATASET_PATH = BASE_DIR / "dataset" / "new_food_test_dataset.csv"
OUTPUT_PATH = BASE_DIR / "dataset" / "new_food_test_predictions.csv"

# Load trained model
with open(MODEL_PATH, "rb") as file:
    saved_data = pickle.load(file)

tree = saved_data["model"]
label_map = saved_data["label_map"]
feature_names = saved_data["feature_names"]

reverse_label_map = {
    value: key for key, value in label_map.items()
}

# Decision Tree prediction function
def predict_tree(node, features):
    if node["type"] == "leaf":
        return node["prediction"]

    feature_index = node["feature"]
    threshold = node["threshold"]

    if features[feature_index] <= threshold:
        return predict_tree(node["left"], features)

    return predict_tree(node["right"], features)


# Read dataset and predict
results = []

with open(DATASET_PATH, "r", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        features = [
            float(row[name]) for name in feature_names
        ]

        prediction_code = predict_tree(tree, features)
        predicted_status = reverse_label_map[prediction_code]

        row["predicted_freshness"] = predicted_status
        row["predicted_code"] = prediction_code

        results.append(row)

# Save predictions
with open(OUTPUT_PATH, "w", newline="") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=list(results[0].keys())
    )
    writer.writeheader()
    writer.writerows(results)

# Compare against example labels
correct = sum(
    row["actual_freshness"] == row["predicted_freshness"]
    for row in results
)

accuracy = correct / len(results) * 100

print("\n========== ML MODEL TEST RESULTS ==========")
print("Total records:", len(results))
print("Correct predictions:", correct)
print("Incorrect predictions:", len(results) - correct)
print(f"Agreement with example labels: {accuracy:.2f}%")

print("\nIndividual predictions:")

for row in results:
    print(
        row["sample_id"],
        "| Actual:", row["actual_freshness"],
        "| Predicted:", row["predicted_freshness"]
    )

print("\nPredictions saved to:")
print(OUTPUT_PATH)
