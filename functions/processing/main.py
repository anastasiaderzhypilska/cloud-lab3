import os
import json
import logging
import psycopg2
import boto3
from decimal import Decimal
from datetime import datetime, timezone

from pathlib import Path
from processor import process_measurement

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")

def save_raw(data):
    table = dynamodb.Table(os.environ["DYNAMODB_TABLE"])
    item = json.loads(
        json.dumps(data),
        parse_float=Decimal
    )
    item["measured_at"] = datetime.fromisoformat(
        item["measured_at"].replace("Z", "+00:00")
    ).astimezone(timezone.utc).isoformat(
        timespec="microseconds"
    )
    table.put_item(Item=item)



def connect():
    return psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=5432,
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        sslmode="require",
        connect_timeout=5
    )


def handler(event, context):
    failures = []
    conn = connect()

    try:
        with conn.cursor() as cur:
            cur.execute(
                Path(__file__).with_name(
                    "schema.sql"
                ).read_text()
            )
        conn.commit()

        for record in event["Records"]:
            try:
                data = json.loads(record["body"])
                result = process_measurement(data)

                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO measurements (
                            measurement_id,
                            sensor_id,
                            sensor_type,
                            value,
                            unit,
                            latitude,
                            longitude,
                            measured_at,
                            processed_data
                        )
                        VALUES (
                            %s, %s, %s, %s, %s,
                            %s, %s, %s, %s
                        )
                        ON CONFLICT (measurement_id)
                        DO NOTHING
                    """, (
                        result["measurement_id"],
                        result["sensor_id"],
                        result["sensor_type"],
                        result["value"],
                        result["unit"],
                        result["location"]["lat"],
                        result["location"]["lon"],
                        result["measured_at"],
                        json.dumps(result)
                    ))

                    inserted = cur.rowcount

                conn.commit()

                save_raw(data)
                logger.info(
                    "Measurement %s: %s",
                    result["measurement_id"],
                    "inserted" if inserted else "duplicate"
                )

            except Exception:
                conn.rollback()
                logger.exception("Processing failed")

                failures.append({
                    "itemIdentifier": record["messageId"]
                })

    finally:
        conn.close()

    return {"batchItemFailures": failures}
