# Downloads the No Robots dataset from Hugging Face into data/no_robots/ as JSONL files.
import json
import time
import urllib.request
from pathlib import Path

DATASET = "HuggingFaceH4/no_robots"
ROWS_URL = "https://datasets-server.huggingface.co/rows"
PAGE_SIZE = 100
SPLITS = {"train": 9500, "test": 500}
OUTPUT_FOLDER = Path(__file__).resolve().parent.parent / "data" / "no_robots"


def fetch_page(split, offset):
    url = (
        f"{ROWS_URL}?dataset={DATASET}&config=default&split={split}"
        f"&offset={offset}&length={PAGE_SIZE}"
    )
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                page = json.load(response)
            return [item["row"] for item in page["rows"]]
        except Exception as error:
            wait_seconds = 2 * (attempt + 1)
            print(f"  retrying offset {offset} in {wait_seconds}s ({error})")
            time.sleep(wait_seconds)
    raise RuntimeError(f"Could not download {split} rows at offset {offset}")


def download_split(split, expected_count):
    rows = []
    offset = 0
    while offset < expected_count:
        rows.extend(fetch_page(split, offset))
        offset += PAGE_SIZE
        print(f"  {split}: {len(rows)}/{expected_count}")
    if len(rows) != expected_count:
        raise RuntimeError(f"{split}: got {len(rows)} rows, expected {expected_count}")
    return rows


def save_jsonl(rows, path):
    with open(path, "w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    for split, expected_count in SPLITS.items():
        print(f"Downloading {split}...")
        rows = download_split(split, expected_count)
        path = OUTPUT_FOLDER / f"{split}.jsonl"
        save_jsonl(rows, path)
        print(f"Saved {len(rows)} rows to {path}")


if __name__ == "__main__":
    main()
