# Joins summarize prompts, answers, rule scores and judge grades, and works out the averages shown in the doc and dashboard.
from baseline_report import read_jsonl
from judge_prompt import SCORE_NAMES

TEST_SPLITS = {"test"}


def load_rows(results, prompts_file, answers_file, metrics_file, judge_file):
    prompts = {record["prompt_id"]: record for record in read_jsonl(results / prompts_file)}
    metrics = {record["prompt_id"]: record for record in read_jsonl(results / metrics_file)}
    judged = {record["prompt_id"]: record for record in read_jsonl(results / judge_file)}
    rows = []
    for answer in read_jsonl(results / answers_file):
        prompt_id = answer["prompt_id"]
        rows.append({
            "prompt_id": prompt_id,
            "split": prompts[prompt_id]["split"],
            "request": prompts[prompt_id]["messages"][-1]["content"],
            "gold": prompts[prompt_id]["human_answer"],
            "answer": answer,
            "metrics": metrics[prompt_id],
            "judge": judged.get(prompt_id),
        })
    return rows


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def share(flags):
    flags = list(flags)
    return sum(1 for flag in flags if flag) / len(flags) if flags else 0.0


def winner_counts(rows):
    counts = {"model": 0, "tie": 0, "gold": 0}
    for row in rows:
        if row["judge"]:
            counts[row["judge"]["winner"]] += 1
    return counts


def judge_means(rows, who):
    judged = [row["judge"] for row in rows if row["judge"]]
    return {name: mean(grade[who][name] for grade in judged) for name in SCORE_NAMES}


def unsupported_rate(rows, who):
    judged = [row["judge"] for row in rows if row["judge"]]
    return share(len(grade[who]["unsupported_statements"]) > 0 for grade in judged)


def rule_means(rows, who):
    scores = [row["metrics"][who] for row in rows]
    with_asks = [score for score in scores if score["length_asks_met"] is not None]
    return {
        "words (average)": mean(score["words"] for score in scores),
        "share of article length": mean(score["share_of_source"] for score in scores),
        "3-word runs copied from article": mean(score["copied_3word_share"] for score in scores),
        "3-word runs repeated inside answer": mean(score["repeated_3word_share"] for score in scores),
        "has a name or number not in article": share(score["names_numbers_not_in_source"] for score in scores),
        "met the length or format ask": share(score["length_asks_met"] for score in with_asks),
        "prompts with a length or format ask": len(with_asks),
    }


def model_only_means(rows):
    scores = [row["metrics"]["model"] for row in rows]
    return {
        "word overlap with gold (single words)": mean(score["overlap_1word"] for score in scores),
        "word overlap with gold (word pairs)": mean(score["overlap_2word"] for score in scores),
        "word overlap with gold (in order)": mean(score["overlap_in_order"] for score in scores),
        "length compared to gold (x times)": mean(score["length_vs_gold"] for score in scores),
        "cut off at 400 tokens": share(score["cut_off"] for score in scores),
        "printed the end marker as text": share(score["end_marker_leaked"] for score in scores),
    }


def test_rows(rows):
    return [row for row in rows if row["split"] in TEST_SPLITS]
