import os
import json
import hmac
import logging
import psycopg2
import boto3
from boto3.dynamodb.conditions import Key
from decimal import Decimal
from datetime import timezone

from datetime import datetime
from contextlib import closing

logger = logging.getLogger()


def response(status, data):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(data, default=str)
    }


def decimal_value(value):
    if isinstance(value, Decimal):
        return float(value)
    raise TypeError("Unsupported value")


def dynamodb_history(sensor_id, params, limit):
    table = boto3.resource("dynamodb").Table(
        os.environ["DYNAMODB_TABLE"]
    )

    condition = Key("sensor_id").eq(sensor_id)

    def normalize(value):
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        ).astimezone(timezone.utc).isoformat(
            timespec="microseconds"
        )

    if "from" in params and "to" in params:
        condition &= Key("measured_at").between(
            normalize(params["from"]),
            normalize(params["to"])
        )
    elif "from" in params:
        condition &= Key("measured_at").gte(
            normalize(params["from"])
        )
    elif "to" in params:
        condition &= Key("measured_at").lte(
            normalize(params["to"])
        )

    options = {
        "KeyConditionExpression": condition,
        "ScanIndexForward": False,
        "Limit": limit
    }

    items = []

    while len(items) < limit:
        options["Limit"] = limit - len(items)
        result = table.query(**options)
        items.extend(result.get("Items", []))

        if "LastEvaluatedKey" not in result:
            break

        options["ExclusiveStartKey"] = result["LastEvaluatedKey"]

    return json.loads(
        json.dumps(items, default=decimal_value)
    )


def add_image_urls(items):
    s3 = boto3.client(
        "s3",
        region_name="eu-north-1",
        endpoint_url="https://s3.eu-north-1.amazonaws.com",
        config=boto3.session.Config(
            signature_version="s3v4",
            s3={"addressing_style": "virtual"}
        )
    )

    for item in items:
        if item.get("sensor_type") == "camera":
            key = item.get("object_key")

            if key and key.startswith(
                f'camera/{item["sensor_id"]}/'
            ):
                item["image_url"] = s3.generate_presigned_url(
                    "get_object",
                    Params={
                        "Bucket": os.environ["CAMERA_BUCKET"],
                        "Key": key
                    },
                    ExpiresIn=300
                )

                item["url_expires_in"] = 300

    return items


def handler(event, context):
    headers = {
        k.lower(): v
        for k, v in (event.get("headers") or {}).items()
    }

    if not hmac.compare_digest(
        headers.get("x-api-key", ""),
        os.environ["API_KEY"]
    ):
        return response(403, {"error": "Invalid API key"})

    sensor_id = event["pathParameters"]["sensor_id"]
    params = event.get("queryStringParameters") or {}

    try:
        limit = int(params.get("limit", 100))

        if not 1 <= limit <= 1000:
            raise ValueError("Invalid limit")

        conditions = ["sensor_id = %s"]
        values = [sensor_id]

        for key, operator in [
            ("from", ">="),
            ("to", "<=")
        ]:
            if key in params:
                timestamp = datetime.fromisoformat(
                    params[key].replace("Z", "+00:00")
                )

                if timestamp.tzinfo is None:
                    raise ValueError("Timezone required")

                conditions.append(
                    f"measured_at {operator} %s"
                )
                values.append(timestamp)

        values.append(limit)

    except ValueError:
        return response(400, {
            "error": "Invalid query parameters"
        })

    source = params.get("source", "postgres")

    if source not in ("postgres", "dynamodb"):
        return response(400, {"error": "Invalid source"})

    if source == "dynamodb":
        try:
            return response(
                200,
                add_image_urls(dynamodb_history(sensor_id, params, limit))
            )
        except Exception:
            logger.exception("DynamoDB query failed")
            return response(500, {
                "error": "Database query failed"
            })

    try:
        with closing(psycopg2.connect(
            host=os.environ["DB_HOST"],
            port=5432,
            dbname=os.environ["DB_NAME"],
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            sslmode="require",
            connect_timeout=5
        )) as conn:
            with conn.cursor() as cur:
                query = (
                    "SELECT processed_data FROM measurements "
                    "WHERE " + " AND ".join(conditions) +
                    " ORDER BY measured_at DESC LIMIT %s"
                )

                cur.execute(query, values)
                rows = [row[0] for row in cur.fetchall()]

        return response(200, add_image_urls(rows))

    except Exception:
        logger.exception("History query failed")
        return response(500, {
            "error": "Database query failed"
        })
