import urllib.request
import urllib.parse
import urllib.error


# ThingSpeak Write API Key
WRITE_API_KEY = "3D1NCOJ8JNXHBW7F"

def upload_prediction_to_thingspeak(prediction):

    url = "https://api.thingspeak.com/update"

    data = {
        "api_key": WRITE_API_KEY,
        "field4": prediction
    }

    encoded_data = urllib.parse.urlencode(data).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=encoded_data,
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            result = response.read().decode("utf-8").strip()

        if result and result != "0":
            print("Prediction uploaded successfully!")
            print("ThingSpeak Entry ID:", result)
            return True

        print("Upload failed. ThingSpeak returned:", result)
        return False

    except urllib.error.HTTPError as error:
        print("HTTP Error:", error.code)
        print(error.read().decode("utf-8"))
        return False

    except Exception as error:
        print("Upload error:", error)
        return False
