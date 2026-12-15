# Saves all 420 No Robots "Summarize" prompts (with gold answers and split tags) for baseline runs.
import json
from pathlib import Path

PROJECT_FOLDER = Path(__file__).resolve().parent.parent
SOURCE_FOLDER = PROJECT_FOLDER / "data" / "no_robots"
SPLIT_RECORD = PROJECT_FOLDER / "results" / "summarize_split.json"
OUTPUT_FILE = PROJECT_FOLDER / "results" / "summarize_prompts.jsonl"
CATEGORY = "Summarize"


def read_jsonl(path):
    with open(path, encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def split_by_id():
    record = json.loads(SPLIT_RECORD.read_text(encoding="utf-8"))
    splits = {}
    for split_name, ids in record["prompt_ids"].items():
        for prompt_id in ids:
            splits[prompt_id] = split_name
    for prompt_id in record["dropped_too_long"]["from_train_split"]:
        splits[prompt_id] = "dropped (train)"
    for prompt_id in record["dropped_too_long"]["from_test_split"]:
        splits[prompt_id] = "dropped (test)"
    return splits


def to_prompt_record(row, split):
    return {
        "prompt_id": row["prompt_id"],
        "category": row["category"],
        "split": split,
        "messages": row["messages"][:-1],
        "human_answer": row["messages"][-1]["content"],
    }


def main():
    if OUTPUT_FILE.exists():
        raise SystemExit(f"{OUTPUT_FILE} already exists; it is fixed once written.")
    splits = split_by_id()
    rows = []
    for source in ("train.jsonl", "test.jsonl"):
        rows.extend(row for row in read_jsonl(SOURCE_FOLDER / source) if row["category"] == CATEGORY)
    assert len(rows) == len(splits) == 420, (len(rows), len(splits))
    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(to_prompt_record(row, splits[row["prompt_id"]]), ensure_ascii=False) + "\n")
    print(f"Saved {len(rows)} prompts to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
