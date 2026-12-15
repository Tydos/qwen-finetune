# Builds the blind A/B grading request for one summary pair and maps the grader's reply back to model vs gold.
import json
import random

SYSTEM_PROMPT = (
    "You grade summaries written in reply to a request. Judge only from the request and the text inside it. "
    "You do not know who wrote each answer; do not guess. Grade each answer on its own, then pick the better one. "
    "Reply only with the JSON asked for."
)

RUBRIC = """Score each answer from 1 (very poor) to 5 (excellent) on:
- accuracy: every statement is supported by the text in the request; nothing invented or wrong.
- coverage: the key points the request asks for are there.
- follows_request: does what was asked, including length, format and focus (for example "one sentence", "bullet points", "what does it say about X").
- clarity: easy to read, no repeats, no rambling, not cut off mid-sentence.
Also list any statements in the answer that the text does not support (empty list if none).
Then give "better": "A", "B" or "tie", and a one or two sentence reason."""

SCORE_NAMES = ["accuracy", "coverage", "follows_request", "clarity"]

ONE_ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        **{name: {"type": "integer", "minimum": 1, "maximum": 5} for name in SCORE_NAMES},
        "unsupported_statements": {"type": "array", "items": {"type": "string"}},
    },
    "required": SCORE_NAMES + ["unsupported_statements"],
}

SCHEMA = {
    "type": "object",
    "properties": {
        "A": ONE_ANSWER_SCHEMA,
        "B": ONE_ANSWER_SCHEMA,
        "better": {"type": "string", "enum": ["A", "B", "tie"]},
        "reason": {"type": "string"},
    },
    "required": ["A", "B", "better", "reason"],
}


def model_is_a(prompt_id, seed, swap):
    coin = random.Random(f"{seed}-{prompt_id}").random() < 0.5
    return coin != swap


def build_request(request_text, answer_a, answer_b):
    return (
        "<request>\n" + request_text + "\n</request>\n\n"
        "<answer_A>\n" + answer_a + "\n</answer_A>\n\n"
        "<answer_B>\n" + answer_b + "\n</answer_B>\n\n" + RUBRIC
    )


def map_back(judged, a_is_model):
    model_key, gold_key = ("A", "B") if a_is_model else ("B", "A")
    winner = {"tie": "tie", model_key: "model", gold_key: "gold"}[judged["better"]]
    return {"model": judged[model_key], "gold": judged[gold_key], "winner": winner, "reason": judged["reason"]}


def schema_text():
    return json.dumps(SCHEMA)
