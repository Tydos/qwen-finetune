# Trains a LoRA adapter with mlx-lm from a config file and saves the training log and settings to results/.
import argparse
import importlib.metadata
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import yaml


def read_config(config_path):
    with open(config_path, encoding="utf-8") as file:
        return yaml.safe_load(file)


def save_settings(config, config_path, settings_file):
    settings = {
        "date": date.today().isoformat(),
        "config_file": str(config_path),
        "config": config,
        "mlx-lm": importlib.metadata.version("mlx-lm"),
    }
    settings_file.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")


def run_training(config_path, log_file):
    runner = Path(__file__).parent / "lora_with_mlflow.py"
    command = [sys.executable, "-u", str(runner), "-c", str(config_path), "--report-to", "mlflow", "--project-name", "qwen-finetune"]
    with open(log_file, "w", encoding="utf-8") as log:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in process.stdout:
            print(line, end="")
            log.write(line)
        return process.wait()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    args = parser.parse_args()

    config_path = Path(args.config)
    config = read_config(config_path)
    name = config_path.stem
    adapter_path = Path(config["adapter_path"])
    log_file = Path("results") / f"{name}.train_log.txt"
    settings_file = Path("results") / f"{name}.train_settings.json"

    if adapter_path.exists() or log_file.exists() or settings_file.exists():
        raise SystemExit(f"Results for {name} already exist; pick a new config name so old runs are kept.")

    save_settings(config, config_path, settings_file)
    exit_code = run_training(config_path, log_file)
    if exit_code != 0:
        raise SystemExit(f"Training failed (exit code {exit_code}); see {log_file}")
    print(f"Saved adapter to {adapter_path}, log to {log_file}")


if __name__ == "__main__":
    main()
