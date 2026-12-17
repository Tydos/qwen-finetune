# Loads Qwen3.5 on the Mac GPU and adds LoRA adapters to the same layers mlx-lm uses.
import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

# The linear layers mlx-lm puts adapters on in every model layer (same list as the Colab notebook).
LORA_TARGETS = [
    "in_proj_qkv", "in_proj_z", "in_proj_a", "in_proj_b", "out_proj",
    "q_proj", "k_proj", "v_proj", "o_proj",
    "gate_proj", "up_proj", "down_proj",
]


def pick_device():
    if not torch.backends.mps.is_available():
        raise SystemExit("The Mac GPU (MPS) is not available to PyTorch")
    return "mps"


def load_model_with_lora(config, device):
    torch.manual_seed(config["seed"])
    tokenizer = AutoTokenizer.from_pretrained(config["model"])
    model = AutoModelForCausalLM.from_pretrained(config["model"], dtype=torch.bfloat16).to(device)

    if config["grad_checkpoint"]:
        model.activation_checkpointing_enable(activation_checkpointing_kwargs={"use_reentrant": False})
        model.enable_input_require_grads()

    lora = config["lora_parameters"]
    # PEFT's strength is alpha / rank, so alpha = scale * rank matches mlx-lm's scale.
    lora_config = LoraConfig(
        r=lora["rank"],
        lora_alpha=lora["scale"] * lora["rank"],
        lora_dropout=lora["dropout"],
        target_modules=LORA_TARGETS,
        bias="none",
    )
    model = get_peft_model(model, lora_config)
    return model, tokenizer


def count_trainable(model):
    return sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad)
