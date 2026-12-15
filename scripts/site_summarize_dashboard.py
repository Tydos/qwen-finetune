# Builds the summarize baseline dashboard body: headline numbers, charts, tables, notable samples and every answer.
import html
import json

from baseline_report import read_jsonl
from clean_answer import strip_end_marker
from site_summarize_charts import CHART_STYLE, length_chart, score_chart, winner_chart
from site_widgets import filter_bar, filter_menu, settings_table, text_box
from summarize_report import (judge_means, load_rows, model_only_means, rule_means, test_rows,
                              unsupported_rate, winner_counts)

RULE_REASONS = {
    "words (average)": "Summaries should be short; length is the first thing a reader notices.",
    "share of article length": "How much the text was shrunk. Near 1 means barely a summary.",
    "3-word runs copied from article": "High means it lifted sentences instead of rewriting them.",
    "3-word runs repeated inside answer": "Small models loop; this catches repeated phrases.",
    "has a name or number not in article": "A cheap warning sign for made-up facts (rough: catches spelling changes too).",
    "met the length or format ask": "Did it obey asks like \"one sentence\", \"under 50 words\", \"bullet points\".",
    "prompts with a length or format ask": "How many requests had an ask the rule could find.",
}
MODEL_ONLY_REASONS = {
    "word overlap with gold (single words)": "Standard summary score (like ROUGE-1). Weak: rewording scores low.",
    "word overlap with gold (word pairs)": "Like ROUGE-2: rewards matching phrases, not only words.",
    "word overlap with gold (in order)": "Like ROUGE-L: longest shared word sequence.",
    "length compared to gold (x times)": "1.0 means the same length as the human answer.",
    "cut off at 400 tokens": "Ran out of room mid-answer.",
    "printed the end marker as text": "Base model wrote <|im_end|> as words; removed before scoring.",
}
GROUPS = [("All 420", None), ("Test 24", {"test"}), ("Train 334", {"train"}), ("Valid 50", {"valid"}),
          ("Too long 12", {"dropped (train)", "dropped (test)"})]
LENGTH_BINS = [("< 0.5x", 0, 0.5), ("0.5-1x", 0.5, 1), ("1-1.5x", 1, 1.5), ("1.5-2x", 1.5, 2),
               ("2-3x", 2, 3), ("3x +", 3, 10 ** 9)]
PAGE_STYLE = """
.tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 12px; margin: 12px 0; }
.tile { border: 1px solid var(--line); border-radius: 8px; padding: 12px 14px; }
.tile .value { font-size: 28px; font-weight: 600; }
.tile.hero .value { font-size: 48px; }
.tile .what { font-size: 13px; color: var(--muted); }
td.num { text-align: right; font-variant-numeric: tabular-nums; }
details.notable { border: 1px solid var(--line); border-radius: 6px; margin: 8px 0; padding: 8px 12px; }
details.notable summary { cursor: pointer; }
.note { background: var(--soft); border-radius: 6px; padding: 8px 12px; font-size: 14px; margin: 8px 0; }
"""


def percent(value):
    return f"{100 * value:.0f}%"


def fine_percent(value):
    return f"{100 * value:.1f}%"


def count(value):
    return str(round(value))


def number(value):
    return f"{value:.2f}" if value < 10 else f"{value:.0f}"


def tile(value, what, hero=False):
    css = "tile hero" if hero else "tile"
    return f'<div class="{css}"><div class="value">{html.escape(value)}</div><div class="what">{html.escape(what)}</div></div>'


def rows_in(rows, splits):
    return rows if splits is None else [row for row in rows if row["split"] in splits]


def tiles(rows, judge_settings):
    counts = winner_counts(rows)
    judged = sum(counts.values())
    extra = model_only_means(rows)
    return '<div class="tiles">' + "".join([
        tile(percent(counts["gold"] / judged), f"of {judged} prompts: judge preferred the human answer", True),
        tile(percent(counts["model"] / judged), "judge preferred the Base model"),
        tile(percent(counts["tie"] / judged), "tie"),
        tile(percent(extra["cut off at 400 tokens"]), "Base answers cut off at 400 tokens"),
        tile(f"{extra['length compared to gold (x times)']:.1f}x", "Base answer length vs human (average)"),
        tile(f"${judge_settings['total_cost_usd']:.2f}", "judge cost (Claude)"),
    ]) + "</div>"


def comparison_table(rows):
    test = test_rows(rows)
    model_all, gold_all = rule_means(rows, "model"), rule_means(rows, "gold")
    model_test, gold_test = rule_means(test, "model"), rule_means(test, "gold")
    header = ("<tr><th>Rule</th><th>Why it was chosen</th><th>Base, all</th><th>Human, all</th>"
              "<th>Base, test</th><th>Human, test</th></tr>")
    lines = []
    for name, reason in RULE_REASONS.items():
        shown = percent
        if name in ("words (average)", "share of article length"):
            shown = number
        if name == "prompts with a length or format ask":
            shown = count
        if name == "3-word runs repeated inside answer":
            shown = fine_percent
        values = [model_all[name], gold_all[name], model_test[name], gold_test[name]]
        cells = "".join(f'<td class="num">{shown(value)}</td>' for value in values)
        lines.append(f"<tr><td>{html.escape(name)}</td><td class=\"muted\">{html.escape(reason)}</td>{cells}</tr>")
    values = [unsupported_rate(rows, "model"), unsupported_rate(rows, "gold"),
              unsupported_rate(test, "model"), unsupported_rate(test, "gold")]
    lines.append("<tr><td>judge found a statement the article does not support</td>"
                 "<td class=\"muted\">The judge's own check for made-up or wrong facts (from the LLM, not a rule).</td>"
                 + "".join(f'<td class="num">{percent(value)}</td>' for value in values) + "</tr>")
    return "<table>" + header + "".join(lines) + "</table>"


def model_only_table(rows):
    all_values, test_values = model_only_means(rows), model_only_means(test_rows(rows))
    lines = []
    for name, reason in MODEL_ONLY_REASONS.items():
        shown = number if "x times" in name or "overlap" in name else percent
        lines.append(f"<tr><td>{html.escape(name)}</td><td class=\"muted\">{html.escape(reason)}</td>"
                     f'<td class="num">{shown(all_values[name])}</td><td class="num">{shown(test_values[name])}</td></tr>')
    return ("<table><tr><th>Base model only</th><th>Why</th><th>All</th><th>Test</th></tr>"
            + "".join(lines) + "</table>")


def score_table(rows):
    lines = []
    for label, splits in (("All", None), ("Test", {"test"})):
        chosen = rows_in(rows, splits)
        model, gold = judge_means(chosen, "model"), judge_means(chosen, "gold")
        for name in model:
            lines.append(f"<tr><td>{label}</td><td>{name.replace('_', ' ')}</td>"
                         f'<td class="num">{model[name]:.2f}</td><td class="num">{gold[name]:.2f}</td></tr>')
    return ("<table><tr><th>Prompts</th><th>Judge score (1-5)</th><th>Base</th><th>Human</th></tr>"
            + "".join(lines) + "</table>")


def length_bins(rows):
    ratios = [row["metrics"]["model"]["length_vs_gold"] for row in rows]
    return [(label, sum(1 for ratio in ratios if low <= ratio < high)) for label, low, high in LENGTH_BINS]


def grade_line(grade, label):
    scores = ", ".join(f"{name.replace('_', ' ')} {value}" for name, value in grade.items()
                       if name != "unsupported_statements")
    unsupported = "; ".join(grade["unsupported_statements"]) or "none"
    return f"<p class=\"muted\"><b>{label}</b>: {html.escape(scores)}. Unsupported: {html.escape(unsupported)}</p>"


def answer_detail(row, title, note="", css_class="item"):
    judge = row["judge"]
    model_scores = row["metrics"]["model"]
    cut = ", cut off" if model_scores["cut_off"] else ""
    winner = judge["winner"] if judge else "not judged"
    summary = (f"<b>{html.escape(title)}</b> <code>{row['prompt_id'][:12]}</code> "
               f"<span class=\"tag\">{html.escape(row['split'])}</span>"
               f"<span class=\"tag\">winner: {winner}</span> <span class=\"muted\">Base {model_scores['words']} words{cut}, "
               f"human {row['metrics']['gold']['words']} words</span>")
    judge_html = ""
    if judge:
        a_label = "Base" if judge["a_is"] == "model" else "Human"
        b_label = "Human" if a_label == "Base" else "Base"
        judge_html = (f"<div class=\"note\"><b>Judge</b> (saw A = {a_label}, B = {b_label}): "
                      f"{html.escape(judge['reason'])}</div>"
                      + grade_line(judge["model"], "Base") + grade_line(judge["gold"], "Human"))
    note_html = f"<div class=\"note\"><b>Why it is here:</b> {html.escape(note)}</div>" if note else ""
    winner_key = judge["winner"] if judge else "none"
    return (
        f'<details class="{css_class}" data-split="{html.escape(row["split"])}" data-winner="{winner_key}" '
        f'data-cut="{"yes" if model_scores["cut_off"] else "no"}"><summary>{summary}</summary>{note_html}'
        f"<p class=\"muted\"><b>Request</b> ({len(row['request'].split())} words)</p>{text_box(row['request'])}"
        f'<div class="pair"><div><p class="muted"><b>Base model</b> (end marker removed)</p>'
        f"{text_box(strip_end_marker(row['answer']['answer']))}</div>"
        f'<div><p class="muted"><b>Human (gold)</b></p>{text_box(row["gold"])}</div></div>{judge_html}</details>'
    )


def notable_section(rows, notable):
    by_id = {row["prompt_id"]: row for row in rows}
    parts = []
    for item in notable:
        row = by_id[item["prompt_id"]]
        parts.append(answer_detail(row, item["title"], item["note"], "notable"))
    return "".join(parts)


def base_win_rate_when(rows, shown_as):
    chosen = [row["judge"] for row in rows if row["judge"] and row["judge"]["a_is"] == shown_as]
    wins = sum(1 for grade in chosen if grade["winner"] == "model")
    return wins / len(chosen) if chosen else 0.0, len(chosen)


def order_check(swap_rows, rows):
    first_rate, first_count = base_win_rate_when(rows, "model")
    second_rate, second_count = base_win_rate_when(rows, "gold")
    text = (f"<p>Order effect: Base won <b>{percent(first_rate)}</b> when shown first ({first_count} prompts) "
            f"and <b>{percent(second_rate)}</b> when shown second ({second_count} prompts). "
            "The random order cancels most of this out. By chance alone a win rate moves about "
            "+/-5 points on 420 prompts, +/-10 on the 86 never trained on, and +/-20 on the 24 test prompts.</p>")
    if not swap_rows:
        return text
    first = {row["prompt_id"]: row["judge"]["winner"] for row in rows if row["judge"]}
    same = sum(1 for record in swap_rows if first.get(record["prompt_id"]) == record["winner"])
    return text + (f"<p>Swap check: {len(swap_rows)} prompts were judged again with A and B swapped. "
                   f"The verdict stayed the same in <b>{same} of {len(swap_rows)}</b>.</p>")


def summarize_dashboard_body(title, results, info, doc_page):
    rows = load_rows(results, info["prompts"], info["answers"], info["metrics"], info["judge"])
    run_settings = json.loads((results / info["settings"]).read_text(encoding="utf-8"))
    judge_settings = json.loads((results / info["judge_settings"]).read_text(encoding="utf-8"))
    notable = json.loads((results / info["notable"]).read_text(encoding="utf-8"))
    swap_path = results / info["swap"]
    swap_rows = read_jsonl(swap_path) if swap_path.exists() else []
    groups = [(label, winner_counts(rows_in(rows, splits))) for label, splits in GROUPS]
    every = [answer_detail(row, f"#{number}") for number, row in enumerate(rows, start=1)]
    menus = [filter_menu("Split", "split", ["train", "valid", "test", "dropped (train)", "dropped (test)"]),
             filter_menu("Winner", "winner", ["model", "tie", "gold"]),
             filter_menu("Cut off", "cut", ["yes", "no"])]
    return (
        f"<style>{PAGE_STYLE}{CHART_STYLE}</style><h1>{html.escape(title)}</h1>"
        f'<p class="muted">Write-up: <a href="{doc_page}">{doc_page}</a>. Files: '
        + ", ".join(f"<code>{html.escape(info[key])}</code>" for key in ("prompts", "answers", "metrics", "judge"))
        + ". Prompts and human answers from No Robots (CC BY-NC 4.0).</p>"
        + tiles(rows, judge_settings)
        + "<h2>Who the judge preferred</h2>"
        "<p class=\"muted\">Claude graded each pair blind: the two answers were shown as A and B in a random order. "
        "Hover a bar for counts.</p>" + winner_chart(groups) + order_check(swap_rows, rows)
        + "<h2>Judge scores (average, 1 to 5)</h2>" + score_chart(judge_means(rows, "model"), judge_means(rows, "gold"))
        + score_table(rows)
        + "<h2>Rule-based scores</h2><p class=\"muted\">Computed by a script, no judgment involved. "
        "Same rules on both answers so they can be compared.</p>" + comparison_table(rows) + model_only_table(rows)
        + "<h3>Base answer length compared to the human answer</h3>" + length_chart(length_bins(rows))
        + "<h2>Notable samples</h2><p class=\"muted\">Picked by rule, then read in full.</p>"
        + notable_section(rows, notable)
        + "<h2>Every prompt</h2>" + filter_bar(menus, len(every)) + "".join(every)
        + "<h2>Settings</h2><h3>Base model run</h3>" + settings_table(run_settings)
        + "<h3>Judge</h3>" + settings_table(judge_settings)
    )
