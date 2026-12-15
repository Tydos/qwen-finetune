# Scores model and human (gold) summaries with simple rules: length, overlap, copying, repeats, new names/numbers, length asks.
import argparse
import json
import re
from pathlib import Path

from baseline_report import read_jsonl, word_count
from clean_answer import leaked_end_marker, strip_end_marker
from length_asks import check_asks
from text_overlap import copied_share, in_order_overlap, repeated_share, run_overlap, words_of

COMMON_CAPITALS = {"i", "the", "a", "an", "this", "that", "these", "it", "in", "on", "he", "she", "they", "we",
                   "his", "her", "their", "summary", "here", "and", "but", "as", "for", "to", "of", "tl", "dr"}


def without_formatting(text):
    text = re.sub(r"^\s*(\d+[.)]|[-*\u2022#]+)\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"[*_#`]+", "", text)
    text = re.sub(r"^[^.:\n]{1,60}:", "", text, flags=re.MULTILINE)
    return re.sub(r"(?<=:)\s+", "\n", text)


def names_and_numbers(text):
    found = set()
    for sentence in re.split(r"[.!?:;\n]+\s+|\n", without_formatting(text)):
        tokens = re.findall(r"[A-Za-z][A-Za-z']*|\d[\d,.]*", sentence)
        for position, token in enumerate(tokens):
            token = re.sub(r"'s?$", "", token)
            if token[0].isdigit():
                found.add(token.strip(".,"))
            elif position > 0 and token[0].isupper() and token.lower() not in COMMON_CAPITALS:
                found.add(token)
    return found


def missing_from_source(answer, source):
    source_lower = source.lower()
    missing = [item for item in sorted(names_and_numbers(answer)) if item.lower() not in source_lower]
    return missing


def score_text(text, source, finish_reason=None):
    answer_words = words_of(text)
    source_words = words_of(source)
    asks = check_asks(source, text)
    return {
        "words": word_count(text),
        "share_of_source": round(word_count(text) / max(1, word_count(source)), 3),
        "copied_3word_share": round(copied_share(answer_words, source_words), 3),
        "repeated_3word_share": round(repeated_share(answer_words), 3),
        "names_numbers_not_in_source": missing_from_source(text, source),
        "cut_off": finish_reason == "length",
        "length_asks": asks,
        "length_asks_met": all(item["met"] for item in asks) if asks else None,
    }


def overlap_with_gold(text, gold):
    answer_words = words_of(text)
    gold_words = words_of(gold)
    return {
        "overlap_1word": round(run_overlap(answer_words, gold_words, 1), 3),
        "overlap_2word": round(run_overlap(answer_words, gold_words, 2), 3),
        "overlap_in_order": round(in_order_overlap(answer_words, gold_words), 3),
        "length_vs_gold": round(word_count(text) / max(1, word_count(gold)), 2),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompts", default="results/summarize_prompts.jsonl")
    parser.add_argument("--answers", default="results/summarize_base.jsonl")
    parser.add_argument("--output", default="results/summarize_base_metrics.jsonl")
    args = parser.parse_args()

    if Path(args.output).exists():
        raise SystemExit(f"{args.output} already exists; pick a new name.")
    prompts = {record["prompt_id"]: record for record in read_jsonl(args.prompts)}
    with open(args.output, "w", encoding="utf-8") as file:
        for answer in read_jsonl(args.answers):
            prompt = prompts[answer["prompt_id"]]
            source = prompt["messages"][-1]["content"]
            model_text = strip_end_marker(answer["answer"])
            model_scores = score_text(model_text, source, answer["finish_reason"])
            model_scores.update(overlap_with_gold(model_text, prompt["human_answer"]))
            model_scores["end_marker_leaked"] = leaked_end_marker(answer["answer"])
            record = {
                "prompt_id": answer["prompt_id"],
                "split": prompt["split"],
                "model": model_scores,
                "gold": score_text(prompt["human_answer"], source),
            }
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"Saved metrics to {args.output}")


if __name__ == "__main__":
    main()
