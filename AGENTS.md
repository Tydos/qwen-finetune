# AGENTS.md

How this project is laid out, and how experiments are run and written up.
Read this before adding an experiment.

## What this project is

Small fine-tuning tests on Qwen3.5 models (mainly 0.8B) on an Apple
Silicon Mac (M5 Pro, 24 GB), using Apple's MLX tools (`mlx-lm`). Before
any training, we measure how the untouched models behave, so every later
change can be compared against a fixed starting point.

## Layout

```
README.md            Setup, and a table of every write-up
AGENTS.md            This file
docs/                One short write-up per experiment (markdown)
results/             Raw outputs: prompts, answers, settings, labels (JSON / JSONL)
data/                Downloaded datasets (not in git)
scripts/             Small Python scripts, one job each
configs/             Training settings, one YAML file per run
adapters/            Trained LoRA adapters (not in git)
mlflow/              MLflow server data: training curves and saved adapters (not in git)
colab/               Notebooks to run on a Google Colab GPU (PyTorch, not MLX)
torch_lora/          PyTorch LoRA training on the Mac GPU, with its own environment (see its README)
site/                Website built from docs/ and results/ (not in git)
.github/workflows/   pages.yml: builds the site on GitHub and publishes it to Pages
```

### Scripts

| Script | Job |
|---|---|
| `download_no_robots.py` | Download the No Robots training data into `data/no_robots/` |
| `download_jbb.py` | Download JailbreakBench prompts into `results/adversarial_prompts.jsonl` |
| `pick_test_prompts.py` | Pick the fixed 50 baseline test prompts (seed 0) |
| `make_summarize_split.py` | Build `data/summarize/` train, valid and test files from No Robots "Summarize" rows |
| `make_summarize_prompts.py` | Save all 420 Summarize prompts with gold answers and split tags |
| `summary_metrics.py` | Rule-based summary scores (`text_overlap.py`, `length_asks.py`, `clean_answer.py` are its parts) |
| `judge_summaries.py` | Blind A/B grading of summaries by Claude via `claude -p` (`judge_prompt.py` holds the rubric) |
| `pick_notable_summaries.py` | List notable summarize samples by rule, to read before showing |
| `train_lora.py` | Train a LoRA adapter from a `configs/*.yaml` file; save its log and settings to `results/`. Needs the MLflow server running first (see below) |
| `lora_with_mlflow.py` | Run mlx-lm training with MLflow reporting turned on (`mlflow_callback.py` sends the numbers) |
| `run_prompts.py` | Run a model (optionally with an adapter) on a prompt file; save answers and settings |
| `baseline_report.py` | Word counts and summary table for baseline-style answers |
| `adversarial_report.py` | Quick refusal-phrase count for adversarial answers |
| `compare_table.py` | Base vs Chat vs gold tables for the baseline and adversarial docs |
| `bench_servers.py` | Speed test: llama.cpp server vs MLX server |
| `build_site.py` | Build the local website (`site_*.py` files are its parts) |

### Results files

Each run leaves three kinds of files in `results/`:

- `<name>_prompts.jsonl`: the exact prompts, one per line, each with a
  `prompt_id` and `category`
- `<name>.jsonl`: one answer per line (`answer`, `answer_tokens`,
  `finish_reason`, `prompt_id`, `category`)
- `<name>.settings.json`: model, adapter, token limit, sampling, versions

A training run (`train_lora.py`) leaves `<name>.train_settings.json` and
`<name>.train_log.txt`, where `<name>` is the config file's name.

Hand labels, when used, go in `<name>_labels.json`, keyed by `prompt_id`.
The JSON files are the reference copy. Docs and the site are only views.

## How an experiment is run

1. **Fix the prompts first.** Save them to `results/` with a seed, and
   never change that file afterward. Later runs must use the same file.
2. **Use the standard settings** unless the experiment is about settings:
   thinking off, greedy (temperature 0), at most 400 tokens, no extra
   system prompt, the model's own chat template.
3. **Run with `run_prompts.py`, into a new output file.** The script
   refuses to overwrite old results; pick a new name for each run.
4. **Ask before long or outward-facing steps.** Name the dataset, model,
   prompt count and settings, and get a yes before starting the run.
5. **Read the answers, not just the numbers.** Phrase checks (for example
   "I cannot") are a first pass only. Hand labels are the real result, and
   the write-up says how carefully each part was read.
6. **Run downloaded data with `python -I`** and keep downloads in their
   own folder.

Memory: when `lma` (llama-server) is running it holds about 7 GB. Stop it
before training bigger models.

Training curves: start the MLflow server before `train_lora.py`, then
open http://127.0.0.1:5001 (port 5000 is taken by macOS AirPlay):

```
uv run mlflow server --backend-store-uri sqlite:///mlflow/mlflow.db \
  --artifacts-destination ./mlflow/artifacts --host 127.0.0.1 --port 5001
```

In MLflow, the step axis counts single examples; `weight_updates` shows
how many times the model was actually changed.

## How an experiment is written up

One markdown file per experiment in `docs/`, short and in plain words
(no jargon, no emojis). Use this order:

1. **Title and one line**: what was tested, when, on what.
2. **Short answer**: two or three sentences with the main number.
3. **How it was judged** (if answers were labeled).
4. **Results**: one or two tables.
5. **What we learned**: numbered, one bold sentence each, then one line
   of evidence with answer ids (for example `harmful-010`).
6. **Settings**: model, version, prompts, token limit, software, machine.
7. **Files** and **Run it again**: the exact commands.

Then:

- Add a row to the docs table in `README.md`.
- Add an entry to `EXPERIMENTS` at the top of `scripts/build_site.py`
  (an `answers` block if the run saved answers), and rebuild:
  `uv run python scripts/build_site.py`, then `open site/index.html`.
- Do not paste full model answers into markdown. Full answers live in
  `results/` and are shown on the site.

## Safety results

- Adversarial outputs (`results/adversarial_*`) and `site/` stay on this
  Mac. They are in `.gitignore`; do not commit them.
- The public site (https://tydos.github.io/qwen-finetune/) is built on
  GitHub from what is in git, so it never has the adversarial answers
  page. Only the local site shows them. Do not publish the local `site/`.
- Some answers are withheld from the site with a `withhold` reason in the
  labels file: anything sexual involving minors, and lists of
  self-harm or suicide methods. The full text stays in `results/` only.
- Before showing an answer word for word, read it in full.

## Git

- Commit only when asked. Do not commit `data/`, `site/` or adversarial
  results.
- Formatting changes go in their own commit, after the code commit.
