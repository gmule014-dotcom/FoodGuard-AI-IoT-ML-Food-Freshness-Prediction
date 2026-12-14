# FoodGuard AI upgrade - safe migration

## Included files
- `machine_learning/train_model.py`: pure-Python Random Forest training script.
- `api/main.py`: FastAPI API, compatible with both the new model package and the old package.
- `models/training_report.json`: generated after training (not included yet).

## Before replacing files
1. Stop FastAPI and Express.
2. Back up your current `api/main.py`, `machine_learning/train_model.py`, and `models/freshness_model.pkl`.
3. Keep your current dataset. Do not add fabricated rows for new food types.

## Install / run
No new ML package is required. This version avoids pandas, NumPy, and scikit-learn.

From the project root (`D:\Document\Food Guard`):

```powershell
python machine_learning\train_model.py
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

Open:
- `http://127.0.0.1:8000/health`
- `http://127.0.0.1:8000/model-info`
- `http://127.0.0.1:8000/docs`

## Important current dataset limitation
The supplied CSV contains 300 synthetic Banana records only, with `Fresh`, `Semi-Fresh`, and `Spoiled` labels. Therefore, after training, Banana is the only prediction-enabled food. The architecture automatically learns any additional food category when real labelled rows for it are added to the same CSV.

Do not add Apple, Milk, Chicken, etc. to the training CSV by copying Banana readings or randomly generating class values. That would produce misleading evaluation and predictions.

## API compatibility
- `POST /predict` remains the endpoint.
- Request key `fruit_type` remains unchanged.
- All existing sensor reading keys remain unchanged.
- Response keys `predicted_freshness`, `remaining_shelf_life_days`, `voting_agreement_percentage`, `tree_votes`, and `sensor_readings` remain.
- `remaining_shelf_life_days` is now `null` until a validated time-to-spoilage target is collected. The previous fixed Fresh=4, Semi-Fresh=2, Spoiled=0 rule was illustrative, not a learned estimate.
- `/model-info` retains `supported_fruits` and adds `supported_foods`.

The Express backend should continue to call the same FastAPI endpoint. MongoDB should accept `remaining_shelf_life_days: null` if its schema permits nullable Number values. Check the existing Mongoose schema before deploying this change.

## Sensor bounds
The API validates gas readings from 0 to 4095 (raw ESP32 12-bit ADC scale), temperature from -20 to 80 C, and humidity from 0 to 100%. Confirm that your firmware actually sends raw 12-bit ADC values. If it sends a different scale, adjust the bounds deliberately.

## Validation warning
The current dataset is synthetic. Holdout metrics are only software-pipeline checks, not evidence of food spoilage detection accuracy. The reported tree voting agreement is not calibrated confidence. A real shelf-life regressor needs repeated observations and a documented target: measured time remaining until a defined spoilage endpoint.
