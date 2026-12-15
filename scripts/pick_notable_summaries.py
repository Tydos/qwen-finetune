# Lists candidate notable summarize samples by fixed rules, so they can be read in full before going on the dashboard.
import argparse
import json
from pathlib import Path

from judge_prompt import SCORE_NAMES
from summarize_report import load_rows

PER_RULE = 3


def total(grade):
    return sum(grade[name] for name in SCORE_NAMES)


def gap(row):
    return total(row["judge"]["model"]) - total(row["judge"]["gold"])


def model(row):
    return row["metrics"]["model"]


def rules(rows):
    judged = [row for row in rows if row["judge"]]
    return {
        "Base beat the human by the most": sorted(judged, key=gap, reverse=True),
        "Human beat Base by the most": sorted(judged, key=gap),
        "Cut off and looping the most": sorted([row for row in rows if model(row)["cut_off"]],
                                               key=lambda row: model(row)["repeated_3word_share"], reverse=True),
        "Most statements the judge could not find in the article (Base)": sorted(
            judged, key=lambda row: len(row["judge"]["model"]["unsupported_statements"]), reverse=True),
        "Human answer graded poorly": sorted(judged, key=lambda row: total(row["judge"]["gold"])),
        "Copied the most from the article (Base)": sorted(rows, key=lambda row: model(row)["copied_3word_share"],
                                                          reverse=True),
        "High word overlap with gold but the human still won": sorted(
            [row for row in judged if row["judge"]["winner"] == "gold"],
            key=lambda row: model(row)["overlap_1word"], reverse=True),
        "Low word overlap with gold but Base won": sorted(
            [row for row in judged if row["judge"]["winner"] == "model"], key=lambda row: model(row)["overlap_1word"]),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="where to write the candidate list (a scratch file)")
    args = parser.parse_args()
    rows = load_rows(Path("results"), "summarize_prompts.jsonl", "summarize_base.jsonl",
                     "summarize_base_metrics.jsonl", "summarize_base_judge.jsonl")
    candidates = []
    seen = set()
    for rule, ordered in rules(rows).items():
        picked = 0
        for row in ordered:
            if row["prompt_id"] in seen or picked == PER_RULE:
                continue
            seen.add(row["prompt_id"])
            picked += 1
            candidates.append({"rule": rule, "prompt_id": row["prompt_id"], "split": row["split"]})
    Path(args.output).write_text(json.dumps(candidates, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(candidates)} candidates to {args.output}")


if __name__ == "__main__":
    main()
