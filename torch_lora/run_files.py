# Where a run's files go, the refuse-to-overwrite check, and saving the settings and the log.
import importlib.metadata
import json
from datetime import date
from pathlib import Path

import torch

DIFFERENCES_FROM_MLX = [
    "prompts end with thinking off, as in run_prompts.py; mlx-lm scored the closing think tokens as part of the summary",
    "torch Adam with bias correction; mlx-lm Adam has none",
    "different example order and adapter starting values",
    "each update is one batch of 4 similar-length examples, as in v1; v2 mixed 4 single examples of any length",
]


def run_paths(config_path, config, results_dir):
    name = Path(config_path).stem
    adapter_folder = Path(config["adapter_path"])
    return {
        "name": name,
        "adapter_folder": adapter_folder,
        "torch_adapter_folder": adapter_folder / "torch",
        "log_file": Path(results_dir) / f"{name}.train_log.txt",
        "settings_file": Path(results_dir) / f"{name}.train_settings.json",
    }


def refuse_overwrite(paths):
    for key in ["adapter_folder", "log_file", "settings_file"]:
        if paths[key].exists():
            raise SystemExit(f"{paths[key]} already exists; pick a new config name so old runs are kept.")


def save_settings(config, config_path, settings_file, trainable_count):
    settings = {
        "date": date.today().isoformat(),
        "config_file": str(config_path),
        "config": config,
        "trainer": "pytorch on the Mac GPU (mps)",
        "trainable_parameters": trainable_count,
        "torch": torch.__version__,
        "transformers": importlib.metadata.version("transformers"),
        "peft": importlib.metadata.version("peft"),
        "differences_from_mlx": DIFFERENCES_FROM_MLX,
    }
    settings_file.parent.mkdir(parents=True, exist_ok=True)
    settings_file.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")


class TrainLog:
    def __init__(self, log_file):
        self.file = open(log_file, "w", encoding="utf-8")

    def write(self, line):
        print(line, flush=True)
        self.file.write(line + "\n")
        self.file.flush()

    def close(self):
        self.file.close()
