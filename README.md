# Qwen Fine-Tuning Experiments

Small, simple training tests on the Qwen3.5 models, on an Apple Silicon Mac,
using Apple's MLX tools (`mlx-lm`).

For the hardware details and the full plan, see
[docs/hardware-and-plan.md](docs/hardware-and-plan.md).
For a speed comparison of llama.cpp and MLX, see
[docs/latency.md](docs/latency.md).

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

- Example chats in `data/` to train on
- LoRA training (trains a small add-on file)
- Full fine-tuning (changes every weight)
- A script that compares answers before and after training

## Notes

- The GGUF files used by `llama-server` (the `lma` command) cannot be
  trained. Training uses the original model files from Hugging Face.
- When `lma` is running, it holds about 7 GB of memory. Stop it before
  training the bigger models.
