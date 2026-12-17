# Sends PyTorch training progress to the MLflow server, with the same names as scripts/mlflow_callback.py.
import math
import os

import mlflow

DEFAULT_TRACKING_URI = "http://127.0.0.1:5001"


class MLflowReporter:
    def __init__(self, config, run_name):
        mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", DEFAULT_TRACKING_URI))
        mlflow.set_experiment("qwen-finetune")
        mlflow.start_run(run_name=run_name)
        params = {key: str(value) for key, value in config.items() if value is not None}
        mlflow.log_params(params)
        mlflow.set_tag("trainer", "pytorch-mps")

    def report_train(self, step, row):
        metrics = {
            "train_loss": row["train_loss"],
            "train_perplexity": math.exp(row["train_loss"]),
            "learning_rate": row["learning_rate"],
            "tokens_per_second": row["tokens_per_second"],
            "trained_tokens": row["trained_tokens"],
            "memory_gb": row["memory_gb"],
            "weight_updates": row["weight_updates"],
            "minutes_elapsed": row["minutes_elapsed"],
        }
        mlflow.log_metrics(metrics, step=step)

    def report_check(self, step, loss, seconds):
        metrics = {"val_loss": loss, "val_perplexity": math.exp(loss), "val_seconds": seconds}
        mlflow.log_metrics(metrics, step=step)

    def finish(self, adapter_folder):
        mlflow.log_artifacts(str(adapter_folder), artifact_path="adapter")
        mlflow.end_run(status="FINISHED")

    def fail(self):
        mlflow.end_run(status="FAILED")
