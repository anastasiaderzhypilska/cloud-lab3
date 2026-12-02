import json
import os
import random
import time
import threading
import logging
import argparse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(message)s"
)

config_path = Path(__file__).with_name("config.json")

with config_path.open() as f:
    config = json.load(f)

endpoint = os.getenv("API_ENDPOINT", config["endpoint"])
api_key = os.getenv("API_KEY", "local-test-key")

stats = {}
lock = threading.Lock()
stop_event = threading.Event()


def run_sensor(sensor):
    sid = sensor["sensor_id"]
    interval = sensor["interval_ms"] / 1000

    while not stop_event.is_set():
        started = time.monotonic()

        payload = {
            "sensor_id": sid,
            "sensor_type": sensor["sensor_type"],
            "value": round(random.uniform(
                sensor["min"], sensor["max"]
            ), 2),
            "unit": sensor["unit"],
            "location": config["location"],
            "measured_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

        request = urllib.request.Request(
            endpoint,
            data=json.dumps(payload).encode(),
            headers={
                "Content-Type": "application/json",
                "x-api-key": api_key
            },
            method="POST"
        )

        try:
            with urllib.request.urlopen(
                request, timeout=5
            ) as response:
                success = response.status == 202

            with lock:
                key = "sent" if success else "errors"
                stats[sid][key] += 1

        except Exception:
            with lock:
                stats[sid]["errors"] += 1

        elapsed = time.monotonic() - started
        stop_event.wait(max(0, interval - elapsed))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--duration", type=int, default=300)
    args = parser.parse_args()

    threads = []

    for sensor in config["sensors"]:
        if not 20 <= sensor["interval_ms"] <= 100:
            raise ValueError("Invalid sensor interval")

        sid = sensor["sensor_id"]
        stats[sid] = {"sent": 0, "errors": 0}

        thread = threading.Thread(
            target=run_sensor,
            args=(sensor,)
        )
        thread.start()
        threads.append(thread)

    logging.info("IoT emulator started")

    try:
        deadline = time.monotonic() + args.duration

        while time.monotonic() < deadline:
            time.sleep(1)

            with lock:
                logging.info(json.dumps(stats))

    except KeyboardInterrupt:
        pass

    finally:
        stop_event.set()

        for thread in threads:
            thread.join()

        logging.info("Final statistics: %s", stats)


if __name__ == "__main__":
    main()
