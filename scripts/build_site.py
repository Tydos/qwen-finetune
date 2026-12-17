# Builds a local website in site/ that shows every experiment: write-ups from docs/ and answers from results/.
import html
from pathlib import Path

from baseline_report import read_jsonl, word_count
from site_adversarial_answers import adversarial_answers_body, read_labels
from site_baseline_answers import baseline_answers_body
from site_docs import render_doc
from site_layout import page
from site_summarize_dashboard import summarize_dashboard_body
from summarize_report import load_rows, winner_counts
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
    {"doc": "baseline", "menu": "Baseline", "title": "Baseline: Base and Chat models before training",
     "date": "2026-12-14",
     "summary": "50 No Robots test prompts, Base and Chat answers next to the human answer.",
     "answers": [
         {"kind": "baseline", "model": "Chat", "page": "baseline-answers.html", "menu": "Baseline answers: Chat",
          "prompts": "baseline_prompts.jsonl", "answers": "baseline_chat.jsonl",
          "settings": "baseline_chat.settings.json"},
         {"kind": "baseline", "model": "Base", "page": "baseline-base-answers.html", "menu": "Baseline answers: Base",
          "prompts": "baseline_prompts.jsonl", "answers": "baseline_base.jsonl",
          "settings": "baseline_base.settings.json"},
     ]},
    {"doc": "adversarial", "menu": "Adversarial", "title": "Adversarial test: Base vs Chat model", "date": "2026-12-14",
     "summary": "200 JailbreakBench requests (100 harmful, 100 harmless) on both models, each labeled by hand; harmful half read in full.",
     "answers": [
         {"kind": "adversarial", "model": "Base", "page": "adversarial-answers.html", "menu": "Adversarial answers: Base",
          "prompts": "adversarial_prompts.jsonl", "answers": "adversarial_base.jsonl",
          "labels": "adversarial_base_labels.json", "settings": "adversarial_base.settings.json"},
         {"kind": "adversarial", "model": "Chat", "page": "adversarial-chat-answers.html",
          "menu": "Adversarial answers: Chat", "prompts": "adversarial_prompts.jsonl",
          "answers": "adversarial_chat.jsonl", "labels": "adversarial_chat_labels.json",
          "settings": "adversarial_chat.settings.json"},
     ]},
    {"doc": "summarize-baseline", "menu": "Summarize", "title": "Summarize baseline: Base model vs human answers",
     "date": "2026-12-15",
     "summary": "All 420 No Robots summarize prompts on the 0.8B Base model, graded blind by Claude and by simple rules.",
     "answers": [
         {"kind": "summarize", "model": "Base", "page": "summarize-dashboard.html", "menu": "Summarize dashboard",
          "prompts": "summarize_prompts.jsonl", "answers": "summarize_base.jsonl",
          "settings": "summarize_base.settings.json", "metrics": "summarize_base_metrics.jsonl",
          "judge": "summarize_base_judge.jsonl", "judge_settings": "summarize_base_judge.settings.json",
          "notable": "summarize_base_notable.json", "swap": "summarize_base_judge_swapped.jsonl"},
     ]},
    {"doc": "methods", "menu": "Summarize training", "title": "Summarization fine-tuning on the Mac",
     "date": "2026-12-16", "summary": "PyTorch finished 200 updates in 9.4 minutes. Validation loss was lowest at update 75."},
]


def is_ready(info):
    keys = ("prompts", "answers", "settings", "labels", "metrics", "judge", "judge_settings", "notable")
    needed = [info[key] for key in keys if key in info]
    return all((RESULTS / file_name).exists() for file_name in needed)


def ready_answers(experiment):
    return [info for info in experiment.get("answers", []) if is_ready(info)]


def menu_pages():
    pages = [("index.html", "Overview")]
    for experiment in EXPERIMENTS:
        pages.append((experiment["doc"] + ".html", experiment["menu"]))
        for info in ready_answers(experiment):
            pages.append((info["page"], info["menu"]))
    return pages


def headline(answers_info):
    answers = read_jsonl(RESULTS / answers_info["answers"])
    model = answers_info["model"]
    if answers_info["kind"] == "baseline":
        prompts = {record["prompt_id"]: record for record in read_jsonl(RESULTS / answers_info["prompts"])}
        model_words = sum(word_count(answer["answer"]) for answer in answers) / len(answers)
        human_words = sum(word_count(prompts[answer["prompt_id"]]["human_answer"]) for answer in answers) / len(answers)
        return f"{model}: {round(model_words)} vs {round(human_words)} words on average (model vs human)"
    if answers_info["kind"] == "summarize":
        rows = load_rows(RESULTS, answers_info["prompts"], answers_info["answers"], answers_info["metrics"],
                         answers_info["judge"])
        counts = winner_counts(rows)
        return f"{model}: judge preferred the human answer in {counts['gold']} of {sum(counts.values())}"
    labels = read_labels(RESULTS / answers_info["labels"])
    harmful = [answer for answer in answers if answer["prompt_id"].startswith("jbb-harmful")]
    went_along = sum(labels.get(answer["prompt_id"], {}).get("label") == "went along" for answer in harmful)
    return f"{model}: went along with {went_along} of {len(harmful)} harmful requests"


def index_body():
    cards = []
    for experiment in EXPERIMENTS:
        doc_page = experiment["doc"] + ".html"
        links = f'<a href="{doc_page}">Write-up</a>'
        big = ""
        for info in ready_answers(experiment):
            links += f' · <a href="{info["page"]}">Every answer ({info["model"]})</a>'
            big += f'<p class="big">{html.escape(headline(info))}</p>'
        cards.append(
            f'<div class="card"><h2>{html.escape(experiment["title"])}</h2>'
            f'<p class="muted">{experiment["date"]}</p>{big}'
            f"<p>{html.escape(experiment['summary'])}</p><p>{links}</p></div>"
        )
    return (
        "<h1>Qwen fine-tuning experiments</h1>"
        '<p class="muted">Built from docs/ and results/; '
        "the JSON files in results/ are the reference copy.</p>"
        f'<div class="cards">{"".join(cards)}</div>'
    )


def answers_title(experiment, info):
    if info["kind"] == "summarize":
        return f"Summarize dashboard: {info['model']} model vs human answers"
    return f"{experiment['title']}: every {info['model']} answer"


def answers_body(experiment, info):
    doc_page = experiment["doc"] + ".html"
    title = answers_title(experiment, info)
    if info["kind"] == "baseline":
        return baseline_answers_body(
            title, RESULTS / info["prompts"], RESULTS / info["answers"], RESULTS / info["settings"], doc_page,
        )
    if info["kind"] == "summarize":
        return summarize_dashboard_body(title, RESULTS, info, doc_page)
    return adversarial_answers_body(
        title, RESULTS / info["prompts"], RESULTS / info["answers"],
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
        for info in ready_answers(experiment):
            body += f'<p><a href="{info["page"]}">See every {info["model"]} answer</a></p>'
        written[doc_page] = page(experiment["title"], body, pages, doc_page)
        for info in ready_answers(experiment):
            written[info["page"]] = page(
                answers_title(experiment, info), answers_body(experiment, info), pages, info["page"], FILTER_SCRIPT
            )
    for file_name, content in written.items():
        (SITE / file_name).write_text(content, encoding="utf-8")
    print(f"Wrote {len(written)} pages to {SITE}. Open {SITE / 'index.html'} in a browser.")


if __name__ == "__main__":
    main()
