"""Research a topic via the Perplexity API (sonar-pro) and save findings + citations.

Usage:
    python tools/research_topic.py "<topic>" [--out .tmp/newsletter/<slug>/research.json] [--dry-run]

Output JSON: {topic, model, fetched_at, content, citations, search_results}
"""

import argparse
import json
import os
import re
import time
from datetime import datetime, timezone

import requests
from dotenv import load_dotenv

load_dotenv()

API_URL = "https://api.perplexity.ai/chat/completions"
MODEL = "sonar-pro"
TIMEOUT = 60
MAX_RETRIES = 3

RESEARCH_PROMPT = (
    "Research the following topic thoroughly for a newsletter, including current "
    "data, trends, and expert perspective. Be specific and factual, and prefer "
    "recent sources.\n\nTopic: {topic}"
)


def slug_for(topic: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", topic.strip().lower()).strip("-")
    return slug or "topic"


def default_out(topic: str) -> str:
    date = datetime.now().strftime("%Y-%m-%d")
    return os.path.join(".tmp", "newsletter", f"{slug_for(topic)}-{date}", "research.json")


def research(topic: str) -> dict:
    api_key = os.getenv("PERPLEXITY_API_KEY")
    if not api_key:
        raise FileNotFoundError(
            "PERPLEXITY_API_KEY not set in .env. See workflows/newsletter_automation.md "
            "for where to get a key and how it's used."
        )

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    body = {
        "model": MODEL,
        "messages": [{"role": "user", "content": RESEARCH_PROMPT.format(topic=topic)}],
    }

    last_exc = None
    for attempt in range(1, MAX_RETRIES + 1):
        resp = requests.post(API_URL, headers=headers, json=body, timeout=TIMEOUT)
        if resp.status_code == 200:
            data = resp.json()
            return {
                "topic": topic,
                "model": MODEL,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "content": data["choices"][0]["message"]["content"],
                "citations": data.get("citations", []),
                "search_results": data.get("search_results", []),
            }
        if resp.status_code == 429 or resp.status_code >= 500:
            wait = 2 ** attempt
            print(f"Perplexity {resp.status_code}, retrying in {wait}s (attempt {attempt}/{MAX_RETRIES})...")
            time.sleep(wait)
            last_exc = RuntimeError(f"Perplexity {resp.status_code}: {resp.text}")
            continue
        raise RuntimeError(f"Perplexity {resp.status_code}: {resp.text}")

    raise last_exc


def dry_run_research(topic: str) -> dict:
    return {
        "topic": topic,
        "model": MODEL,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "content": (
            f"[DRY RUN FIXTURE] Placeholder research content for topic '{topic}'. "
            "This is fixture text so the rest of the newsletter pipeline can be "
            "exercised without spending API credits."
        ),
        "citations": ["https://example.com/dry-run-source-1", "https://example.com/dry-run-source-2"],
        "search_results": [
            {
                "title": "Dry Run Source 1",
                "url": "https://example.com/dry-run-source-1",
                "date": None,
                "snippet": "Placeholder snippet.",
                "source": "web",
            }
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("topic", help="Newsletter topic to research")
    parser.add_argument("--out", default=None, help="Output path for research.json")
    parser.add_argument("--dry-run", action="store_true", help="Skip the API call, write fixture data")
    args = parser.parse_args()

    out_path = args.out or default_out(args.topic)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    if args.dry_run:
        print(f"DRY RUN: skipping Perplexity call for topic: {args.topic}")
        result = dry_run_research(args.topic)
    else:
        print(f"Researching: {args.topic}")
        result = research(args.topic)

    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)

    print(f"Saved research to {out_path}")
    print(f"Citations found: {len(result['citations'])}")


if __name__ == "__main__":
    main()
