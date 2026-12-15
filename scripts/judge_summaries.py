# Asks Claude (through the claude command, no tools, blind A/B) to grade model vs gold summaries; resumes if stopped.
import argparse
import json
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from baseline_report import read_jsonl
from clean_answer import strip_end_marker
from judge_prompt import SYSTEM_PROMPT, build_request, map_back, model_is_a, schema_text

SEED = 0
TRIES = 3
BUDGET_PER_CALL_USD = "0.30"


def claude_command(model):
    return [
        "claude", "-p", "--model", model, "--tools", "", "--strict-mcp-config", "--setting-sources", "",
        "--disable-slash-commands", "--no-session-persistence", "--output-format", "json",
        "--system-prompt", SYSTEM_PROMPT, "--json-schema", schema_text(), "--max-budget-usd", BUDGET_PER_CALL_USD,
    ]


def ask_claude(request, model, empty_folder):
    for _ in range(TRIES):
        finished = subprocess.run(
            claude_command(model), input=request, capture_output=True, text=True, cwd=empty_folder, timeout=600,
        )
        try:
            reply = json.loads(finished.stdout)
        except json.JSONDecodeError:
            continue
        if not reply.get("is_error") and reply.get("structured_output"):
            return reply
    raise RuntimeError(f"claude gave no usable answer: {finished.stdout[:300]} {finished.stderr[:300]}")


def judge_one(prompt, answer, args, empty_folder):
    a_is_model = model_is_a(prompt["prompt_id"], SEED, args.swap)
    model_text = strip_end_marker(answer["answer"])
    gold_text = prompt["human_answer"]
    answer_a, answer_b = (model_text, gold_text) if a_is_model else (gold_text, model_text)
    reply = ask_claude(build_request(prompt["messages"][-1]["content"], answer_a, answer_b), args.model, empty_folder)
    record = {"prompt_id": prompt["prompt_id"], "split": prompt["split"], "a_is": "model" if a_is_model else "gold"}
    record.update(map_back(reply["structured_output"], a_is_model))
    record["cost_usd"] = reply.get("total_cost_usd", 0)
    record["judge_model"] = ",".join(reply.get("modelUsage", {}).keys())
    return record


def save_settings(args, records):
    version = subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip()
    settings = {
        "date": date.today().isoformat(),
        "judge": "claude -p, no tools, no project settings, structured JSON reply",
        "judge_model": sorted({record["judge_model"] for record in records}),
        "claude_code": version,
        "blind": "trailing <|im_end|> removed from model answers; answers shown as A and B; which is which picked by a coin flip seeded with prompt_id",
        "swapped_from_seed": args.swap,
        "seed": SEED,
        "prompts_file": args.prompts,
        "answers_file": args.answers,
        "judged": len(records),
        "total_cost_usd": round(sum(record["cost_usd"] for record in records), 4),
    }
    output = Path(args.output)
    output.with_name(output.stem + ".settings.json").write_text(json.dumps(settings, indent=2) + "\n")
    print(json.dumps(settings, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompts", default="results/summarize_prompts.jsonl")
    parser.add_argument("--answers", default="results/summarize_base.jsonl")
    parser.add_argument("--output", default="results/summarize_base_judge.jsonl")
    parser.add_argument("--model", default="sonnet")
    parser.add_argument("--limit", type=int, default=None, help="judge only this many (for a pilot)")
    parser.add_argument("--only-ids", default=None, help="file with one prompt_id per line to judge")
    parser.add_argument("--swap", action="store_true", help="flip every A/B choice (for the order check)")
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument("--max-total-usd", type=float, default=20.0)
    args = parser.parse_args()

    prompts = {record["prompt_id"]: record for record in read_jsonl(args.prompts)}
    answers = read_jsonl(args.answers)
    output = Path(args.output)
    done = {record["prompt_id"]: record for record in read_jsonl(output)} if output.exists() else {}
    spent = [sum(record["cost_usd"] for record in done.values())]
    todo = [answer for answer in answers if answer["prompt_id"] not in done]
    if args.only_ids:
        wanted = set(Path(args.only_ids).read_text().split())
        todo = [answer for answer in todo if answer["prompt_id"] in wanted]
    if args.limit is not None:
        todo = todo[:args.limit]
    print(f"{len(done)} already judged, {len(todo)} to go, ${spent[0]:.2f} spent so far")

    lock = threading.Lock()
    empty_folder = tempfile.mkdtemp(prefix="judge-")

    def work(answer):
        with lock:
            if spent[0] >= args.max_total_usd:
                return
        record = judge_one(prompts[answer["prompt_id"]], answer, args, empty_folder)
        with lock:
            spent[0] += record["cost_usd"]
            with open(output, "a", encoding="utf-8") as file:
                file.write(json.dumps(record, ensure_ascii=False) + "\n")
            done[record["prompt_id"]] = record
            print(f"{len(done)} {record['split']}: winner {record['winner']} (${spent[0]:.2f})")

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for future in [pool.submit(work, answer) for answer in todo]:
            future.result()
    if spent[0] >= args.max_total_usd:
        print(f"Stopped at the ${args.max_total_usd} cap.")
    save_settings(args, list(done.values()))


if __name__ == "__main__":
    main()
