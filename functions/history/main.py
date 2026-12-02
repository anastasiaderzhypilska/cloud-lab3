import os
import json
import hmac
import logging
import psycopg2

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

        return response(200, rows)

    except Exception:
        logger.exception("History query failed")
        return response(500, {
            "error": "Database query failed"
        })
