
require("dotenv").config();

const mongoose = require("mongoose");
const Prediction = require("./models/Prediction");

const express = require("express");
const axios = require("axios");
const cors = require("cors");

const app = express();

app.use(cors());
app.use(express.json());

const PORT = process.env.PORT || 5000;

const FASTAPI_URL =
    process.env.FASTAPI_URL || "http://127.0.0.1:8000";

const THINGSPEAK_URL =
    "https://api.thingspeak.com/update.json";

const THINGSPEAK_CHANNEL_ID =
    process.env.THINGSPEAK_CHANNEL_ID;

const THINGSPEAK_WRITE_API_KEY =
    process.env.THINGSPEAK_WRITE_API_KEY;

const THINGSPEAK_INTERVAL = 15000;

let lastThingSpeakUpdate = 0;


// --------------------------------------------------
// SENSOR VALIDATION
// --------------------------------------------------

function validateReadings(readings) {
    if (!readings || typeof readings !== "object") {
        return "Invalid sensor data";
    }

    const requiredFields = [
        "mq135",
        "mq3",
        "mq4",
        "temperature",
        "humidity",
        "days_stored"
    ];

    for (const field of requiredFields) {
        if (
            readings[field] === undefined ||
            readings[field] === null ||
            readings[field] === "" ||
            !Number.isFinite(Number(readings[field]))
        ) {
            return `Invalid or missing sensor value: ${field}`;
        }
    }

    return null;
}


// --------------------------------------------------
// THINGSPEAK INTEGRATION
// --------------------------------------------------

async function sendToThingSpeak(readings) {

    if (
        !THINGSPEAK_WRITE_API_KEY ||
        !THINGSPEAK_CHANNEL_ID
    ) {
        return {
            success: false,
            message: "ThingSpeak credentials are missing"
        };
    }

    const now = Date.now();

    if (now - lastThingSpeakUpdate < THINGSPEAK_INTERVAL) {
        return {
            success: false,
            skipped: true,
            message: "ThingSpeak 15-second interval not reached"
        };
    }

    const validationError = validateReadings(readings);

    if (validationError) {
        return {
            success: false,
            message: validationError
        };
    }

    try {
        const params = new URLSearchParams({
            api_key: THINGSPEAK_WRITE_API_KEY,
            field1: String(readings.mq135),
            field2: String(readings.mq3),
            field3: String(readings.mq4),
            field4: String(readings.temperature),
            field5: String(readings.humidity),
            field6: String(readings.days_stored)
        });

        const response = await axios.post(
            THINGSPEAK_URL,
            params,
            {
                headers: {
                    "Content-Type":
                        "application/x-www-form-urlencoded"
                },
                timeout: 8000
            }
        );

        const entryId = Number(response.data.entry_id);

        if (!Number.isInteger(entryId) || entryId <= 0) {
            return {
                success: false,
                message: "ThingSpeak rejected the update"
            };
        }

        lastThingSpeakUpdate = now;

        console.log("ThingSpeak Entry ID:", entryId);

        return {
            success: true,
            entry_id: entryId,
            message: "Uploaded successfully"
        };

    } catch (error) {
        console.error("ThingSpeak error:", error.message);

        return {
            success: false,
            message: error.message
        };
    }
}


// --------------------------------------------------
// COMMON AI PREDICTION AND DATABASE FUNCTION
// --------------------------------------------------

async function generateAndSavePrediction(readings) {

    const validationError = validateReadings(readings);

    if (validationError) {
        throw new Error(validationError);
    }

    const predictionInput = {
        fruit_type: readings.fruit_type || "banana",

        mq135: Number(readings.mq135),
        mq3: Number(readings.mq3),
        mq4: Number(readings.mq4),

        temperature: Number(readings.temperature),
        humidity: Number(readings.humidity),

        days_stored: Number(readings.days_stored)
    };


    // Send readings to FastAPI

    const response = await axios.post(
        `${FASTAPI_URL}/predict`,
        predictionInput,
        {
            timeout: 15000
        }
    );

    const result = response.data;

    if (
        !result ||
        !result.predicted_freshness ||
        !result.sensor_readings
    ) {
        throw new Error("Invalid prediction response from FastAPI");
    }


    // Save prediction and readings to MongoDB

    const savedPrediction = await Prediction.create({

        fruit_type: result.fruit_type,

        predicted_freshness:
            result.predicted_freshness,

        remaining_shelf_life_days:
            result.remaining_shelf_life_days ?? null,

        shelf_life_status:
            result.shelf_life_status || "not_estimated",

        shelf_life_warning:
            result.shelf_life_warning || null,

        voting_agreement_percentage:
            result.voting_agreement_percentage ?? null,

        tree_votes:
            result.tree_votes ?? null,

        freshness_model_version:
            result.freshness_model_version ?? null,

        shelf_life_model_version:
            result.shelf_life_model_version ?? null,

        sensor_readings:
            result.sensor_readings
    });

    return {
        prediction: result,
        savedPrediction
    };
}


// --------------------------------------------------
// HOME ROUTE
// --------------------------------------------------

app.get("/", (req, res) => {

    res.json({
        message: "Welcome to FoodGuard AI Backend",
        status: "Running",
        version: "2.1.0"
    });

});


// --------------------------------------------------
// LIVE DASHBOARD DATA
// --------------------------------------------------

app.get("/api/live", async (req, res) => {

    try {

        const latest = await Prediction.findOne()
            .sort({ createdAt: -1 });

        if (!latest) {

            return res.status(200).json({
                available: false,
                message: "No sensor readings available yet"
            });

        }

        res.status(200).json({

            available: true,

            last_updated: latest.createdAt,

            sensor_readings: latest.sensor_readings,

            prediction: {

                fruit_type: latest.fruit_type,

                predicted_freshness:
                    latest.predicted_freshness,

                remaining_shelf_life_days:
                    latest.remaining_shelf_life_days,

                shelf_life_status:
                    latest.shelf_life_status,

                shelf_life_warning:
                    latest.shelf_life_warning,

                voting_agreement_percentage:
                    latest.voting_agreement_percentage,

                tree_votes:
                    latest.tree_votes,

                freshness_model_version:
                    latest.freshness_model_version,

                shelf_life_model_version:
                    latest.shelf_life_model_version
            }

        });

    } catch (error) {

        res.status(500).json({
            message: "Unable to fetch live dashboard data",
            error: error.message
        });

    }

});


// --------------------------------------------------
// PREDICTION HISTORY
// --------------------------------------------------

app.get("/api/predictions", async (req, res) => {

    try {

        const predictions = await Prediction.find()
            .sort({ createdAt: -1 })
            .limit(100);

        res.status(200).json({

            count: predictions.length,

            predictions

        });

    } catch (error) {

        res.status(500).json({
            message: "Unable to fetch prediction history",
            error: error.message
        });

    }

});


// --------------------------------------------------
// HEALTH CHECK
// --------------------------------------------------

app.get("/api/health", async (req, res) => {

    try {

        const response = await axios.get(
            `${FASTAPI_URL}/health`,
            { timeout: 5000 }
        );

        res.json({

            backend: "Running",

            fastapi: response.data,

            mongodb:
                mongoose.connection.readyState === 1
                    ? "Connected"
                    : "Disconnected"

        });

    } catch (error) {

        res.status(503).json({

            backend: "Running",

            fastapi: "Unavailable",

            mongodb:
                mongoose.connection.readyState === 1
                    ? "Connected"
                    : "Disconnected",

            error: error.message

        });

    }

});


// --------------------------------------------------
// THINGSPEAK STATUS
// --------------------------------------------------

app.get("/api/thingspeak/status", (req, res) => {

    res.json({

        configured: Boolean(
            THINGSPEAK_CHANNEL_ID &&
            THINGSPEAK_WRITE_API_KEY
        ),

        channel_id: THINGSPEAK_CHANNEL_ID || null,

        service: "ThingSpeak",

        status: "Configuration check only"

    });

});


// --------------------------------------------------
// SENSOR ENDPOINT
// SENSOR -> FASTAPI -> MONGODB -> THINGSPEAK
// --------------------------------------------------

app.post("/api/sensors", async (req, res) => {

    try {

        const readings = req.body;

        const validationError =
            validateReadings(readings);

        if (validationError) {

            return res.status(400).json({
                message: validationError
            });

        }


        // 1. Generate prediction and save to MongoDB

        const {
            prediction,
            savedPrediction
        } = await generateAndSavePrediction(readings);


        // 2. Upload readings to ThingSpeak

        const thingspeakResult = await sendToThingSpeak(
            prediction.sensor_readings || readings
        );


        // 3. Return combined result

        res.status(200).json({

            message: "Sensor data processed successfully",

            sensor_readings:
                prediction.sensor_readings || readings,

            prediction,

            database_id: savedPrediction._id,

            thingspeak: thingspeakResult

        });

    } catch (error) {

        console.error(
            "Sensor processing error:",
            error.message
        );

        res.status(500).json({

            message: "Sensor processing failed",

            error: error.message

        });

    }

});


// --------------------------------------------------
// MANUAL AI PREDICTION ENDPOINT
// --------------------------------------------------

app.post("/api/predict", async (req, res) => {

    try {

        const {
            prediction,
            savedPrediction
        } = await generateAndSavePrediction(req.body);


        // Upload readings to ThingSpeak

        const thingspeakResult = await sendToThingSpeak(
            prediction.sensor_readings || req.body
        );


        res.status(200).json({

            message: "Prediction generated and saved successfully",

            prediction,

            database_id: savedPrediction._id,

            thingspeak: thingspeakResult

        });

    } catch (error) {

        console.error(
            "Prediction error:",
            error.message
        );

        res.status(500).json({

            message: "Prediction or database saving failed",

            error: error.message

        });

    }

});


// --------------------------------------------------
// START SERVER
// --------------------------------------------------

if (!process.env.MONGODB_URI) {

    console.error("MONGODB_URI is missing from .env file");

    process.exit(1);

}

mongoose.connect(process.env.MONGODB_URI)

    .then(() => {

        console.log("MongoDB Atlas connected successfully!");

        app.listen(PORT, () => {

            console.log("FoodGuard AI Backend Started");

            console.log(`Server: http://localhost:${PORT}`);

            console.log(`FastAPI: ${FASTAPI_URL}`);

            console.log(
                "ThingSpeak:",
                THINGSPEAK_CHANNEL_ID &&
                THINGSPEAK_WRITE_API_KEY
                    ? "Configured"
                    : "Not configured"
            );

        });

    })

    .catch((error) => {

        console.error(
            "MongoDB connection failed:",
            error.message
        );

    });
