# PyTorch LoRA training on the Mac

Trains the same LoRA adapter as the mlx-lm runs, but with PyTorch on the Mac GPU.
mlx-lm trains Qwen3.5's 18 linear-attention layers one token at a time, which is
slow and uses a lot of memory. PyTorch handles them 64 tokens at a time. On the real
summarize data it averaged 171 answer tokens per second across the reported
windows, compared with 17 for the partial mlx-lm v2 run. The full 200-update
PyTorch run took 9.4 minutes. See the [run write-up](../docs/methods.md).

It has its own environment (`torch_lora/pyproject.toml`), so the main MLX
environment is not changed.

## Run it

Stop `lma` (llama-server) first. The full run recorded up to 19.6 GB of GPU
driver memory. Start the MLflow server (see `AGENTS.md`), then run the trainer
from the project folder.

```
uv run --project torch_lora python torch_lora/train.py --config configs/summarize_lora_torch_v1.yaml
```

It reads the same kind of config file as `scripts/train_lora.py` and leaves:

- `results/<name>.train_log.txt` and `results/<name>.train_settings.json`
- `adapters/<name>/torch/`: the adapter in PyTorch (PEFT) form
- `adapters/<name>/adapters.safetensors`: the same adapter in mlx-lm form, ready for
  `scripts/run_prompts.py --adapter-path adapters/<name>`
- `adapters/<name>/torch_checkpoints/`: saves along the way

Like `train_lora.py`, it refuses to overwrite an earlier run.

To convert a saved checkpoint for mlx-lm:

```
uv run --project torch_lora python torch_lora/to_mlx.py --peft-folder <folder> --output-folder <folder>
```

## Files

| File | Job |
|---|---|
| `train.py` | The training loop: checks, progress reports, saves, conversion at the end |
| `config.py` | Reads the config file and stops if a setting is missing |
| `examples.py` | Turns chat rows into tokens, marks where the summary starts, makes batches |
| `lora_model.py` | Loads the model on the Mac GPU and adds LoRA to the same layers as mlx-lm |
| `summary_loss.py` | Loss on the summary tokens only |
| `mlflow_report.py` | Sends progress to MLflow with the same names as the mlx-lm runs |
| `run_files.py` | Output paths, the no-overwrite check, settings and log files |
| `to_mlx.py` | Converts the PyTorch adapter into mlx-lm form |

## Differences from the mlx-lm runs

1. Prompts end with thinking switched off, the same as `run_prompts.py`. mlx-lm's
   training also scored two extra "close the think block" tokens, so its loss numbers
   start higher (about 2.1 against 1.7 here) and are not directly comparable.
2. PyTorch's Adam uses bias correction; mlx-lm's does not.
3. Examples come in a different order and the adapters start from different random values.
4. Each weight update uses one batch of 4 examples of similar length, as mlx-lm did in v1.
   v2 instead mixed 4 single examples of any length into each update.

## Checked so far

- Same 5,411,328 trainable numbers as mlx-lm.
- On 3 real examples, PyTorch's loss matches MLX's within 0.4% (base model).
- A converted adapter filled with random values gives the same loss in mlx-lm and
  PyTorch within 0.3%, so the names, shapes and strength carry over correctly.
- With `grad_checkpoint: true`, reported GPU driver memory started near 9 GB and
  reached 19.6 GB in the full run. In an earlier trial with checkpointing off,
  long batches pushed memory past 24 GB and training slowed substantially.
