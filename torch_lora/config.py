# Reads a training config YAML (same format as the mlx-lm configs) and stops if a needed setting is missing.
import yaml

REQUIRED_KEYS = [
    "model",
    "data",
    "adapter_path",
    "lora_parameters",
    "iters",
    "batch_size",
    "learning_rate",
    "max_seq_length",
    "seed",
    "steps_per_report",
    "steps_per_eval",
    "save_every",
]

DEFAULTS = {
    "grad_accumulation_steps": 1,
    "grad_checkpoint": False,
    "optimizer": "adam",
    "report_to": None,
}

# Settings mlx-lm accepts that this trainer only supports with one value.
FIXED_VALUES = {
    "fine_tune_type": "lora",
    "mask_prompt": True,
    "num_layers": -1,
    "optimizer": "adam",
}


def read_config(config_path):
    with open(config_path, encoding="utf-8") as file:
        config = yaml.safe_load(file)

    missing = [key for key in REQUIRED_KEYS if key not in config]
    if missing:
        raise SystemExit(f"{config_path} is missing these settings: {', '.join(missing)}")

    for key, value in DEFAULTS.items():
        config.setdefault(key, value)

    for key, value in FIXED_VALUES.items():
        if key in config and config[key] != value:
            raise SystemExit(f"{config_path}: {key} must be {value!r} for the PyTorch trainer")

    return config
