# Summarization fine-tuning on the Mac

On December 16, 2026, we fine-tuned `Qwen/Qwen3.5-0.8B-Base` on No Robots summaries using PyTorch on an M5 Pro Mac with 24 GB of memory.

## Short answer

Training finished 200 updates in **9.4 minutes** and saved the adapter in both PyTorch and MLX formats. Validation loss fell from **1.731 to 1.502** at update 75, then rose to **1.587** by the end. The run measured how well the model predicted reference summaries. Summary quality on the 24 held-out test prompts remains unmeasured.

## How it was measured

The fixed No Robots split contains 334 training, 50 validation and 24 test examples. The trainer grouped four similarly sized chats per update, masked prompt tokens from the loss and turned thinking off. The 800 examples processed include repeated visits to training rows.

We measured average loss per reference-answer token on all 50 validation examples before training and every 25 updates. Lower loss means the model assigned more probability to the reference text. Generated summaries were not scored in this run. The [base-model evaluation](summarize-baseline.md) used generated answers and scored accuracy, coverage, instruction following and clarity.

## Results

| Updates | Training examples processed | Validation loss |
|---:|---:|---:|
| 0 | 0 | 1.731 |
| 25 | 100 | 1.517 |
| 50 | 200 | 1.515 |
| **75** | **300** | **1.502** |
| 100 | 400 | 1.509 |
| 125 | 500 | 1.526 |
| 150 | 600 | 1.530 |
| 175 | 700 | 1.545 |
| 200 | 800 | 1.587 |

| Training measure | Result |
|---|---:|
| Trainable adapter parameters | 5,411,328 |
| Final training loss, averaged over the last 10 updates | 1.035 |
| Mean reported throughput across 20 training windows | 171 answer tokens/s |
| Highest recorded GPU driver memory allocation | 19.6 GB |
| Total time | 9.4 minutes |

## What we learned

1. **Update 75 had the lowest measured validation loss.** It improved on the starting loss by 13.2%. At update 200 the improvement was 8.3%, and the continued rise in validation loss after update 75 is consistent with overfitting.
2. **PyTorch completed the full training schedule on this Mac.** The earlier batch-of-four MLX v1 attempt ran out of memory. The partial MLX v2 run averaged 17 reported tokens/s across four windows, roughly a tenth of the PyTorch rate. The trainers used different batching, scored different tokens, and used different Adam settings, limiting comparisons of speed and loss.

## Settings

| Setting | Value |
|---|---|
| Model | `Qwen/Qwen3.5-0.8B-Base` |
| Data | `HuggingFaceH4/no_robots`, Summarize, split seed 0 |
| Adapter | LoRA rank 8, scale 20, dropout 0, all layers eligible |
| Training | Adam at `1e-5`, 4 examples per update, seed 0, gradient checkpointing |
| Length | Split capped at 1,024 tokens per chat, trainer limit 2,048 tokens |
| Software | PyTorch 2.15.0, Transformers 5.27.1, PEFT 0.22.0 |
| Hardware | Apple M5 Pro GPU, 24 GB unified memory |

## Files

- `configs/summarize_lora_torch_v1.yaml` has the training config.
- `results/summarize_split.json` records the split and fixed prompt IDs.
- `results/summarize_lora_torch_v1.train_log.txt` and `results/summarize_lora_torch_v1.train_settings.json` record the run and its settings.
- The final MLX adapter is in `adapters/summarize_lora_torch_v1/` and the final PyTorch adapter is in its `torch/` subfolder. The update-75 PyTorch checkpoint is in `torch_checkpoints/0000075/`. These files are local, along with MLflow run `47c3c17ea6c94528b17d72cfa478a3a5`.

## Run it again

If the data is missing, download it and recreate the split from the repository root.

```sh
uv run python -I scripts/download_no_robots.py
uv run python -I scripts/make_summarize_split.py
```

Start the local MLflow server in a separate terminal.

```sh
uv run mlflow server --backend-store-uri sqlite:///mlflow/mlflow.db \
  --artifacts-destination ./mlflow/artifacts --host 127.0.0.1 --port 5001
```

In a fresh checkout, run the command below. To keep existing run outputs, use a fresh config filename and set a fresh `adapter_path` before rerunning.

```sh
uv run --project torch_lora python torch_lora/train.py \
  --config configs/summarize_lora_torch_v1.yaml
```
