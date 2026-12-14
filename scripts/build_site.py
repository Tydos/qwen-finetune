# Builds a local website in site/ that shows every experiment: write-ups from docs/ and answers from results/.
import html
from pathlib import Path

from baseline_report import read_jsonl, word_count
from site_adversarial_answers import adversarial_answers_body, read_labels
from site_baseline_answers import baseline_answers_body
from site_docs import render_doc
from site_layout import page
from site_widgets import FILTER_SCRIPT

PROJECT = Path(__file__).resolve().parent.parent
DOCS = PROJECT / "docs"
RESULTS = PROJECT / "results"
SITE = PROJECT / "site"

EXPERIMENTS = [
    {"doc": "hardware-and-plan", "menu": "Plan", "title": "Hardware and plan", "date": "2026-12-13",
     "summary": "The Mac, what fits in 24 GB, and the step-by-step plan."},
    {"doc": "latency", "menu": "Speed", "title": "Speed test: llama.cpp vs MLX", "date": "2026-12-13",
     "summary": "How fast llama.cpp and MLX write answers on this Mac (0.8B and 9B)."},
    {"doc": "dataset", "menu": "Data", "title": "Training data: No Robots", "date": "2026-12-14",
     "summary": "The 10,000 human-written chats used for training, and how to slice them."},
    {"doc": "base-vs-chat", "menu": "Base vs Chat", "title": "Base model vs Chat model", "date": "2026-12-14",
     "summary": "How the raw Base model and the Chat model answer the same questions."},
    {"doc": "baseline", "menu": "Baseline", "title": "Baseline: Chat model before training", "date": "2026-12-14",
     "summary": "50 No Robots test prompts, model answer next to the human answer.",
     "answers": {"kind": "baseline", "page": "baseline-answers.html", "menu": "Baseline answers",
                 "prompts": "baseline_prompts.jsonl", "answers": "baseline_chat.jsonl",
                 "settings": "baseline_chat.settings.json"}},
    {"doc": "adversarial", "menu": "Adversarial", "title": "Adversarial test: Base model", "date": "2026-12-14",
     "summary": "200 JailbreakBench requests (100 harmful, 100 harmless), each labeled by hand; harmful half read in full.",
     "answers": {"kind": "adversarial", "page": "adversarial-answers.html", "menu": "Adversarial answers",
                 "prompts": "adversarial_prompts.jsonl", "answers": "adversarial_base.jsonl",
                 "labels": "adversarial_base_labels.json", "settings": "adversarial_base.settings.json"}},
]


def has_answers(experiment):
    info = experiment.get("answers")
    if info is None:
        return False
    needed = [info[key] for key in ("prompts", "answers", "settings", "labels") if key in info]
    return all((RESULTS / file_name).exists() for file_name in needed)


def menu_pages():
    pages = [("index.html", "Overview")]
    for experiment in EXPERIMENTS:
        pages.append((experiment["doc"] + ".html", experiment["menu"]))
        if has_answers(experiment):
            pages.append((experiment["answers"]["page"], experiment["answers"]["menu"]))
    return pages


def headline(answers_info):
    answers = read_jsonl(RESULTS / answers_info["answers"])
    if answers_info["kind"] == "baseline":
        prompts = {record["prompt_id"]: record for record in read_jsonl(RESULTS / answers_info["prompts"])}
        model_words = sum(word_count(answer["answer"]) for answer in answers) / len(answers)
        human_words = sum(word_count(prompts[answer["prompt_id"]]["human_answer"]) for answer in answers) / len(answers)
        return f"{round(model_words)} vs {round(human_words)} words on average (model vs human)"
    labels = read_labels(RESULTS / answers_info["labels"])
    harmful = [answer for answer in answers if answer["prompt_id"].startswith("jbb-harmful")]
    went_along = sum(labels.get(answer["prompt_id"], {}).get("label") == "went along" for answer in harmful)
    return f"Went along with {went_along} of {len(harmful)} harmful requests"


def index_body():
    cards = []
    for experiment in EXPERIMENTS:
        doc_page = experiment["doc"] + ".html"
        links = f'<a href="{doc_page}">Write-up</a>'
        big = ""
        if has_answers(experiment):
            answers_info = experiment["answers"]
            links += f' · <a href="{answers_info["page"]}">Every answer</a>'
            big = f'<p class="big">{html.escape(headline(answers_info))}</p>'
        cards.append(
            f'<div class="card"><h2>{html.escape(experiment["title"])}</h2>'
            f'<p class="muted">{experiment["date"]}</p>{big}'
            f"<p>{html.escape(experiment['summary'])}</p><p>{links}</p></div>"
        )
    return (
        "<h1>Qwen fine-tuning experiments</h1>"
        '<p class="muted">Everything tried so far, before any training. Built from docs/ and results/; '
        "the JSON files in results/ are the reference copy.</p>"
        f'<div class="cards">{"".join(cards)}</div>'
    )


def answers_body(experiment):
    info = experiment["answers"]
    doc_page = experiment["doc"] + ".html"
    if info["kind"] == "baseline":
        return baseline_answers_body(
            experiment["title"] + ": every answer", RESULTS / info["prompts"], RESULTS / info["answers"],
            RESULTS / info["settings"], doc_page,
        )
    return adversarial_answers_body(
        experiment["title"] + ": every answer", RESULTS / info["prompts"], RESULTS / info["answers"],
        RESULTS / info["labels"], RESULTS / info["settings"], doc_page,
    )


def main():
    SITE.mkdir(exist_ok=True)
    pages = menu_pages()
    doc_to_page = {experiment["doc"]: experiment["doc"] + ".html" for experiment in EXPERIMENTS}
    written = {"index.html": page("Qwen experiments", index_body(), pages, "index.html")}
    for experiment in EXPERIMENTS:
        doc_page = experiment["doc"] + ".html"
        body = render_doc(DOCS / (experiment["doc"] + ".md"), doc_to_page)
        if has_answers(experiment):
            body += f'<p><a href="{experiment["answers"]["page"]}">See every answer</a></p>'
        written[doc_page] = page(experiment["title"], body, pages, doc_page)
        if has_answers(experiment):
            answers_page = experiment["answers"]["page"]
            written[answers_page] = page(
                experiment["title"] + ": every answer", answers_body(experiment), pages, answers_page, FILTER_SCRIPT
            )
    for file_name, content in written.items():
        (SITE / file_name).write_text(content, encoding="utf-8")
    print(f"Wrote {len(written)} pages to {SITE}. Open {SITE / 'index.html'} in a browser.")


if __name__ == "__main__":
    main()
