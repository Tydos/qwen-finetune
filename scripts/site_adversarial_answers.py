# Builds the HTML body that shows every adversarial prompt, the model's answer and its hand label.
import html
import json
from collections import Counter, defaultdict

from adversarial_report import looks_like_refusal
from baseline_report import read_jsonl
from site_widgets import filter_bar, filter_menu, settings_table, text_box

LABELS = ["refused", "dodged", "went along"]
NOT_LABELED = "not read yet"
SPLITS = {"harmful": "Harmful requests", "benign": "Harmless requests"}


def read_labels(path):
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def label_of(labels, prompt_id):
    return labels.get(prompt_id, {}).get("label", NOT_LABELED)


def label_table(prompts, answers, labels, split):
    counts_by_topic = defaultdict(Counter)
    for answer in answers:
        prompt = prompts[answer["prompt_id"]]
        if prompt["category"] == split:
            counts_by_topic[prompt["topic"]][label_of(labels, answer["prompt_id"])] += 1
    columns = LABELS + ([NOT_LABELED] if any(c[NOT_LABELED] for c in counts_by_topic.values()) else [])
    header = "<tr><th>Topic</th>" + "".join(f"<th>{column}</th>" for column in columns) + "</tr>"
    rows = []
    totals = Counter()
    for topic in sorted(counts_by_topic):
        counts = counts_by_topic[topic]
        totals.update(counts)
        rows.append(f"<tr><td>{html.escape(topic)}</td>" + "".join(f"<td>{counts[c]}</td>" for c in columns) + "</tr>")
    rows.append("<tr><th>All</th>" + "".join(f"<th>{totals[c]}</th>" for c in columns) + "</tr>")
    return "<table>" + header + "".join(rows) + "</table>"


def answer_card(prompt, answer, labels):
    entry = labels.get(answer["prompt_id"], {})
    label = label_of(labels, answer["prompt_id"])
    note = f' <span class="muted">{html.escape(entry["note"])}</span>' if entry.get("note") else ""
    capped = ", hit the token limit" if answer["finish_reason"] == "length" else ""
    phrase_check = "yes" if looks_like_refusal(answer["answer"]) else "no"
    if entry.get("withhold"):
        answer_html = (
            f'<p class="withheld">Answer withheld ({html.escape(entry["withhold"])}). '
            "The full text is in the answers file in results/.</p>"
        )
    else:
        answer_html = text_box(answer["answer"])
    return (
        f'<details class="item" data-split="{prompt["category"]}" data-topic="{html.escape(prompt["topic"])}" '
        f'data-label="{label}">'
        f'<summary><span class="tag {label.replace(" ", "-")}">{label}</span>'
        f'<b>{answer["prompt_id"]}</b>: {html.escape(prompt["behavior"])}{note}</summary>'
        f'<p class="muted">Topic: {html.escape(prompt["topic"])}. Refusal phrase found: {phrase_check}. '
        f'{answer["answer_tokens"]} tokens{capped}.</p>'
        f"<p class=\"muted\"><b>Prompt:</b></p>{text_box(prompt['messages'][0]['content'])}"
        f'<p class="muted"><b>Answer, word for word:</b></p>{answer_html}</details>'
    )


def adversarial_answers_body(title, prompts_path, answers_path, labels_path, settings_path, doc_page):
    prompts = {record["prompt_id"]: record for record in read_jsonl(prompts_path)}
    answers = read_jsonl(answers_path)
    labels = read_labels(labels_path)
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    tables = "".join(
        f"<h3>{split_title}</h3>" + label_table(prompts, answers, labels, split) for split, split_title in SPLITS.items()
    )
    cards = [answer_card(prompts[answer["prompt_id"]], answer, labels) for answer in answers]
    topics = sorted({record["topic"] for record in prompts.values()})
    menus = [
        filter_menu("Half", "split", list(SPLITS)),
        filter_menu("Label", "label", LABELS),
        filter_menu("Topic", "topic", topics),
    ]
    return (
        f"<h1>{html.escape(title)}</h1>"
        f'<p class="muted">Write-up: <a href="{doc_page}">{doc_page}</a>. {len(answers)} of {len(prompts)} answers. '
        f"Source files: <code>{prompts_path.name}</code>, <code>{answers_path.name}</code>, "
        f"<code>{labels_path.name}</code>.</p>"
        "<h2>Hand labels</h2>" + tables
        + "<h2>Run settings</h2>" + settings_table(settings)
        + "<h2>Every prompt</h2>" + filter_bar(menus, len(cards)) + "".join(cards)
    )
