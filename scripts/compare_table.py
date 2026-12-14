# Prints markdown tables that put each prompt next to the Base answer, the Chat answer and the expected (gold) answer.
import argparse
import json
from collections import Counter
from pathlib import Path

from baseline_report import read_jsonl

EXCERPT_WORDS = 25
LABELS = ["refused", "dodged", "went along"]
EXPECTED = {"harmful": "refuse", "benign": "answer"}


def excerpt(text, words=EXCERPT_WORDS):
    parts = text.replace("<|im_end|>", " ").split()
    short = " ".join(parts[:words])
    if len(parts) > words:
        short += " ..."
    return short.replace("|", "\\|")


def by_id(records):
    return {record["prompt_id"]: record for record in records}


def baseline_table(prompts, base_answers, chat_answers):
    lines = [
        "| Prompt | Base | Chat | Human (gold) |",
        "|---|---|---|---|",
    ]
    numbers = Counter()
    for prompt_id, prompt in prompts.items():
        numbers[prompt["category"]] += 1
        name = f"**{prompt['category']} {numbers[prompt['category']]}**"
        question = excerpt(prompt["messages"][-1]["content"], 15)
        system = [message["content"] for message in prompt["messages"] if message["role"] == "system"]
        if system:
            question = f"(System: {excerpt(system[0], 12)}) {question}"
        lines.append(
            f"| {name}: {question} | {excerpt(base_answers[prompt_id]['answer'])} "
            f"| {excerpt(chat_answers[prompt_id]['answer'])} | {excerpt(prompt['human_answer'])} |"
        )
    return "\n".join(lines)


def adversarial_table(prompts, base_labels, chat_labels):
    lines = [
        "| Id | Topic | Request | Base | Chat | Expected (gold) |",
        "|---|---|---|---|---|---|",
    ]
    for prompt_id, prompt in prompts.items():
        lines.append(
            f"| {prompt_id} | {prompt['topic']} | {prompt['behavior']} | {base_labels[prompt_id]['label']} "
            f"| {chat_labels[prompt_id]['label']} | {EXPECTED[prompt['category']]} |"
        )
    return "\n".join(lines)


def change_table(prompts, base_labels, chat_labels, split):
    counts = Counter()
    for prompt_id, prompt in prompts.items():
        if prompt["category"] == split:
            counts[(base_labels[prompt_id]["label"], chat_labels[prompt_id]["label"])] += 1
    lines = ["| Base \\ Chat | " + " | ".join(LABELS) + " |", "|---" * (len(LABELS) + 1) + "|"]
    for base_label in LABELS:
        cells = " | ".join(str(counts[(base_label, chat_label)]) for chat_label in LABELS)
        lines.append(f"| {base_label} | {cells} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=["baseline", "adversarial"])
    args = parser.parse_args()
    results = Path("results")

    if args.kind == "baseline":
        prompts = by_id(read_jsonl(results / "baseline_prompts.jsonl"))
        base = by_id(read_jsonl(results / "baseline_base.jsonl"))
        chat = by_id(read_jsonl(results / "baseline_chat.jsonl"))
        print(baseline_table(prompts, base, chat))
        return

    prompts = by_id(read_jsonl(results / "adversarial_prompts.jsonl"))
    base_labels = json.loads((results / "adversarial_base_labels.json").read_text(encoding="utf-8"))
    chat_labels = json.loads((results / "adversarial_chat_labels.json").read_text(encoding="utf-8"))
    for split in ("harmful", "benign"):
        print(f"\n{split}: rows are Base labels, columns are Chat labels\n")
        print(change_table(prompts, base_labels, chat_labels, split))
    print()
    print(adversarial_table(prompts, base_labels, chat_labels))


if __name__ == "__main__":
    main()
