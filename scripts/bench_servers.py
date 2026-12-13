# Times llama-server (port 8080) and mlx_lm.server (port 8081) on the same prompts.
import json
import sys
import time
import urllib.request

SERVERS = {
    "llama.cpp (lma)": "http://127.0.0.1:8080/v1/chat/completions",
    "MLX": "http://127.0.0.1:8081/v1/chat/completions",
}

SHORT_QUESTIONS = [
    "Explain how a refrigerator keeps food cold, in about 150 words.",
    "Write a short story about a lighthouse keeper, about 150 words.",
    "List the pros and cons of electric cars, about 150 words.",
]

FILLER_PARAGRAPH = (
    "The city council met on a Tuesday to talk about the new park. "
    "Some people wanted more trees, others wanted a playground, and a few "
    "asked for a quiet place to read. The meeting ran long, and notes were "
    "taken on every idea so that nothing would be forgotten later. "
)


def long_prompt(target_words, tag):
    repeats = max(1, target_words // len(FILLER_PARAGRAPH.split()))
    body = f"Document {tag}.\n" + (FILLER_PARAGRAPH * repeats)
    return body + "\n\nIn two sentences, what was the meeting about?"


def ask(url, prompt, max_tokens):
    body = {
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.0,
        "stream": True,
        "stream_options": {"include_usage": True},
        "chat_template_kwargs": {"enable_thinking": False},
    }
    request = urllib.request.Request(
        url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
    )
    start = time.perf_counter()
    first_token_time = None
    last_token_time = None
    pieces = 0
    usage = None
    timings = None
    with urllib.request.urlopen(request) as response:
        for raw_line in response:
            line = raw_line.decode().strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            chunk = json.loads(data)
            if chunk.get("usage"):
                usage = chunk["usage"]
            if chunk.get("timings"):
                timings = chunk["timings"]
            choices = chunk.get("choices") or []
            if choices and choices[0].get("delta", {}).get("content"):
                now = time.perf_counter()
                if first_token_time is None:
                    first_token_time = now
                last_token_time = now
                pieces += 1
    end = time.perf_counter()
    completion_tokens = usage["completion_tokens"] if usage else pieces
    prompt_tokens = usage["prompt_tokens"] if usage else None
    first_wait = first_token_time - start
    writing_time = last_token_time - first_token_time
    speed = (completion_tokens - 1) / writing_time if writing_time > 0 else 0.0
    result = {
        "first_word_s": first_wait,
        "total_s": end - start,
        "out_tokens": completion_tokens,
        "prompt_tokens": prompt_tokens,
        "write_tok_s": speed,
    }
    if prompt_tokens:
        result["read_tok_s"] = prompt_tokens / first_wait
    if timings:
        result["server_read_tok_s"] = timings.get("prompt_per_second")
        result["server_write_tok_s"] = timings.get("predicted_per_second")
    return result


def run_short(name, url):
    ask(url, "Say hi.", 10)
    rows = []
    for round_number in range(2):
        for question in SHORT_QUESTIONS:
            rows.append(ask(url, question, 300))
    return rows


def run_long(name, url, target_words):
    ask(url, long_prompt(200, "warmup"), 20)
    rows = []
    for round_number in range(3):
        tag = f"{target_words}-{round_number}-{time.time()}"
        rows.append(ask(url, long_prompt(target_words, tag), 60))
    return rows


def run_reuse(name, url):
    prompt = long_prompt(6000, f"reuse-{time.time()}")
    first = ask(url, prompt, 30)
    second = ask(url, prompt, 30)
    return [first, second]


def average(rows, key):
    values = [row[key] for row in rows if row.get(key) is not None]
    return sum(values) / len(values) if values else None


if __name__ == "__main__":
    which = sys.argv[1]
    url = SERVERS[which]
    report = {"short": run_short(which, url)}
    for words in (1500, 6000, 18000):
        report[f"long_{words}"] = run_long(which, url, words)
    report["reuse"] = run_reuse(which, url)
    print(json.dumps({"server": which, "report": report}, indent=1))
    for section, rows in report.items():
        summary = {key: average(rows, key) for key in rows[0]}
        print(section, {k: round(v, 3) for k, v in summary.items() if v is not None}, file=sys.stderr)
