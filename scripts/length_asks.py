# Finds length or format asks in a request ("in one sentence", "under 50 words", "bullet points") and checks an answer against them.
import re

NUMBER_WORDS = {"a": 1, "one": 1, "single": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
                "seven": 7, "eight": 8, "nine": 9, "ten": 10}
LEAD_IN = r"(?:in|into|to|under|within|using|with|than|of|at most|maximum|max|about|around|only|just|a)"
COUNT = r"(\d+|a|one|single|two|three|four|five|six|seven|eight|nine|ten)"
ASK_PATTERN = re.compile(LEAD_IN + r"\s+" + COUNT + r"[- ](sentence|word|paragraph)s?\b", re.IGNORECASE)
OR_NUMBER = re.compile(r"\s*or\s+" + COUNT + r"\b", re.IGNORECASE)
SHORT_FORMS = re.compile(r"\b(Mr|Mrs|Ms|Dr|St|Vol|vs|No|Jr|Sr|Inc|Co|e\.g|i\.e|[A-Z])\.")
WORD_SLACK = 1.1


def to_number(text):
    text = text.lower()
    if text.isdigit():
        return int(text)
    return NUMBER_WORDS[text]


def is_minimum_or_per_item(request, match):
    before = request[max(0, match.start() - 12):match.start()].lower()
    after = request[match.end():match.end() + 12].lower()
    is_minimum = "more" in before and "no more" not in before and "not more" not in before
    is_per_item = bool(re.match(r"\s*(per|for each|each|for every)\b", after))
    return is_minimum or is_per_item


def upper_limit(request, match, number):
    after = request[match.end():match.end() + 14]
    or_more = OR_NUMBER.match(after)
    if or_more:
        return max(number, to_number(or_more.group(1)))
    return number


def find_asks(request):
    asks = []
    for match in ASK_PATTERN.finditer(request):
        if is_minimum_or_per_item(request, match):
            continue
        number = upper_limit(request, match, to_number(match.group(1)))
        unit = match.group(2).lower()
        if unit == "word" and number < 5:
            continue
        asks.append({"unit": unit, "limit": number, "text": match.group(0)})
    if re.search(r"\bbullet", request, re.IGNORECASE):
        asks.append({"unit": "bullets", "limit": None, "text": "bullet"})
    return asks


def count_sentences(text):
    text = SHORT_FORMS.sub(lambda match: match.group(1), text)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    total = 0
    for line in lines:
        pieces = [piece for piece in re.split(r"(?<=[.!?])\s+", line) if re.search(r"[a-zA-Z]", piece)]
        total += max(1, len(pieces))
    return total


def count_paragraphs(text):
    return len([block for block in re.split(r"\n\s*\n", text.strip()) if block.strip()])


def has_bullets(text):
    return bool(re.search(r"^\s*([-*•]|\d+[.)])\s+", text, re.MULTILINE))


def answer_size(answer, unit):
    if unit == "sentence":
        return count_sentences(answer)
    if unit == "paragraph":
        return count_paragraphs(answer)
    return len(answer.split())


def ask_met(ask, answer):
    if ask["unit"] == "bullets":
        return has_bullets(answer)
    size = answer_size(answer, ask["unit"])
    if ask["unit"] == "word":
        return size <= ask["limit"] * WORD_SLACK
    return size <= ask["limit"]


def check_asks(request, answer):
    asks = find_asks(request)
    results = [{"ask": ask["text"], "met": ask_met(ask, answer)} for ask in asks]
    return results
