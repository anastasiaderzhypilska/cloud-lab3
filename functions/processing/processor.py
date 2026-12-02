import hashlib
import json


def process_measurement(data):
    sensor_type = data["sensor_type"]
    value = float(data["value"])
    result = dict(data)

    if sensor_type == "temperature":
        if not -80 <= value <= 100:
            raise ValueError("Invalid temperature")

        result["value_fahrenheit"] = round(
            value * 9 / 5 + 32, 2
        )
        result["anomaly"] = value < 18 or value > 30

    elif sensor_type == "humidity":
        if not 0 <= value <= 100:
            raise ValueError("Invalid humidity")

        result["anomaly"] = value < 40 or value > 70

    elif sensor_type == "illuminance":
        if not 0 <= value <= 200000:
            raise ValueError("Invalid illuminance")

        if value < 100:
            result["light_level"] = "dark"
        elif value < 500:
            result["light_level"] = "normal"
        else:
            result["light_level"] = "bright"

        result["anomaly"] = value < 100

    elif sensor_type == "camera":
        if not 1 <= value <= 1048576:
            raise ValueError("Invalid image size")

        if not data.get("object_key"):
            raise ValueError("Missing object key")

        result["size_bytes"] = int(value)
        result["anomaly"] = False

    else:
        raise ValueError("Unknown sensor type")

    identity = json.dumps([
        data["sensor_id"],
        data["measured_at"]
    ])

    result["measurement_id"] = hashlib.sha256(
        identity.encode()
    ).hexdigest()

    return result
