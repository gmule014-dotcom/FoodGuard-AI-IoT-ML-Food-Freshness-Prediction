# 🥬 FoodGuard AI
### IoT-Based Food Freshness Monitoring & Machine Learning Prediction System

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" />
  <img src="https://img.shields.io/badge/Machine%20Learning-Implemented-blueviolet?style=for-the-badge" />
  <img src="https://img.shields.io/badge/IoT-ESP32-orange?style=for-the-badge" />
</p>

<p align="center">
  <b>Smart Monitoring • AI-Powered Prediction • Reduced Food Waste</b>
</p>

---

## 📌 Overview

**FoodGuard AI** is an IoT-enabled food freshness monitoring and prediction system that combines sensor-based environmental monitoring, Machine Learning, cloud integration, and interactive data visualization.

The system is designed to monitor food storage conditions and analyze sensor readings to estimate food freshness and remaining shelf life.

By combining gas sensor readings with temperature, humidity, food category, and storage duration, FoodGuard AI aims to identify potential spoilage patterns and provide early warnings.

The project integrates an ESP32-based sensing concept with a Python-based Machine Learning pipeline and a FastAPI prediction service.

---

## 🎯 Problem Statement

Food spoilage is a major contributor to food wastage. Traditional freshness assessment methods often depend on visual inspection, smell, and manual observation.

These methods may not identify early spoilage indicators.

FoodGuard AI addresses this problem through:

- Continuous monitoring of storage conditions.
- Gas-level monitoring to identify potential spoilage patterns.
- Machine Learning-based freshness classification.
- Remaining shelf-life estimation.
- Historical sensor data analysis.
- Visual monitoring through a dashboard.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🌡️ Sensor Monitoring | Temperature and humidity monitoring |
| 🧪 Gas Monitoring | Gas sensor readings for spoilage-related analysis |
| 🧠 Freshness Prediction | ML-based freshness classification |
| ⏳ Shelf-Life Estimation | Regression-based remaining shelf-life prediction |
| 📊 Interactive Dashboard | Visualization of sensor readings and prediction results |
| ☁️ Cloud Integration | Cloud-based sensor data monitoring |
| ⚡ REST API | FastAPI-powered prediction endpoints |
| 🔔 Early Warning Concept | Identification of potentially abnormal sensor patterns |

---

## 🏗️ System Architecture

The following diagram represents the intended system workflow.

```mermaid
flowchart TD
    A["Food Storage Environment"] --> B["IoT Sensor Layer"]

    B --> C["ESP32 Microcontroller"]

    C --> D["Wi-Fi Communication"]

    D --> E["Cloud Data Integration"]

    E --> F["Data Processing"]

    F --> G["Machine Learning Pipeline"]

    G --> H["Freshness Classification"]

    G --> I["Shelf-Life Regression"]

    H --> J["FastAPI Prediction Service"]
    I --> J

    J --> K["Interactive Dashboard"]

    K --> L["Freshness Results"]
    K --> M["Sensor Visualizations"]
    K --> N["Prediction Insights"]
    K --> O["Warning Indicators"]
```

---

## 🔌 Hardware Components

The planned hardware configuration uses the following components:

| Component | Purpose |
|---|---|
| ESP32 | Microcontroller and Wi-Fi connectivity |
| MQ-135 Gas Sensor | Gas-level monitoring |
| DHT22 Sensor | Temperature and humidity monitoring |
| Insulated Enclosure | Food storage monitoring environment |
| Power Supply | Power for the electronic system |

**Note:** The current API also accepts MQ-3 and MQ-4 readings. These are additional software input fields and should not be interpreted as confirmed physical hardware components.

---

## 🧠 Machine Learning Architecture

FoodGuard AI uses two separate prediction components.

### 1. Freshness Classification

The classification model analyzes sensor and food-related features to predict the freshness category.

Inputs include:

- Food category
- MQ-135 reading
- MQ-3 reading
- MQ-4 reading
- Temperature
- Humidity
- Storage duration

The prediction pipeline uses decision-tree structures and tree voting as implemented in the API.

### 2. Remaining Shelf-Life Prediction

A separate regression model estimates the remaining shelf life in days.

The output includes:

- Estimated remaining shelf life.
- Shelf-life model status.
- Model validation warning.

**Model limitation:** The current API explicitly identifies synthetic-target shelf-life estimates as demonstration outputs. They must not be interpreted as validated food-safety measurements.

---

## 🔄 Machine Learning Workflow

```mermaid
flowchart TD
    A["Sensor Dataset"] --> B["Data Preprocessing"]

    B --> C["Feature Preparation"]

    C --> D["Freshness Model Training"]
    C --> E["Shelf-Life Model Training"]

    D --> F["Model Serialization"]
    E --> F

    F --> G["Saved Model Files"]

    G --> H["FastAPI"]

    H --> I["New Sensor Readings"]

    I --> J["Prediction"]

    J --> K["Freshness Status"]
    J --> L["Remaining Shelf Life"]
```

---

## 🛠️ Technology Stack

### Programming and Data Processing

- Python
- Pandas
- NumPy
- Scikit-learn

### Machine Learning

- Decision Tree-based prediction
- Tree voting
- Regression-based shelf-life estimation
- Pickle model serialization

### Backend

- FastAPI
- Uvicorn
- Pydantic
- REST API

### Dashboard and Visualization

- Streamlit
- Plotly
- Matplotlib
- Seaborn

### Hardware and IoT

- ESP32
- MQ-135
- DHT22
- Wi-Fi communication

### Cloud

- ThingSpeak / cloud integration components

---

## 📁 Project Structure

```text
FoodGuard-AI-IoT-ML-Food-Freshness-Prediction/
│
├── api/
│   └── main.py
│
├── backend/
│
├── cloud_integration/
│
├── dash_board/
│
├── data_processing/
│
├── dataset/
│
├── frontend/
│
├── machine_learning/
│
├── models/
│   ├── freshness_model.pkl
│   └── shelf_life_model.pkl
│
├── src/
│
├── requirements.txt
├── config.py
├── test_new_dataset.py
├── README.md
└── README_MIGRATION.md
```

---

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/gmule014-dotcom/FoodGuard-AI-IoT-ML-Food-Freshness-Prediction.git
```

### 2. Navigate to the Project

```bash
cd FoodGuard-AI-IoT-ML-Food-Freshness-Prediction
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

Ensure that FastAPI and Pydantic are included in your requirements:

```bash
pip install fastapi pydantic uvicorn
```

---

## 🚀 Running the FastAPI Backend

The FastAPI application is located inside the `api` directory.

Run the following command from the project root:

```bash
python -m uvicorn api.main:app --reload
```

After successful startup, access:

| Service | URL |
|---|---|
| API Home | http://127.0.0.1:8000/ |
| Health Check | http://127.0.0.1:8000/health |
| Model Information | http://127.0.0.1:8000/model-info |
| Swagger API Documentation | http://127.0.0.1:8000/docs |

**Important:** Ensure the trained model files are available in the `models/` directory before testing predictions.

---

## 🔗 API Documentation

FoodGuard AI exposes REST API endpoints through FastAPI.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | API home |
| GET | `/health` | Model health status |
| GET | `/model-info` | Model information |
| POST | `/predict` | Food freshness prediction |

### Example Prediction Request

**Endpoint:**

```http
POST /predict
```

**JSON Request:**

```json
{
  "fruit_type": "banana",
  "mq135": 450,
  "mq3": 320,
  "mq4": 280,
  "temperature": 5.5,
  "humidity": 65,
  "days_stored": 3
}
```

The API returns a structured response containing:

- Predicted freshness.
- Estimated remaining shelf life.
- Voting agreement percentage.
- Individual decision-tree votes.
- Sensor readings.
- Model version information.
- Shelf-life validation warnings.

These example values are illustrative test inputs, not measured sensor results.

---

## 📊 Dynamic Project Statistics

<p align="center">
  <img src="https://img.shields.io/github/stars/gmule014-dotcom/FoodGuard-AI-IoT-ML-Food-Freshness-Prediction?style=for-the-badge&logo=github&label=Stars" />
  <img src="https://img.shields.io/github/forks/gmule014-dotcom/FoodGuard-AI-IoT-ML-Food-Freshness-Prediction?style=for-the-badge&logo=github&label=Forks" />
  <img src="https://img.shields.io/github/issues/gmule014-dotcom/FoodGuard-AI-IoT-ML-Food-Freshness-Prediction?style=for-the-badge&label=Issues" />
  <img src="https://img.shields.io/github/last-commit/gmule014-dotcom/FoodGuard-AI-IoT-ML-Food-Freshness-Prediction?style=for-the-badge&label=Last%20Commit" />
</p>

<p align="center">
  <img src="https://github-readme-stats.vercel.app/api?username=gmule014-dotcom&show_icons=true&theme=tokyonight&hide_border=true" width="49%" />
  <img src="https://github-readme-stats.vercel.app/api/top-langs/?username=gmule014-dotcom&layout=compact&theme=tokyonight&hide_border=true" width="49%" />
</p>

*GitHub statistics are fetched dynamically from external services and may occasionally be unavailable.*

---

## 🔬 Current Development Status

| Module | Status |
|---|---|
| Project Repository | Available |
| Dataset Preparation | Implemented |
| ML Model Development | Implemented |
| Freshness Prediction API | Implemented |
| Shelf-Life Regression API | Implemented |
| Dashboard | Under development / integration |
| Hardware Integration | In progress |
| Cloud Integration | In progress |
| Real-World Model Validation | Pending |

---

## 🔮 Future Enhancements

- Integration of physical ESP32 sensor readings with the prediction API.
- Improved real-time cloud synchronization.
- More comprehensive food-category support.
- Collection of real-world food freshness datasets.
- Model performance evaluation using independent test data.
- Improved anomaly detection and early-warning mechanisms.
- Deployment of the prediction API and dashboard.

---

## ⚠️ Disclaimer

FoodGuard AI is an experimental food freshness monitoring and prediction project.

Machine Learning predictions are estimates based on available model inputs. They do not certify food safety, replace laboratory testing, or guarantee that food is safe to consume.

Real-world validation using independently assessed food samples is necessary before making food-safety claims.

---

## 👨‍💻 Contributors

Developed as a collaborative engineering project.

**GitHub:** [@gmule014-dotcom](https://github.com/gmule014-dotcom)

---

## ⭐ Support

If you find this project interesting, consider giving the repository a star!

[![GitHub Repository](https://img.shields.io/badge/View%20Repository-GitHub-black?style=for-the-badge&logo=github)](https://github.com/gmule014-dotcom/FoodGuard-AI-IoT-ML-Food-Freshness-Prediction)

---

<p align="center">
  <b>FoodGuard AI — Towards Smarter Food Monitoring and Reduced Food Waste 🌱</b>
</p>
