# Converts a PEFT LoRA adapter folder into mlx-lm's adapter format, so run_prompts.py can use it.
import argparse
import json
from pathlib import Path

from safetensors.torch import load_file, save_file

PEFT_PREFIX = "base_model.model.model.layers."
MLX_PREFIX = "language_model.model.layers."


def mlx_name(peft_name):
    if not peft_name.startswith(PEFT_PREFIX):
        raise SystemExit(f"Unexpected adapter weight name: {peft_name}")
    name = MLX_PREFIX + peft_name[len(PEFT_PREFIX) :]
    if name.endswith(".lora_A.weight"):
        return name[: -len(".lora_A.weight")] + ".lora_a"
    if name.endswith(".lora_B.weight"):
        return name[: -len(".lora_B.weight")] + ".lora_b"
    raise SystemExit(f"Unexpected adapter weight name: {peft_name}")


def convert_weights(peft_weights):
    # PEFT stores A as (rank, in) and B as (out, rank); mlx-lm stores lora_a as (in, rank) and lora_b as (rank, out).
    mlx_weights = {}
    for peft_name, weight in peft_weights.items():
        mlx_weights[mlx_name(peft_name)] = weight.float().T.contiguous()
    return mlx_weights


def mlx_adapter_config(peft_config, model_name):
    rank = peft_config["r"]
    return {
        "fine_tune_type": "lora",
        "model": model_name,
        "num_layers": -1,
        "lora_parameters": {
            "rank": rank,
            "scale": peft_config["lora_alpha"] / rank,
            "dropout": peft_config["lora_dropout"],
        },
        "converted_from": "PEFT adapter trained with torch_lora/train.py",
    }


def convert(peft_folder, output_folder):
    peft_folder = Path(peft_folder)
    output_folder = Path(output_folder)
    peft_config = json.loads((peft_folder / "adapter_config.json").read_text(encoding="utf-8"))
    peft_weights = load_file(str(peft_folder / "adapter_model.safetensors"))

    output_folder.mkdir(parents=True, exist_ok=True)
    save_file(convert_weights(peft_weights), str(output_folder / "adapters.safetensors"))
    config = mlx_adapter_config(peft_config, peft_config["base_model_name_or_path"])
    (output_folder / "adapter_config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    return len(peft_weights)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--peft-folder", required=True)
    parser.add_argument("--output-folder", required=True)
    args = parser.parse_args()
    count = convert(args.peft_folder, args.output_folder)
    print(f"Converted {count} adapter weights into {args.output_folder}")


if __name__ == "__main__":
    main()
