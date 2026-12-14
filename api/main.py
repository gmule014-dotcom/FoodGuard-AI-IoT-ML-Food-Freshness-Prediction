
import math
import pickle
from pathlib import Path
from collections import Counter

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

FRESHNESS_MODEL_PATH = BASE_DIR / "models" / "freshness_model.pkl"
SHELF_LIFE_MODEL_PATH = BASE_DIR / "models" / "shelf_life_model.pkl"


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="FoodGuard AI API",
    description="Food Freshness and Shelf-Life Prediction API",
    version="3.0.0"
)


# --------------------------------------------------
# INPUT DATA
# --------------------------------------------------

class FoodSensorData(BaseModel):

    class Config:
        extra = "ignore"

    fruit_type: str = Field(..., min_length=1)

    mq135: float = Field(..., ge=0, le=4095)
    mq3: float = Field(..., ge=0, le=4095)
    mq4: float = Field(..., ge=0, le=4095)

    temperature: float = Field(..., ge=-20, le=80)
    humidity: float = Field(..., ge=0, le=100)

    days_stored: float = Field(..., ge=0)


# --------------------------------------------------
# LOAD FRESHNESS MODEL
# --------------------------------------------------

def load_freshness_model():

    if not FRESHNESS_MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Freshness model not found: {FRESHNESS_MODEL_PATH}"
        )

    with open(FRESHNESS_MODEL_PATH, "rb") as file:
        package = pickle.load(file)

    required = {"model", "labels", "feature_names"}

    if not isinstance(package, dict):
        raise ValueError("Invalid freshness model package.")

    if not required.issubset(package):
        raise ValueError("Missing freshness model fields.")

    if not package["model"]:
        raise ValueError("Freshness model has no trees.")

    return package


# --------------------------------------------------
# LOAD SHELF-LIFE REGRESSION MODEL
# --------------------------------------------------

def load_shelf_life_model():

    if not SHELF_LIFE_MODEL_PATH.exists():
        print("Shelf-life model not found.")
        return None

    with open(SHELF_LIFE_MODEL_PATH, "rb") as file:
        package = pickle.load(file)

    required = {
        "model",
        "food_types",
        "numeric_features",
        "target"
    }

    if not isinstance(package, dict):
        raise ValueError("Invalid shelf-life model package.")

    if not required.issubset(package):
        raise ValueError("Missing shelf-life model fields.")

    if package.get("model_type") != "random_forest_regressor":
        raise ValueError("Incorrect shelf-life model type.")

    if not package["model"]:
        raise ValueError("Shelf-life model has no trees.")

    return package


# --------------------------------------------------
# INITIALIZE MODELS
# --------------------------------------------------

try:

    freshness_package = load_freshness_model()

    print("Freshness classification model loaded.")

except Exception as error:

    freshness_package = None

    print("Freshness model error:", error)


try:

    shelf_life_package = load_shelf_life_model()

    if shelf_life_package:
        print("Shelf-life regression model loaded.")

except Exception as error:

    shelf_life_package = None

    print("Shelf-life model error:", error)


# --------------------------------------------------
# DECISION TREE PREDICTION
# --------------------------------------------------

def predict_tree(tree, features):

    if "feature_index" not in tree:
        return tree["prediction"]

    feature_index = tree["feature_index"]

    if features[feature_index] <= tree["threshold"]:

        return predict_tree(
            tree["left"],
            features
        )

    return predict_tree(
        tree["right"],
        features
    )


# --------------------------------------------------
# BUILD FRESHNESS FEATURES
# --------------------------------------------------

def build_freshness_features(data, package):

    food = " ".join(
        data.fruit_type.strip().lower().split()
    )

    numeric = [
        float(data.mq135),
        float(data.mq3),
        float(data.mq4),
        float(data.temperature),
        float(data.humidity),
        float(data.days_stored)
    ]

    if not all(math.isfinite(value) for value in numeric):
        raise HTTPException(
            status_code=400,
            detail="Sensor readings must be finite numbers."
        )

    if package.get("model_version", 1) >= 2:

        supported = package.get("food_types", [])

        if food not in supported:

            raise HTTPException(
                status_code=400,
                detail={
                    "message": f"Food type '{data.fruit_type}' is not supported.",
                    "supported_foods": supported
                }
            )

        features = [
            1.0 if food == item else 0.0
            for item in supported
        ] + numeric

        return food, features

    # Legacy model support

    fruit_map = package.get("fruit_map", {})

    display_to_key = {
        str(key).strip().lower(): key
        for key in fruit_map
    }

    if food not in display_to_key:

        raise HTTPException(
            status_code=400,
            detail={
                "message": "Unsupported food type.",
                "supported_foods": list(fruit_map.keys())
            }
        )

    original_key = display_to_key[food]

    features = [
        float(fruit_map[original_key])
    ] + numeric

    return food, features


# --------------------------------------------------
# SHELF-LIFE REGRESSION PREDICTION
# --------------------------------------------------

def predict_remaining_shelf_life(data):

    if shelf_life_package is None:
        return {
            "remaining_shelf_life_days": None,
            "shelf_life_status": "model_not_loaded",
            "shelf_life_warning": "Shelf-life model is unavailable."
        }

    food = " ".join(
        data.fruit_type.strip().lower().split()
    )

    supported_foods = shelf_life_package["food_types"]

    if food not in supported_foods:

        return {
            "remaining_shelf_life_days": None,
            "shelf_life_status": "food_not_supported",
            "shelf_life_warning": "Food is not supported by the regression model."
        }

    numeric = [
        float(data.mq135),
        float(data.mq3),
        float(data.mq4),
        float(data.temperature),
        float(data.humidity),
        float(data.days_stored)
    ]

    food_encoding = [
        1.0 if food == item else 0.0
        for item in supported_foods
    ]

    features = food_encoding + numeric

    if len(features) != len(shelf_life_package["feature_names"]):
        raise ValueError("Shelf-life feature count mismatch.")

    forest = shelf_life_package["model"]

    predictions = [
        predict_tree(tree, features)
        for tree in forest
    ]

    predicted_days = sum(predictions) / len(predictions)

    predicted_days = max(0.0, predicted_days)

    # Round to one decimal place for dashboard display.
    predicted_days = round(predicted_days, 1)

    synthetic_only = shelf_life_package.get(
        "synthetic_only",
        True
    )

    return {
        "remaining_shelf_life_days": predicted_days,
        "shelf_life_status": (
            "synthetic_demo_only"
            if synthetic_only
            else "experimental_model_unvalidated"
        ),
        "shelf_life_warning": (
            "Demonstration estimate trained on synthetic targets. "
            "Not validated for real food shelf life or food safety."
            if synthetic_only
            else
            "Experimental model. Independent real-sample validation is required."
        )
    }


# --------------------------------------------------
# MAIN PREDICTION
# --------------------------------------------------

def run_prediction(data):

    if freshness_package is None:

        raise HTTPException(
            status_code=503,
            detail="Freshness model is not loaded."
        )

    food, features = build_freshness_features(
        data,
        freshness_package
    )

    forest = freshness_package["model"]

    predictions = [
        predict_tree(tree, features)
        for tree in forest
    ]

    votes = Counter(predictions)

    predicted_number = min(
        votes,
        key=lambda value: (-votes[value], value)
    )

    labels = freshness_package["labels"]

    freshness = labels[predicted_number]

    agreement = (
        votes[predicted_number] / len(forest)
    ) * 100

    # Separate regression model
    shelf_life_result = predict_remaining_shelf_life(data)

    return {

        "project": "FoodGuard AI",

        "fruit_type": data.fruit_type.strip().title(),

        "predicted_freshness": freshness,

        "remaining_shelf_life_days":
            shelf_life_result["remaining_shelf_life_days"],

        "shelf_life_status":
            shelf_life_result["shelf_life_status"],

        "shelf_life_warning":
            shelf_life_result["shelf_life_warning"],

        "voting_agreement_percentage":
            round(agreement, 2),

        "tree_votes": {
            labels[class_number]: count
            for class_number, count in votes.items()
        },

        "sensor_readings": {

            "mq135": data.mq135,
            "mq3": data.mq3,
            "mq4": data.mq4,

            "temperature": data.temperature,
            "humidity": data.humidity,

            "days_stored": data.days_stored
        },

        "freshness_model_version":
            freshness_package.get("model_version", 1),

        "shelf_life_model_version":
            shelf_life_package.get("model_version")
            if shelf_life_package else None,

        "note": (
            "Freshness classification and shelf-life regression "
            "are separate model outputs. Neither certifies food safety."
        )
    }


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "project": "FoodGuard AI",
        "status": "Online",
        "version": "3.0.0"
    }


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health_check():

    return {

        "status": (
            "healthy"
            if freshness_package is not None
            else "degraded"
        ),

        "freshness_model_loaded":
            freshness_package is not None,

        "shelf_life_model_loaded":
            shelf_life_package is not None
    }


# --------------------------------------------------
# MODEL INFORMATION
# --------------------------------------------------

@app.get("/model-info")
def model_info():

    if freshness_package is None:

        raise HTTPException(
            status_code=503,
            detail="Freshness model is not loaded."
        )

    foods = (
        freshness_package.get("food_types")
        or list(freshness_package.get("fruit_map", {}).keys())
    )

    return {

        "project": "FoodGuard AI",

        "freshness_model": {
            "loaded": True,
            "version": freshness_package.get("model_version", 1),
            "supported_foods": foods,
            "classes": list(
                freshness_package["labels"].values()
            )
        },

        "shelf_life_model": {

            "loaded": shelf_life_package is not None,

            "version": (
                shelf_life_package.get("model_version")
                if shelf_life_package else None
            ),

            "supported_foods": (
                shelf_life_package.get("food_types", [])
                if shelf_life_package else []
            ),

            "synthetic_only": (
                shelf_life_package.get("synthetic_only", True)
                if shelf_life_package else None
            ),

            "validated_for_food_safety": False
        }
    }


# --------------------------------------------------
# PREDICTION ENDPOINT
# --------------------------------------------------

@app.post("/predict")
def predict(data: FoodSensorData):

    try:

        return run_prediction(data)

    except HTTPException:

        raise

    except Exception as error:

        print("Prediction error:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Prediction failed. Check server logs."
        )
