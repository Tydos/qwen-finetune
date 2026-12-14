# Builds the HTML body that shows each No Robots test prompt with the model's answer next to the human answer.
import html
import json
from collections import defaultdict

from baseline_report import read_jsonl, summary_table, word_count
from site_docs import MARKDOWN
from site_widgets import filter_bar, filter_menu, settings_table, text_box


def pair_up(prompts_path, answers_path):
    prompts = {record["prompt_id"]: record for record in read_jsonl(prompts_path)}
    pairs_by_category = defaultdict(list)
    for answer in read_jsonl(answers_path):
        prompt = prompts[answer["prompt_id"]]
        pairs_by_category[prompt["category"]].append((prompt, answer))
    return pairs_by_category


def prompt_block(messages):
    parts = []
    for message in messages:
        parts.append(f'<p class="muted"><b>{html.escape(message["role"])}:</b></p>{text_box(message["content"])}')
    return "".join(parts)


def answer_card(category, number, prompt, answer):
    model_words = word_count(answer["answer"])
    human_words = word_count(prompt["human_answer"])
    capped = answer["finish_reason"] == "length"
    capped_text = ", hit the token limit" if capped else ""
    return (
        f'<details class="item" data-category="{html.escape(category)}" data-capped="{"yes" if capped else "no"}">'
        f"<summary><b>{html.escape(category)} {number}</b> "
        f'<span class="muted">model {model_words} words{capped_text}, human {human_words} words</span></summary>'
        f"{prompt_block(prompt['messages'])}"
        '<div class="pair">'
        f'<div><p class="muted"><b>Model</b> ({model_words} words{capped_text})</p>{text_box(answer["answer"])}</div>'
        f'<div><p class="muted"><b>Human</b> ({human_words} words)</p>{text_box(prompt["human_answer"])}</div>'
        "</div></details>"
    )


def baseline_answers_body(title, prompts_path, answers_path, settings_path, doc_page):
    pairs_by_category = pair_up(prompts_path, answers_path)
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    cards = []
    for category, pairs in pairs_by_category.items():
        for number, (prompt, answer) in enumerate(pairs, start=1):
            cards.append(answer_card(category, number, prompt, answer))
    menus = [
        filter_menu("Category", "category", list(pairs_by_category)),
        filter_menu("Hit the token limit", "capped", ["yes", "no"]),
    ]
    return (
        f"<h1>{html.escape(title)}</h1>"
        f'<p class="muted">Write-up: <a href="{doc_page}">{doc_page}</a>. '
        f"Source files: <code>{prompts_path.name}</code>, <code>{answers_path.name}</code>. "
        'Human answers and prompts are from <a href="https://huggingface.co/datasets/HuggingFaceH4/no_robots">'
        "No Robots</a> (CC BY-NC 4.0).</p>"
        "<h2>Summary</h2>" + MARKDOWN.render(summary_table(pairs_by_category))
        + "<h2>Run settings</h2>" + settings_table(settings)
        + "<h2>Every prompt</h2>" + filter_bar(menus, len(cards)) + "".join(cards)
    )
