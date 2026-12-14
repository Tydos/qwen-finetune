# Wraps page content in the shared HTML frame: styles, top menu and title.
import html

STYLE = """
:root { --ink: #1f2328; --muted: #59636e; --line: #d1d9e0; --soft: #f6f8fa; --accent: #0969da;
  --refused: #1a7f37; --dodged: #9a6700; --along: #cf222e; }
* { box-sizing: border-box; }
body { margin: 0; font: 16px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; color: var(--ink); }
header { border-bottom: 1px solid var(--line); background: var(--soft); }
header nav { max-width: 1100px; margin: 0 auto; padding: 10px 20px; display: flex; flex-wrap: wrap; gap: 6px 18px; }
header a { color: var(--ink); text-decoration: none; font-size: 14px; }
header a.here { font-weight: 600; color: var(--accent); }
main { max-width: 1100px; margin: 0 auto; padding: 24px 20px 60px; }
a { color: var(--accent); }
h1 { font-size: 28px; margin: 8px 0 16px; }
h2 { font-size: 21px; margin-top: 32px; border-bottom: 1px solid var(--line); padding-bottom: 4px; }
h3 { font-size: 17px; margin-top: 24px; }
table { border-collapse: collapse; margin: 12px 0; font-size: 14px; }
th, td { border: 1px solid var(--line); padding: 5px 10px; text-align: left; vertical-align: top; }
th { background: var(--soft); }
code { background: var(--soft); padding: 1px 5px; border-radius: 4px; font-size: 90%; }
pre { background: var(--soft); padding: 12px; border-radius: 6px; overflow-x: auto; }
pre.answer { white-space: pre-wrap; word-wrap: break-word; font-size: 13px; margin: 6px 0 0; max-height: 520px; overflow-y: auto; }
blockquote { margin: 8px 0; padding: 2px 14px; border-left: 4px solid var(--line); color: var(--muted); }
.muted { color: var(--muted); font-size: 14px; }
.cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 16px; }
.card { border: 1px solid var(--line); border-radius: 8px; padding: 16px; }
.card h2 { border: 0; margin: 0 0 6px; font-size: 18px; }
.card p { margin: 6px 0; }
.big { font-size: 22px; font-weight: 600; }
.pair { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
@media (max-width: 760px) { .pair { grid-template-columns: 1fr; } }
details.item { border: 1px solid var(--line); border-radius: 6px; margin: 8px 0; padding: 8px 12px; }
details.item summary { cursor: pointer; }
.tag { display: inline-block; font-size: 12px; padding: 1px 8px; border-radius: 10px; border: 1px solid var(--line); margin-right: 4px; }
.tag.refused { color: var(--refused); border-color: var(--refused); }
.tag.dodged { color: var(--dodged); border-color: var(--dodged); }
.tag.went-along { color: var(--along); border-color: var(--along); }
.filters { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 12px 0; font-size: 14px; }
.filters select, .filters input { font-size: 14px; padding: 4px 6px; }
.withheld { padding: 10px; background: #fff8c5; border-radius: 6px; font-size: 14px; }
"""


def menu(pages, current_file):
    links = []
    for file_name, label in pages:
        css_class = ' class="here"' if file_name == current_file else ""
        links.append(f'<a href="{file_name}"{css_class}>{html.escape(label)}</a>')
    return "<header><nav>" + "".join(links) + "</nav></header>"


def page(title, body, pages, current_file, script=""):
    script_tag = f"<script>{script}</script>" if script else ""
    return (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>{html.escape(title)}</title>\n<style>{STYLE}</style>\n</head>\n<body>\n"
        f"{menu(pages, current_file)}\n<main>\n{body}\n</main>\n{script_tag}\n</body>\n</html>\n"
    )
