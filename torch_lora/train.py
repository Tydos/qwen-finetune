# Trains a LoRA adapter with PyTorch on the Mac GPU from a configs/*.yaml file, then converts it for mlx-lm.
import argparse
import time

import torch

from config import read_config
from examples import check_batches, load_examples, training_batches_forever
from lora_model import count_trainable, load_model_with_lora, pick_device
from mlflow_report import MLflowReporter
from run_files import TrainLog, refuse_overwrite, run_paths, save_settings
from summary_loss import batch_loss, check_loss
from to_mlx import convert


def memory_gb():
    return torch.mps.driver_allocated_memory() / 1e9


class Progress:
    # Running totals between two progress reports.
    def __init__(self):
        self.start_time = time.time()
        self.trained_tokens = 0
        self.most_memory_gb = 0.0
        self.reset_window()

    def reset_window(self):
        self.window_start = time.time()
        self.window_loss = 0.0
        self.window_batches = 0
        self.window_tokens = 0

    def add_batch(self, loss, tokens):
        self.window_loss += loss
        self.window_batches += 1
        self.window_tokens += tokens
        self.most_memory_gb = max(self.most_memory_gb, memory_gb())

    def report_row(self, weight_updates, learning_rate):
        self.trained_tokens += self.window_tokens
        seconds = time.time() - self.window_start
        return {
            "train_loss": self.window_loss / self.window_batches,
            "learning_rate": learning_rate,
            "tokens_per_second": self.window_tokens / seconds,
            "trained_tokens": self.trained_tokens,
            "memory_gb": self.most_memory_gb,
            "weight_updates": weight_updates,
            "minutes_elapsed": (time.time() - self.start_time) / 60,
        }


def run_check(model, batches, pad_token_id, device, iteration, examples_seen, log, reporter):
    start = time.time()
    loss = check_loss(model, batches, pad_token_id, device)
    torch.mps.empty_cache()
    seconds = time.time() - start
    log.write(f"iter {iteration:4d}  examples {examples_seen:5d}  check loss {loss:.3f}  ({seconds:.1f}s)")
    if reporter:
        reporter.report_check(examples_seen, loss, seconds)


def train(config, paths, log, reporter):
    device = pick_device()
    model, tokenizer = load_model_with_lora(config, device)
    pad_token_id = tokenizer.pad_token_id
    trainable_count = count_trainable(model)
    log.write(f"Trainable parameters: {trainable_count:,} (mlx-lm had 5,411,328)")

    train_examples = load_examples(config["data"], "train", tokenizer, config["max_seq_length"])
    valid_examples = load_examples(config["data"], "valid", tokenizer, config["max_seq_length"])
    log.write(f"{len(train_examples)} training examples, {len(valid_examples)} check examples")
    valid_batches = check_batches(valid_examples, config["batch_size"])
    batches = training_batches_forever(train_examples, config["batch_size"], config["seed"])

    trainable = [parameter for parameter in model.parameters() if parameter.requires_grad]
    optimizer = torch.optim.Adam(trainable, lr=config["learning_rate"])
    accumulation = config["grad_accumulation_steps"]
    batch_size = config["batch_size"]
    iterations = config["iters"]
    progress = Progress()
    weight_updates = 0
    model.train()

    run_check(model, valid_batches, pad_token_id, device, 0, 0, log, reporter)
    progress.reset_window()

    for iteration in range(1, iterations + 1):
        loss, tokens = batch_loss(model, next(batches), pad_token_id, device)
        (loss / accumulation).backward()
        if iteration % accumulation == 0:
            optimizer.step()
            optimizer.zero_grad()
            weight_updates += 1
        progress.add_batch(loss.item(), tokens)

        examples_seen = iteration * batch_size
        if iteration % config["steps_per_report"] == 0 or iteration == iterations:
            row = progress.report_row(weight_updates, config["learning_rate"])
            log.write(
                f"iter {iteration:4d}  examples {examples_seen:5d}  updates {weight_updates:4d}  "
                f"train loss {row['train_loss']:.3f}  {row['tokens_per_second']:.0f} tok/s  "
                f"memory {row['memory_gb']:.1f} GB  {row['minutes_elapsed']:.1f} min"
            )
            if reporter:
                reporter.report_train(examples_seen, row)
            progress.reset_window()

        if iteration % config["steps_per_eval"] == 0 or iteration == iterations:
            run_check(model, valid_batches, pad_token_id, device, iteration, examples_seen, log, reporter)
            progress.reset_window()

        if iteration % config["save_every"] == 0 and iteration != iterations:
            model.save_pretrained(paths["adapter_folder"] / "torch_checkpoints" / f"{iteration:07d}")

    model.save_pretrained(paths["torch_adapter_folder"])
    convert(paths["torch_adapter_folder"], paths["adapter_folder"])
    log.write(f"Done in {(time.time() - progress.start_time) / 60:.1f} minutes")
    return trainable_count


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--results-dir", default="results")
    args = parser.parse_args()

    config = read_config(args.config)
    paths = run_paths(args.config, config, args.results_dir)
    refuse_overwrite(paths)
    save_settings(config, args.config, paths["settings_file"], trainable_count=None)

    log = TrainLog(paths["log_file"])
    reporter = MLflowReporter(config, paths["name"]) if config["report_to"] == "mlflow" else None
    try:
        trainable_count = train(config, paths, log, reporter)
    except BaseException:
        if reporter:
            reporter.fail()
        raise
    finally:
        log.close()

    save_settings(config, args.config, paths["settings_file"], trainable_count)
    if reporter:
        reporter.finish(paths["adapter_folder"])
    print(f"Saved the mlx-lm adapter to {paths['adapter_folder']} and the PyTorch adapter to {paths['torch_adapter_folder']}")


if __name__ == "__main__":
    main()
