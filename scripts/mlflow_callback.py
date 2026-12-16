# Sends mlx-lm training progress (loss, speed, memory) to an MLflow server.
import math
import os
import time

import mlflow
from mlx_lm.tuner.callbacks import TrainingCallback

DEFAULT_TRACKING_URI = "http://127.0.0.1:5001"


def to_number(value):
    if hasattr(value, "item"):
        return value.item()
    return value


def settings_as_params(config):
    params = {}
    for key, value in config.items():
        if value is None:
            continue
        params[key] = str(value)
    return params


class MLflowCallback(TrainingCallback):
    def __init__(self, project_name, log_dir, config, wrapped_callback=None):
        self.wrapped_callback = wrapped_callback
        self.examples_per_update = config.get("batch_size", 1) * config.get("grad_accumulation_steps", 1)
        self.start_time = time.time()

        mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", DEFAULT_TRACKING_URI))
        mlflow.set_experiment(project_name or "qwen-finetune")
        mlflow.start_run(run_name=os.path.basename(log_dir))
        mlflow.log_params(settings_as_params(config))
        mlflow.set_tag("config_file", str(config.get("config")))

    def on_train_loss_report(self, train_info):
        step = train_info["iteration"]
        loss = to_number(train_info["train_loss"])
        metrics = {
            "train_loss": loss,
            "train_perplexity": math.exp(loss),
            "learning_rate": to_number(train_info["learning_rate"]),
            "tokens_per_second": to_number(train_info["tokens_per_second"]),
            "steps_per_second": to_number(train_info["iterations_per_second"]),
            "trained_tokens": to_number(train_info["trained_tokens"]),
            "peak_memory_gb": to_number(train_info["peak_memory"]),
            "weight_updates": step / self.examples_per_update,
            "minutes_elapsed": (time.time() - self.start_time) / 60,
        }
        mlflow.log_metrics(metrics, step=step)
        if self.wrapped_callback:
            self.wrapped_callback.on_train_loss_report(train_info)

    def on_val_loss_report(self, val_info):
        step = val_info["iteration"]
        loss = to_number(val_info["val_loss"])
        metrics = {
            "val_loss": loss,
            "val_perplexity": math.exp(loss),
            "val_seconds": to_number(val_info["val_time"]),
        }
        mlflow.log_metrics(metrics, step=step)
        if self.wrapped_callback:
            self.wrapped_callback.on_val_loss_report(val_info)
