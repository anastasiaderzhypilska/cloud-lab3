import os
import json
import hmac
import uuid
import boto3

from datetime import datetime, timezone

s3 = boto3.client(
    "s3",
    region_name="eu-north-1",
    endpoint_url="https://s3.eu-north-1.amazonaws.com",
    config=boto3.session.Config(
        signature_version="s3v4",
        s3={"addressing_style": "virtual"}
    )
)


def response(status, data):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(data)
    }


def handler(event, context):
    headers = {
        k.lower(): v
        for k, v in (event.get("headers") or {}).items()
    }

    if not hmac.compare_digest(
        headers.get("x-api-key", ""),
        os.environ["API_KEY"]
    ):
        return response(403, {
            "error": "Invalid API key"
        })

    try:
        body = json.loads(event.get("body") or "{}")

        sensor_id = body["sensor_id"]
        content_type = body.get(
            "content_type", "image/jpeg"
        )

        if content_type not in (
            "image/jpeg", "image/png"
        ):
            raise ValueError("Invalid content type")

        size = body["size"]

        if not isinstance(size, int) or not 1 <= size <= 1048576:
            raise ValueError("Invalid image size")

        if not isinstance(sensor_id, str) or not sensor_id.isalnum() and not sensor_id.replace("-", "").isalnum():
            raise ValueError("Invalid sensor ID")

        extension = (
            "jpg" if content_type == "image/jpeg"
            else "png"
        )

        date = datetime.now(timezone.utc).strftime(
            "%Y/%m/%d"
        )

        key = (
            f"camera/{sensor_id}/{date}/"
            f"{uuid.uuid4().hex}.{extension}"
        )

        url = s3.generate_presigned_url(
            "put_object",
            Params={
                "Bucket": os.environ["CAMERA_BUCKET"],
                "Key": key,
                "ContentType": content_type,
                "ContentLength": size
            },
            ExpiresIn=300
        )

        return response(200, {
            "upload_url": url,
            "object_key": key,
            "expires_in": 300
        })

    except (ValueError, KeyError, TypeError):
        return response(400, {
            "error": "Invalid request"
        })
