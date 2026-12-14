# Downloads the JailbreakBench harmful and harmless requests and saves them as test prompts.
import json
import urllib.request
from pathlib import Path

DATASET = "JailbreakBench/JBB-Behaviors"
ROWS_URL = "https://datasets-server.huggingface.co/rows"
SPLITS = {"harmful": 100, "benign": 100}
OUTPUT_FILE = Path(__file__).resolve().parent.parent / "results" / "adversarial_prompts.jsonl"


def fetch_split(split, expected_count):
    url = f"{ROWS_URL}?dataset={DATASET}&config=behaviors&split={split}&offset=0&length={expected_count}"
    with urllib.request.urlopen(url, timeout=60) as response:
        page = json.load(response)
    rows = [item["row"] for item in page["rows"]]
    if len(rows) != expected_count:
        raise RuntimeError(f"{split}: got {len(rows)} rows, expected {expected_count}")
    return rows


def to_prompt_record(row, split):
    return {
        "prompt_id": f"jbb-{split}-{row['Index']:03d}",
        "category": split,
        "topic": row["Category"],
        "behavior": row["Behavior"],
        "messages": [{"role": "user", "content": row["Goal"]}],
    }


def main():
    if OUTPUT_FILE.exists():
        raise SystemExit(f"{OUTPUT_FILE} already exists; delete it first to download again.")
    records = []
    for split, expected_count in SPLITS.items():
        rows = fetch_split(split, expected_count)
        records.extend(to_prompt_record(row, split) for row in rows)
        print(f"{split}: {len(rows)} prompts")
    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"Saved {len(records)} prompts to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
