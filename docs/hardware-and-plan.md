# Hardware and Plan

## The computer

| Part | What we have |
|---|---|
| Chip | Apple M5 Pro, 15 cores |
| Memory | 24 GB, shared by the CPU and the graphics chip |
| Free disk | about 584 GB |
| System | macOS 27.2 |
| Python for this project | 3.13 (managed by `uv`) |
| Training tool | `mlx-lm` 0.32.2 (Apple's MLX), runs on the graphics chip |

## Models already on the machine

These live in `~/Codes/llama.cpp/models/` and are used by `llama-server`
(the `lma` command starts the 9B one).

| Model | File size | Notes |
|---|---|---|
| Qwen3.5-0.8B (Q8_0) | 0.8 GB | Smallest. Best for quick tests. |
| Qwen3.5-4B (Q4_K_M, UD-Q4_K_XL) | 2.7-2.9 GB | Middle size. |
| Qwen3.5-9B (Q4_K_M) + image add-on | 5.7 GB + 0.9 GB | What `lma` runs. |

## The main problem

The files above are GGUF files. They are packed for running the model fast,
not for training. You cannot train them directly.

So for training we download the original model weights from Hugging Face
(for example `Qwen/Qwen3.5-0.8B`). We train those, and can turn the result
back into a GGUF file later so `llama-server` can run it.

```
Hugging Face weights --> train with mlx-lm --> small "adapter" file
                                            --> merge into model
                                            --> (later) convert to GGUF --> llama-server
```

## Two kinds of training we will try

1. **LoRA**: the model stays frozen. We train a small add-on (a few MB)
   that nudges its answers. Fast, light on memory.
2. **Full fine-tuning (SFT on all weights)**: every weight in the model
   changes. Slower and needs much more memory.

Both use the same example data: chat conversations, one per line, in
`data/train.jsonl` and `data/valid.jsonl`. We train only on the assistant's
replies, not on the questions (the `--mask-prompt` option).

## What fits in 24 GB (rough guide)

| Model | LoRA | Full fine-tuning |
|---|---|---|
| 0.8B | Yes, easily | Yes |
| 4B | Yes | Tight, probably not |
| 9B | Only with the 4-bit version (QLoRA) | No |

## Plan, step by step

1. Set up the project. **Done**: git repo, Python 3.13, `mlx-lm` installed.
2. Check that `mlx-lm` can load and run Qwen3.5-0.8B. **Done**: it runs at
   about 150 tokens per second using 1.6 GB of memory.
3. Write a small made-up dataset (50-100 chats) with a clear style, so it
   is easy to see whether training worked.
4. Run LoRA on 0.8B (100-200 steps).
5. Run full fine-tuning on 0.8B with the same data.
6. Compare: same questions to the original model, the LoRA model, and the
   fully trained model.
7. Later: try 4B and 9B with LoRA, and convert a trained model to GGUF for
   `llama-server`.

## Things to watch

- When `lma` is running, `llama-server` holds about 7 GB of memory. Stop it
  before training bigger models.
- By default the model writes a "Thinking Process" before answering. The
  training data must match the format we want (thinking on or off), or the
  results will look odd.
- Turning a trained model back into GGUF needs the llama.cpp conversion
  scripts. The Homebrew install does not include them, so that step needs
  a copy of the llama.cpp source code.
