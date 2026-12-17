# Qwen Fine-Tuning Experiments

Small, simple training tests on the Qwen3.5 models, on an Apple Silicon Mac,
using Apple's MLX tools (`mlx-lm`).

| Doc | What it covers |
|---|---|
| [hardware-and-plan.md](docs/hardware-and-plan.md) | The Mac and the step-by-step plan |
| [latency.md](docs/latency.md) | Speed: llama.cpp vs MLX |
| [dataset.md](docs/dataset.md) | Training data (No Robots) and how to train on it |
| [base-vs-chat.md](docs/base-vs-chat.md) | Raw Base model vs Chat model |
| [baseline.md](docs/baseline.md) | Base and Chat model answers before training, next to human answers |
| [adversarial.md](docs/adversarial.md) | How the Base and Chat models handle harmful requests |
| [summarize-baseline.md](docs/summarize-baseline.md) | Base model on all 420 summarize prompts, judged by Claude and simple rules |
| [methods.md](docs/methods.md) | PyTorch summarization training, validation loss, and run settings |

All experiments in one place: **https://tydos.github.io/qwen-finetune/**
(rebuilt on every push to `main`).

To see every model answer, including the adversarial ones that are not
public, build the local website and open it in a browser:

```
uv run python scripts/build_site.py
open site/index.html
```

It reads the write-ups in `docs/` and the answers in `results/`. The
`site/` folder itself is not saved in git.

## What you need

- A Mac with Apple Silicon (this one: M5 Pro, 24 GB)
- `uv` (Python project tool), from `brew install uv`

## 1. Set up

From this folder:

```
uv sync
```

This installs Python 3.13 and `mlx-lm` into a local `.venv` folder.

You can either put `uv run` in front of each command (as shown below), or
turn on the project's Python once per terminal window:

```
source .venv/bin/activate
```

## 2. Run the 0.8B model

Ask one question:

```
uv run mlx_lm.generate --model Qwen/Qwen3.5-0.8B \
  --chat-template-config '{"enable_thinking": false}' \
  --prompt "What is the capital of France?" --max-tokens 200
```

The first run downloads the model (about 1.6 GB). Later runs start right
away.

`enable_thinking: false` stops the model from writing out its thinking
before it answers. Keep it on for every test so results can be compared.

Chat back and forth (this mode always shows the thinking):

```
uv run mlx_lm.chat --model Qwen/Qwen3.5-0.8B
```

## What to expect

| | 0.8B model |
|---|---|
| Memory used | about 1.6 GB |
| Speed | about 150 tokens per second |

## Coming next

- Make a small training slice from No Robots (start with "Summarize")
- LoRA training (trains a small add-on file)
- Full fine-tuning (changes every weight)
- Compare with the baseline (`scripts/run_prompts.py`)

## Notes

- The GGUF files used by `llama-server` (the `lma` command) cannot be
  trained. Training uses the original model files from Hugging Face.
- When `lma` is running, it holds about 7 GB of memory. Stop it before
  training the bigger models.
