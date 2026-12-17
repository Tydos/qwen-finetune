# Turns chat rows into token lists, marks where the summary starts, and groups them into padded batches.
import json
import random
from pathlib import Path

import torch


def read_rows(file_path):
    rows = []
    with open(file_path, encoding="utf-8") as file:
        for line in file:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def to_example(row, tokenizer, max_seq_length):
    messages = row["messages"]
    tokens = tokenizer.apply_chat_template(
        messages, tokenize=True, enable_thinking=False, return_dict=False
    )
    prompt_tokens = tokenizer.apply_chat_template(
        messages[:-1], tokenize=True, add_generation_prompt=True, enable_thinking=False, return_dict=False
    )
    tokens = list(tokens)[:max_seq_length]
    answer_start = len(prompt_tokens)
    if answer_start >= len(tokens):
        raise SystemExit(f"An example has no summary tokens left after cutting to {max_seq_length} tokens")
    return {"tokens": tokens, "answer_start": answer_start}


def load_examples(data_folder, split, tokenizer, max_seq_length):
    rows = read_rows(Path(data_folder) / f"{split}.jsonl")
    return [to_example(row, tokenizer, max_seq_length) for row in rows]


def group_by_length(examples, batch_size, keep_leftover):
    order = sorted(range(len(examples)), key=lambda index: len(examples[index]["tokens"]))
    batches = []
    for start in range(0, len(order), batch_size):
        indexes = order[start : start + batch_size]
        if len(indexes) < batch_size and not keep_leftover:
            continue
        batches.append([examples[index] for index in indexes])
    return batches


def training_batches_forever(examples, batch_size, seed):
    # Same idea as mlx-lm: similar lengths share a batch, and batch order is shuffled each pass.
    batches = group_by_length(examples, batch_size, keep_leftover=False)
    order_random = random.Random(seed)
    while True:
        order = list(range(len(batches)))
        order_random.shuffle(order)
        for index in order:
            yield batches[index]


def check_batches(examples, batch_size):
    return group_by_length(examples, batch_size, keep_leftover=True)


def pad_batch(batch, pad_token_id, device):
    longest = max(len(example["tokens"]) for example in batch)
    tokens = torch.full((len(batch), longest), pad_token_id, dtype=torch.long)
    for row, example in enumerate(batch):
        tokens[row, : len(example["tokens"])] = torch.tensor(example["tokens"])
    answer_starts = torch.tensor([example["answer_start"] for example in batch])
    lengths = torch.tensor([len(example["tokens"]) for example in batch])
    return tokens.to(device), answer_starts.to(device), lengths.to(device)
