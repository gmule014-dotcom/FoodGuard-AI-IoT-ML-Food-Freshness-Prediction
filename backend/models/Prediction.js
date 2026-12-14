
const mongoose = require("mongoose");

const PredictionSchema = new mongoose.Schema(
    {
        fruit_type: {
            type: String,
            required: true,
            trim: true
        },

        predicted_freshness: {
            type: String,
            required: true,
            enum: ["Fresh", "Semi-Fresh", "Spoiled"]
        },

        remaining_shelf_life_days: {
            type: Number,
            default: null,
            min: 0
        },

        shelf_life_status: {
            type: String,
            default: "not_estimated"
        },

        shelf_life_warning: {
            type: String,
            default: null
        },

        voting_agreement_percentage: {
            type: Number,
            default: null
        },

        tree_votes: {
            type: mongoose.Schema.Types.Mixed,
            default: null
        },

        freshness_model_version: {
            type: Number,
            default: null
        },

        shelf_life_model_version: {
            type: Number,
            default: null
        },

        sensor_readings: {
            mq135: {
                type: Number,
                required: true
            },

            mq3: {
                type: Number,
                required: true
            },

            mq4: {
                type: Number,
                required: true
            },

            temperature: {
                type: Number,
                required: true
            },

            humidity: {
                type: Number,
                required: true
            },

            days_stored: {
                type: Number,
                required: true
            }
        }
    },
    {
        timestamps: true
    }
);

module.exports = mongoose.model(
    "Prediction",
    PredictionSchema
);
