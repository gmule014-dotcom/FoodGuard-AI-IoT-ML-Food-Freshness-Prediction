
import os

# =====================================
# THINGSPEAK CONFIGURATION
# =====================================

THINGSPEAK_WRITE_KEY = os.getenv(
    "THINGSPEAK_WRITE_KEY", ""
)

THINGSPEAK_READ_KEY = os.getenv(
    "THINGSPEAK_READ_KEY", ""
)

THINGSPEAK_CHANNEL_ID = "3614253"

THINGSPEAK_URL = "https://api.thingspeak.com/update"


# =====================================
# FOODGUARD MODEL CONFIGURATION
# =====================================

FRUIT_TYPE = "Banana"

FRESHNESS_CLASSES = [
    "Fresh",
    "Semi-Fresh",
    "Spoiled"
]

# Prototype shelf-life estimates.
# These are illustrative, not validated food-safety values.

SHELF_LIFE_ESTIMATES = {
    "Fresh": 4,
    "Semi-Fresh": 2,
    "Spoiled": 0
}
