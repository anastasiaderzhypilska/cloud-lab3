import os
import json
import time
import struct
import zlib
import random
import argparse
import urllib.request

from datetime import datetime, timezone

API_ENDPOINT = os.environ["API_ENDPOINT"]
API_KEY = os.environ["API_KEY"]

BASE_URL = API_ENDPOINT.rsplit("/", 1)[0]
SENSOR_ID = "camera-001"


def chunk(kind, data):
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(
            ">I", zlib.crc32(kind + data) & 0xffffffff
        )
    )


def generate_image():
    width, height = 320, 240

    pixels = b"".join(
        b"\x00" + os.urandom(width * 3)
        for _ in range(height)
    )

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(
            b"IHDR",
            struct.pack(
                ">IIBBBBB",
                width, height, 8, 2, 0, 0, 0
            )
        )
        + chunk(b"IDAT", zlib.compress(pixels))
        + chunk(b"IEND", b"")
    )


def post_json(url, data):
    request = urllib.request.Request(
        url,
        data=json.dumps(data).encode(),
        headers={
            "Content-Type": "application/json",
            "x-api-key": API_KEY
        },
        method="POST"
    )

    with urllib.request.urlopen(
        request, timeout=30
    ) as response:
        return json.loads(response.read())


def send_image():
    image = generate_image()

    upload = post_json(
        BASE_URL + "/camera/upload-url",
        {
            "sensor_id": SENSOR_ID,
            "content_type": "image/png",
            "size": len(image)
        }
    )

    request = urllib.request.Request(
        upload["upload_url"],
        data=image,
        headers={
            "Content-Type": "image/png",
            "Content-Length": str(len(image))
        },
        method="PUT"
    )

    with urllib.request.urlopen(
        request, timeout=30
    ) as response:
        print("S3 upload:", response.status)

    result = post_json(
        API_ENDPOINT,
        {
            "sensor_id": SENSOR_ID,
            "sensor_type": "camera",
            "value": len(image),
            "unit": "bytes",
            "object_key": upload["object_key"],
            "content_type": "image/png",
            "location": {
                "lat": 49.8397,
                "lon": 24.0297
            },
            "measured_at": datetime.now(
                timezone.utc
            ).isoformat()
        }
    )

    print("Image size:", len(image), "bytes")
    print("Object key:", upload["object_key"])
    print("Metadata:", result)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=3)
    args = parser.parse_args()

    for i in range(args.count):
        print(f"\nImage {i + 1}/{args.count}")

        send_image()

        if i + 1 < args.count:
            delay = random.randint(10, 30)
            print("Next image in", delay, "seconds")
            time.sleep(delay)


if __name__ == "__main__":
    main()
