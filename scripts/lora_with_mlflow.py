# Runs mlx-lm LoRA training with "mlflow" added as a --report-to choice, then saves the adapter to the MLflow run.
import sys
from pathlib import Path

import mlflow
import yaml
from mlx_lm import lora
from mlx_lm.tuner.callbacks import SUPPORT_CALLBACK

from mlflow_callback import MLflowCallback


def adapter_path_from_args(argv):
    config_path = argv[argv.index("-c") + 1]
    with open(config_path, encoding="utf-8") as file:
        return Path(yaml.safe_load(file)["adapter_path"])


def main():
    SUPPORT_CALLBACK["mlflow"] = MLflowCallback
    adapter_path = adapter_path_from_args(sys.argv)
    try:
        lora.main()
    except BaseException:
        if mlflow.active_run():
            mlflow.end_run(status="FAILED")
        raise
    if mlflow.active_run():
        mlflow.log_artifacts(str(adapter_path), artifact_path="adapter")
        mlflow.end_run(status="FINISHED")


if __name__ == "__main__":
    main()
