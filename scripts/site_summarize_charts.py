# Draws the small inline SVG charts for the summarize dashboard: who won, judge scores, and answer length.
import html

MODEL_COLOR = "#257de0"
GOLD_COLOR = "#f47230"
TIE_COLOR = "#b4b4b4"
INK = "#1f2328"
MUTED = "#59636e"
GRID = "#e3e7eb"
FONT = 'font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"'

CHART_STYLE = """
.legend { display: flex; gap: 16px; font-size: 13px; color: var(--muted); margin: 4px 0; }
.legend span::before { content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 2px;
  margin-right: 6px; background: var(--swatch); vertical-align: -1px; }
.chart svg rect:hover { opacity: 0.8; }
.chart { margin: 8px 0 20px; }
"""


def legend(items):
    spans = "".join(f'<span style="--swatch:{color}">{html.escape(label)}</span>' for label, color in items)
    return f'<div class="legend">{spans}</div>'


def svg(width, height, inner, label):
    return (
        f'<div class="chart"><svg viewBox="0 0 {width} {height}" width="100%" style="max-width:{width}px" '
        f'role="img" aria-label="{html.escape(label)}" {FONT}>{inner}</svg></div>'
    )


def text(x, y, words, anchor="start", color=INK, size=13, weight="normal"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}">{html.escape(words)}</text>')


def bar(x, y, width, height, color, tip):
    return (f'<rect x="{x:.1f}" y="{y}" width="{max(0, width):.1f}" height="{height}" rx="3" fill="{color}">'
            f"<title>{html.escape(tip)}</title></rect>")


def winner_chart(groups):
    left, width, row_height, gap = 120, 520, 26, 18
    height = len(groups) * (row_height + gap) + 10
    parts = []
    for index, (label, counts) in enumerate(groups):
        y = 8 + index * (row_height + gap)
        total = sum(counts.values()) or 1
        parts.append(text(left - 10, y + 18, label, "end"))
        x = left
        for key, color, name in (("model", MODEL_COLOR, "Base model better"), ("tie", TIE_COLOR, "Tie"),
                                 ("gold", GOLD_COLOR, "Human better")):
            segment = width * counts[key] / total
            tip = f"{label}: {name} {counts[key]} of {total} ({100 * counts[key] / total:.0f}%)"
            parts.append(bar(x, y, segment - 2, row_height, color, tip))
            if segment > 44:
                parts.append(text(x + segment / 2, y + 18, f"{100 * counts[key] / total:.0f}%", "middle",
                                  "#ffffff", 13, "600"))
            x += segment
    chart = svg(left + width + 10, height, "".join(parts), "Judge verdicts: Base model vs human answer")
    return legend([("Base model better", MODEL_COLOR), ("Tie", TIE_COLOR), ("Human better", GOLD_COLOR)]) + chart


def score_chart(model_scores, gold_scores):
    left, width, bar_height, group_gap = 130, 460, 13, 16
    names = list(model_scores)
    height = len(names) * (2 * bar_height + 2 + group_gap) + 34
    parts = []
    for tick in range(0, 6):
        x = left + width * tick / 5
        parts.append(f'<line x1="{x}" y1="4" x2="{x}" y2="{height - 22}" stroke="{GRID}"/>')
        parts.append(text(x, height - 6, str(tick), "middle", MUTED, 12))
    for index, name in enumerate(names):
        y = 8 + index * (2 * bar_height + 2 + group_gap)
        parts.append(text(left - 10, y + bar_height + 5, name.replace("_", " "), "end"))
        for offset, who, value, color in ((0, "Base model", model_scores[name], MODEL_COLOR),
                                          (bar_height + 2, "Human", gold_scores[name], GOLD_COLOR)):
            bar_width = width * value / 5
            parts.append(bar(left, y + offset, bar_width, bar_height, color, f"{who}, {name}: {value:.2f} of 5"))
            parts.append(text(left + bar_width + 6, y + offset + 11, f"{value:.2f}", "start", MUTED, 12))
    chart = svg(left + width + 50, height, "".join(parts), "Average judge scores out of 5")
    return legend([("Base model", MODEL_COLOR), ("Human", GOLD_COLOR)]) + chart


def length_chart(bins):
    left, bottom, plot_height, column = 40, 30, 150, 70
    tallest = max(count for _, count in bins) or 1
    width = left + column * len(bins) + 10
    height = plot_height + bottom + 20
    parts = [f'<line x1="{left}" y1="{plot_height + 16}" x2="{width}" y2="{plot_height + 16}" stroke="{GRID}"/>']
    for index, (label, count) in enumerate(bins):
        bar_height = plot_height * count / tallest
        x = left + index * column + 6
        y = plot_height + 16 - bar_height
        parts.append(bar(x, y, column - 12, bar_height, MODEL_COLOR, f"{label} the human length: {count} answers"))
        parts.append(text(x + (column - 12) / 2, y - 4, str(count), "middle", MUTED, 12))
        parts.append(text(x + (column - 12) / 2, plot_height + 34, label, "middle", INK, 12))
    return svg(width, height, "".join(parts), "Base answer length compared to the human answer")
