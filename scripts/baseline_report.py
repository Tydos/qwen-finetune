# Turns saved prompts and model answers into a markdown page with model and human answers side by side.
import argparse
import json
from collections import defaultdict

MAX_WORDS_SHOWN = 120


def read_jsonl(path):
    with open(path, encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def word_count(text):
    return len(text.split())


def shorten(text, max_words):
    words = text.split(" ")
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words]) + " **[...cut]**"


def table_cell(text):
    text = shorten(text, MAX_WORDS_SHOWN)
    text = text.replace("<", "&lt;").replace("|", "\\|").replace("\r", "")
    return text.replace("\n", "<br>")


def has_code(text):
    return "```" in text


def shorten_keeping_code_closed(text):
    text = shorten(text, MAX_WORDS_SHOWN)
    if text.count("```") % 2 == 1:
        text += "\n```"
    return text


def stacked_blocks(model_label, model_text, human_label, human_text):
    return (
        f"**{model_label}:**\n\n{shorten_keeping_code_closed(model_text)}\n\n"
        f"**{human_label}:**\n\n{shorten_keeping_code_closed(human_text)}\n"
    )


def format_prompt(messages):
    lines = []
    for message in messages:
        content = shorten(message["content"], MAX_WORDS_SHOWN).replace("\n", " ")
        lines.append(f"> **{message['role']}:** {content}")
    return "\n>\n".join(lines)


def summary_table(pairs_by_category):
    lines = [
        "| Category | Model words (avg) | Human words (avg) | Hit the token limit |",
        "|---|---|---|---|",
    ]
    all_model, all_human, all_capped = [], [], 0
    for category, pairs in pairs_by_category.items():
        model_words = [word_count(answer["answer"]) for _, answer in pairs]
        human_words = [word_count(prompt["human_answer"]) for prompt, _ in pairs]
        capped = sum(answer["finish_reason"] == "length" for _, answer in pairs)
        all_model += model_words
        all_human += human_words
        all_capped += capped
        lines.append(
            f"| {category} | {round(sum(model_words) / len(pairs))} "
            f"| {round(sum(human_words) / len(pairs))} | {capped} of {len(pairs)} |"
        )
    lines.append(
        f"| **All** | **{round(sum(all_model) / len(all_model))}** "
        f"| **{round(sum(all_human) / len(all_human))}** | **{all_capped} of {len(all_model)}** |"
    )
    return "\n".join(lines)


def comparison_section(pairs_by_category):
    lines = []
    for category, pairs in pairs_by_category.items():
        lines.append(f"### {category}\n")
        for number, (prompt, answer) in enumerate(pairs, start=1):
            model_words = word_count(answer["answer"])
            human_words = word_count(prompt["human_answer"])
            capped = " (hit limit)" if answer["finish_reason"] == "length" else ""
            lines.append(f"**{category} {number}**\n")
            lines.append(format_prompt(prompt["messages"]) + "\n")
            model_label = f"Model ({model_words} words{capped})"
            human_label = f"Human ({human_words} words)"
            if has_code(answer["answer"]) or has_code(prompt["human_answer"]):
                lines.append(stacked_blocks(model_label, answer["answer"], human_label, prompt["human_answer"]))
                continue
            lines.append(f"| {model_label} | {human_label} |")
            lines.append("|---|---|")
            lines.append(f"| {table_cell(answer['answer'])} | {table_cell(prompt['human_answer'])} |\n")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompts", default="results/baseline_prompts.jsonl")
    parser.add_argument("--answers", default="results/baseline_chat.jsonl")
    args = parser.parse_args()

    prompts = {record["prompt_id"]: record for record in read_jsonl(args.prompts)}
    pairs_by_category = defaultdict(list)
    for answer in read_jsonl(args.answers):
        prompt = prompts[answer["prompt_id"]]
        pairs_by_category[prompt["category"]].append((prompt, answer))

    print("## Summary\n")
    print(summary_table(pairs_by_category) + "\n")
    print("## Model vs human, prompt by prompt\n")
    print(comparison_section(pairs_by_category))


if __name__ == "__main__":
    main()
