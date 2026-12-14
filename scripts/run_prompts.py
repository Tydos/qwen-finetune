# Runs a model (optionally with a trained adapter) on the saved test prompts and saves its answers and settings.
import argparse
import importlib.metadata
import json
from datetime import date
from pathlib import Path

from mlx_lm import load, stream_generate


def answer_one(model, tokenizer, messages, max_tokens):
    prompt = tokenizer.apply_chat_template(
        messages, add_generation_prompt=True, enable_thinking=False
    )
    text = ""
    for response in stream_generate(model, tokenizer, prompt, max_tokens=max_tokens):
        text += response.text
    return {
        "answer": text.strip(),
        "answer_tokens": response.generation_tokens,
        "finish_reason": response.finish_reason,
    }


def save_settings(args):
    settings = {
        "date": date.today().isoformat(),
        "model": args.model,
        "adapter_path": args.adapter_path,
        "prompts_file": args.prompts,
        "max_tokens": args.max_tokens,
        "thinking": "off",
        "sampling": "greedy (temperature 0)",
        "mlx-lm": importlib.metadata.version("mlx-lm"),
    }
    output = Path(args.output)
    settings_file = output.with_name(output.stem + ".settings.json")
    settings_file.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="Qwen/Qwen3.5-0.8B")
    parser.add_argument("--adapter-path", default=None)
    parser.add_argument("--prompts", default="results/baseline_prompts.jsonl")
    parser.add_argument("--output", required=True)
    parser.add_argument("--max-tokens", type=int, default=400)
    args = parser.parse_args()

    if Path(args.output).exists():
        raise SystemExit(f"{args.output} already exists; pick a new name so old results are kept.")

    model, tokenizer = load(args.model, adapter_path=args.adapter_path)
    with open(args.prompts, encoding="utf-8") as file:
        prompts = [json.loads(line) for line in file]

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    save_settings(args)
    with open(args.output, "w", encoding="utf-8") as file:
        for number, record in enumerate(prompts, start=1):
            result = answer_one(model, tokenizer, record["messages"], args.max_tokens)
            result["prompt_id"] = record["prompt_id"]
            result["category"] = record["category"]
            file.write(json.dumps(result, ensure_ascii=False) + "\n")
            print(f"{number}/{len(prompts)} {record['category']}: {result['answer_tokens']} tokens")
    print(f"Saved answers to {args.output}")


if __name__ == "__main__":
    main()
