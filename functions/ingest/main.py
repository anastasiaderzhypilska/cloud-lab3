import json
import os
import math
import hmac
import boto3
from botocore.exceptions import ClientError
from datetime import datetime, timedelta

sqs = boto3.client("sqs")
s3 = boto3.client("s3")
CAMERA_BUCKET = os.environ["CAMERA_BUCKET"]

QUEUE_URL = os.environ["QUEUE_URL"]
API_KEY = os.environ["API_KEY"]

SENSOR_TYPES = {
    "temperature",
    "humidity",
    "illuminance",
    "camera"
}


def response(status, data):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(data)
    }


def is_number(value):
    return (
        type(value) in (int, float)
        and math.isfinite(value)
    )


def validate(data):
    required = [
        "sensor_id",
        "sensor_type",
        "value",
        "unit",
        "location",
        "measured_at"
    ]

    if not isinstance(data, dict):
        raise ValueError("JSON object required")

    for field in required:
        if field not in data:
            raise ValueError("Missing field: " + field)

    for field in ("sensor_id", "sensor_type", "unit"):
        if not isinstance(data[field], str) or not data[field].strip():
            raise ValueError("Invalid field: " + field)

    if data["sensor_type"] not in SENSOR_TYPES:
        raise ValueError("Invalid sensor_type")

    if not is_number(data["value"]):
        raise ValueError("Invalid value")

    if data["sensor_type"] == "camera":
        key = data.get("object_key")
        size = data["value"]

        if not isinstance(key, str) or not key.startswith(
            f'camera/{data["sensor_id"]}/'
        ):
            raise ValueError("Invalid object_key")

        if type(size) is not int or not 1 <= size <= 1048576:
            raise ValueError("Invalid image size")

        if data["unit"] != "bytes":
            raise ValueError("Invalid camera unit")

        if data.get("content_type") not in (
            "image/jpeg", "image/png"
        ):
            raise ValueError("Invalid content type")

    location = data["location"]

    if not isinstance(location, dict):
        raise ValueError("Invalid location")

    lat = location.get("lat")
    lon = location.get("lon")

    if not is_number(lat) or not -90 <= lat <= 90:
        raise ValueError("Invalid latitude")

    if not is_number(lon) or not -180 <= lon <= 180:
        raise ValueError("Invalid longitude")

    if not isinstance(data["measured_at"], str):
        raise ValueError("Invalid measured_at")

    try:
        timestamp = datetime.fromisoformat(
            data["measured_at"].replace("Z", "+00:00")
        )
    except ValueError:
        raise ValueError("Invalid ISO 8601 timestamp")

    if timestamp.utcoffset() != timedelta(0):
        raise ValueError("Timestamp must be UTC")


def verify_image(data):
    try:
        metadata = s3.head_object(
            Bucket=CAMERA_BUCKET,
            Key=data["object_key"]
        )
    except ClientError as error:
        code = error.response["Error"]["Code"]
        if code in ("404", "403", "NoSuchKey", "NotFound"):
            raise ValueError("Image is missing or inaccessible in S3")
        raise

    if metadata["ContentLength"] != data["value"]:
        raise ValueError("Image size mismatch")

    if metadata.get("ContentType") != data["content_type"]:
        raise ValueError("Image content type mismatch")


def handler(event, context):
    headers = {
        k.lower(): v
        for k, v in (event.get("headers") or {}).items()
    }

    if not hmac.compare_digest(
        headers.get("x-api-key", ""), API_KEY
    ):
        return response(403, {
            "error": "Invalid API key"
        })

    try:
        data = json.loads(event.get("body") or "{}")
        validate(data)
        if data["sensor_type"] == "camera":
            verify_image(data)

    except (ValueError, TypeError) as error:
        return response(400, {
            "error": str(error)
        })

    result = sqs.send_message(
        QueueUrl=QUEUE_URL,
        MessageBody=json.dumps(data)
    )

    return response(202, {
        "message_id": result["MessageId"],
        "status": "accepted"
    })
