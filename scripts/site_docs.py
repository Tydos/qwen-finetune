# Turns a markdown write-up from docs/ into HTML, with links between docs pointed at the site pages.
import re

from markdown_it import MarkdownIt

MARKDOWN = MarkdownIt("js-default")
DOC_LINK = re.compile(r'href="(?:docs/)?([\w-]+)\.md"')


def render_doc(path, doc_to_page):
    text = path.read_text(encoding="utf-8")
    body = MARKDOWN.render(text)

    def point_at_page(match):
        page_file = doc_to_page.get(match.group(1))
        if page_file is None:
            return match.group(0)
        return f'href="{page_file}"'

    return DOC_LINK.sub(point_at_page, body)
