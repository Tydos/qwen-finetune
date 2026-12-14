# Picks 5 test prompts per category from No Robots and saves them for before/after comparisons.
import json
import random
from pathlib import Path

PROJECT_FOLDER = Path(__file__).resolve().parent.parent
TEST_FILE = PROJECT_FOLDER / "data" / "no_robots" / "test.jsonl"
OUTPUT_FILE = PROJECT_FOLDER / "results" / "baseline_prompts.jsonl"
MODEL = "Qwen/Qwen3.5-0.8B"
PER_CATEGORY = 5
MAX_PROMPT_TOKENS = 1024
SEED = 0


def pick_prompts(rows, per_category, max_prompt_tokens, count_tokens, seed=SEED):
    shuffled = list(rows)
    random.Random(seed).shuffle(shuffled)
    picked_by_category = {}
    for row in shuffled:
        already_picked = picked_by_category.setdefault(row["category"], [])
        if len(already_picked) >= per_category:
            continue
        if count_tokens(row["messages"][:-1]) > max_prompt_tokens:
            continue
        already_picked.append(row)
    picked = []
    for category in sorted(picked_by_category):
        picked.extend(picked_by_category[category])
    return picked


def to_prompt_record(row):
    return {
        "prompt_id": row["prompt_id"],
        "category": row["category"],
        "messages": row["messages"][:-1],
        "human_answer": row["messages"][-1]["content"],
    }


def main():
    if OUTPUT_FILE.exists():
        raise SystemExit(f"{OUTPUT_FILE} already exists; delete it first to pick new prompts.")

    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(MODEL)

    def count_tokens(messages):
        return len(tokenizer.apply_chat_template(messages, add_generation_prompt=True, return_dict=False))

    with open(TEST_FILE, encoding="utf-8") as file:
        rows = [json.loads(line) for line in file]

    picked = pick_prompts(rows, PER_CATEGORY, MAX_PROMPT_TOKENS, count_tokens)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        for row in picked:
            file.write(json.dumps(to_prompt_record(row), ensure_ascii=False) + "\n")
    print(f"Saved {len(picked)} prompts to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
