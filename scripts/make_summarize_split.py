# Builds train, valid and test files for summarize fine-tuning from the No Robots "Summarize" rows.
import json
import random
from pathlib import Path

PROJECT_FOLDER = Path(__file__).resolve().parent.parent
SOURCE_FOLDER = PROJECT_FOLDER / "data" / "no_robots"
OUTPUT_FOLDER = PROJECT_FOLDER / "data" / "summarize"
RECORD_FILE = PROJECT_FOLDER / "results" / "summarize_split.json"
BASELINE_PROMPTS = PROJECT_FOLDER / "results" / "baseline_prompts.jsonl"
MODEL = "Qwen/Qwen3.5-0.8B"
CATEGORY = "Summarize"
MAX_TOKENS = 1024
VALID_COUNT = 50
SEED = 0


def read_jsonl(path):
    with open(path, encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def write_jsonl(rows, path):
    with open(path, "w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps({"messages": row["messages"]}, ensure_ascii=False) + "\n")


def keep_short_rows(rows, count_tokens, max_tokens):
    kept = []
    dropped_ids = []
    for row in rows:
        if count_tokens(row["messages"]) > max_tokens:
            dropped_ids.append(row["prompt_id"])
        else:
            kept.append(row)
    return kept, dropped_ids


def split_train_valid(rows, valid_count, seed):
    shuffled = list(rows)
    random.Random(seed).shuffle(shuffled)
    return shuffled[valid_count:], shuffled[:valid_count]


def user_text(row):
    return row["messages"][0]["content"].strip()


def check_no_overlap(train, valid, test):
    train_ids = {row["prompt_id"] for row in train}
    valid_ids = {row["prompt_id"] for row in valid}
    test_ids = {row["prompt_id"] for row in test}
    assert not (train_ids & valid_ids), "train and valid share ids"
    assert not (train_ids & test_ids), "train and test share ids"
    assert not (valid_ids & test_ids), "valid and test share ids"

    test_texts = {user_text(row) for row in test}
    for row in train + valid:
        assert user_text(row) not in test_texts, f"same prompt text in training and test: {row['prompt_id']}"

    baseline_ids = {row["prompt_id"] for row in read_jsonl(BASELINE_PROMPTS) if row["category"] == CATEGORY}
    assert not (baseline_ids & (train_ids | valid_ids)), "a baseline prompt leaked into train or valid"
    return sorted(baseline_ids & test_ids)


def main():
    if OUTPUT_FOLDER.exists():
        raise SystemExit(f"{OUTPUT_FOLDER} already exists; delete it first to rebuild the split.")

    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(MODEL)

    def count_tokens(messages):
        return len(tokenizer.apply_chat_template(messages, return_dict=False))

    source_train = [row for row in read_jsonl(SOURCE_FOLDER / "train.jsonl") if row["category"] == CATEGORY]
    source_test = [row for row in read_jsonl(SOURCE_FOLDER / "test.jsonl") if row["category"] == CATEGORY]

    pool, dropped_from_train = keep_short_rows(source_train, count_tokens, MAX_TOKENS)
    test, dropped_from_test = keep_short_rows(source_test, count_tokens, MAX_TOKENS)
    train, valid = split_train_valid(pool, VALID_COUNT, SEED)
    baseline_in_test = check_no_overlap(train, valid, test)

    OUTPUT_FOLDER.mkdir(parents=True)
    write_jsonl(train, OUTPUT_FOLDER / "train.jsonl")
    write_jsonl(valid, OUTPUT_FOLDER / "valid.jsonl")
    write_jsonl(test, OUTPUT_FOLDER / "test.jsonl")

    record = {
        "source": "HuggingFaceH4/no_robots",
        "category": CATEGORY,
        "model_for_token_count": MODEL,
        "max_tokens_whole_chat": MAX_TOKENS,
        "seed": SEED,
        "how": "train and valid come from the No Robots train split; test is the No Robots test split",
        "counts": {"train": len(train), "valid": len(valid), "test": len(test)},
        "dropped_too_long": {"from_train_split": dropped_from_train, "from_test_split": dropped_from_test},
        "baseline_prompts_in_test": baseline_in_test,
        "prompt_ids": {
            "train": [row["prompt_id"] for row in train],
            "valid": [row["prompt_id"] for row in valid],
            "test": [row["prompt_id"] for row in test],
        },
    }
    with open(RECORD_FILE, "w", encoding="utf-8") as file:
        json.dump(record, file, indent=2)
        file.write("\n")

    print(f"train {len(train)}, valid {len(valid)}, test {len(test)}")
    print(f"dropped as too long: {len(dropped_from_train)} from train split, {len(dropped_from_test)} from test split")
    print(f"baseline summarize prompts in test: {len(baseline_in_test)}")
    print(f"Saved to {OUTPUT_FOLDER} and {RECORD_FILE}")


if __name__ == "__main__":
    main()
