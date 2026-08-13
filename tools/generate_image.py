"""Generate an image via Kie.ai's Nano Banana model (google/nano-banana) and save it.

Generic image-generation wrapper -- not newsletter-specific, reusable elsewhere.

Usage:
    python tools/generate_image.py "<prompt>" --out path/to/image.png [--aspect-ratio 16:9] [--timeout 300] [--dry-run]

If polling times out, the taskId is printed so the (paid) in-flight generation
can be checked later instead of starting over.
"""

import argparse
import json
import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://api.kie.ai"
MODEL = "nano-banana-2"
MAX_RETRIES = 3
POLL_START = 3
POLL_MAX = 15
POLL_MULTIPLIER = 1.5

# 1x1 transparent PNG, used for --dry-run output.
PLACEHOLDER_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4"
    "890000000a49444154789c6360000002000155e75d5b0000000049454e44ae426082"
)


def _headers() -> dict:
    api_key = os.getenv("KIE_API_KEY")
    if not api_key:
        raise FileNotFoundError(
            "KIE_API_KEY not set in .env. See workflows/newsletter_automation.md "
            "for where to get a key and how it's used."
        )
    return {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}


def create_task(prompt: str, aspect_ratio: str, output_format: str, resolution: str) -> str:
    body = {
        "model": MODEL,
        "input": {
            "prompt": prompt,
            "output_format": output_format,
            "aspect_ratio": aspect_ratio,
            "resolution": resolution,
        },
    }
    last_exc = None
    for attempt in range(1, MAX_RETRIES + 1):
        resp = requests.post(f"{BASE_URL}/api/v1/jobs/createTask", headers=_headers(), json=body, timeout=30)
        if resp.status_code == 200:
            data = resp.json()
            return data["data"]["taskId"]
        if resp.status_code == 429 or resp.status_code >= 500:
            wait = 2 ** attempt
            print(f"Kie.ai createTask {resp.status_code}, retrying in {wait}s...")
            time.sleep(wait)
            last_exc = RuntimeError(f"Kie.ai createTask {resp.status_code}: {resp.text}")
            continue
        raise RuntimeError(f"Kie.ai createTask {resp.status_code}: {resp.text}")
    raise last_exc


def poll_task(task_id: str, timeout: int) -> list:
    """Poll until success/fail/timeout. Returns resultUrls on success."""
    start = time.monotonic()
    delay = POLL_START
    while True:
        elapsed = time.monotonic() - start
        if elapsed > timeout:
            raise TimeoutError(
                f"Polling timed out after {timeout}s. taskId={task_id} "
                "-- check it later instead of regenerating."
            )

        resp = requests.get(
            f"{BASE_URL}/api/v1/jobs/recordInfo", headers=_headers(), params={"taskId": task_id}, timeout=30
        )
        resp.raise_for_status()
        data = resp.json()["data"]
        state = data["state"]
        print(f"state: {state} ({elapsed:.0f}s elapsed)...")

        if state == "success":
            return json.loads(data["resultJson"])["resultUrls"]
        if state == "fail":
            raise RuntimeError(f"Kie.ai task failed: {data.get('failCode')} {data.get('failMsg')}")

        time.sleep(delay)
        delay = min(delay * POLL_MULTIPLIER, POLL_MAX)


def generate(prompt: str, out_path: str, aspect_ratio: str, output_format: str, timeout: int, resolution: str):
    task_id = create_task(prompt, aspect_ratio, output_format, resolution)
    print(f"Created task {task_id}")
    result_urls = poll_task(task_id, timeout)

    img_resp = requests.get(result_urls[0], timeout=60)
    img_resp.raise_for_status()

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(img_resp.content)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("prompt", help="Image generation prompt")
    parser.add_argument("--out", required=True, help="Output image path")
    parser.add_argument("--aspect-ratio", default="16:9")
    parser.add_argument("--output-format", default="png", choices=["png", "jpeg"])
    parser.add_argument("--resolution", default="2K", choices=["1K", "2K", "4K"])
    parser.add_argument("--timeout", type=int, default=300, help="Poll timeout in seconds")
    parser.add_argument("--dry-run", action="store_true", help="Skip the API call, write a placeholder image")
    args = parser.parse_args()

    if args.dry_run:
        print(f'DRY RUN: would generate image for prompt: "{args.prompt}"')
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "wb") as f:
            f.write(PLACEHOLDER_PNG)
        print(f"Wrote placeholder image to {args.out}")
        return

    print(f'Generating image for prompt: "{args.prompt}"')
    generate(args.prompt, args.out, args.aspect_ratio, args.output_format, args.timeout, args.resolution)
    print(f"Saved image to {args.out}")


if __name__ == "__main__":
    main()
