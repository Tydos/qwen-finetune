# Small shared pieces for answer pages: escaped text boxes, filter menus and the filter script.
import html

FILTER_SCRIPT = """
function applyFilters() {
  const menus = document.querySelectorAll('select[data-filter]');
  const words = document.getElementById('search').value.toLowerCase();
  let shown = 0;
  document.querySelectorAll('details.item').forEach(function (item) {
    let keep = true;
    menus.forEach(function (menu) {
      if (menu.value && item.dataset[menu.dataset.filter] !== menu.value) { keep = false; }
    });
    if (words && !item.textContent.toLowerCase().includes(words)) { keep = false; }
    item.style.display = keep ? '' : 'none';
    if (keep) { shown += 1; }
  });
  document.getElementById('shown').textContent = shown;
}
function setAll(open) {
  document.querySelectorAll('details.item').forEach(function (item) {
    if (item.style.display !== 'none') { item.open = open; }
  });
}
document.querySelectorAll('select[data-filter], #search').forEach(function (box) {
  box.addEventListener('input', applyFilters);
});
"""


def text_box(text):
    return f'<pre class="answer">{html.escape(text)}</pre>'


def filter_menu(label, key, values):
    options = '<option value="">All</option>' + "".join(
        f'<option value="{html.escape(value)}">{html.escape(value)}</option>' for value in values
    )
    return f'<label>{html.escape(label)} <select data-filter="{key}">{options}</select></label>'


def filter_bar(menus, total):
    return (
        '<div class="filters">' + "".join(menus)
        + '<label>Search <input id="search" type="search" placeholder="words in prompt or answer"></label>'
        + f'<span class="muted">Showing <span id="shown">{total}</span> of {total}</span>'
        + '<button type="button" onclick="setAll(true)">Open all</button>'
        + '<button type="button" onclick="setAll(false)">Close all</button></div>'
    )


def settings_table(settings):
    rows = []
    for key, value in settings.items():
        if isinstance(value, dict):
            value = ", ".join(f"{inner_key} {inner_value}" for inner_key, inner_value in value.items())
        rows.append(f"<tr><th>{html.escape(str(key))}</th><td>{html.escape(str(value))}</td></tr>")
    return "<table>" + "".join(rows) + "</table>"
