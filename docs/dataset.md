# Training Data: No Robots

`HuggingFaceH4/no_robots`: 10,000 chats written by people (9,500 train,
500 test). License CC BY-NC 4.0: fine for learning, not for selling.

Each row has `messages` (the chat we train on), `category`, `prompt` and
`prompt_id`. Most chats are one question and one answer.

| Category | Train rows | | Category | Train rows |
|---|---|---|---|---|
| Generation | 4,346 | | Summarize | 395 |
| Open QA | 1,182 | | Classify | 334 |
| Brainstorm | 1,060 | | Coding | 334 |
| Chat | 796 | | Closed QA | 245 |
| Rewrite | 625 | | Extract | 183 |

## Download

```
uv run python scripts/download_no_robots.py
```

Saves `data/no_robots/train.jsonl` and `test.jsonl` (left out of git).
Checked: row counts, category counts and text lengths match Hugging Face.

## Train on a slice

Put about 300 examples in `train.jsonl` and 50 in `valid.jsonl` in their
own folder (for example `data/summarize/`). Then:

```
# score before training (empty adapter path = no add-on)
uv run mlx_lm.lora --model Qwen/Qwen3.5-0.8B --data data/summarize \
  --test --adapter-path "" --mask-prompt

# train
uv run mlx_lm.lora --model Qwen/Qwen3.5-0.8B --train \
  --data data/summarize --mask-prompt \
  --iters 200 --batch-size 4 --steps-per-eval 25 \
  --adapter-path adapters/summarize-v1
```

Set `--iters` yourself: the default (1,000) is too many for 300 examples.

## Summarize split (ready to train)

```
uv run python -I scripts/make_summarize_split.py
```

Makes `data/summarize/` with one chat per line (`{"messages": [...]}`):

| File | Rows | Comes from |
|---|---|---|
| `train.jsonl` | 334 | No Robots train, Summarize, shuffled (seed 0) |
| `valid.jsonl` | 50 | No Robots train, Summarize, shuffled (seed 0) |
| `test.jsonl` | 24 | No Robots test, Summarize |

- Chats over 1,024 tokens (question plus answer) were dropped: 11 from
  train, 1 from test.
- The 5 Summarize prompts in `baseline_prompts.jsonl` are all in test, so
  they are never trained on.
- The list of ids in each file is kept in `results/summarize_split.json`,
  since `data/` is not in git.

## Watch out for

- **Only the last reply is trained** with `--mask-prompt`. 795 of 796
  "Chat" rows have several replies, so split them into one example per
  reply, or start with "Summarize" (all single replies).
- **No `valid.jsonl`** means training only warns, and you cannot see
  memorizing.
- **Long prompts**: Summarize has 384 of 395 rows under 1,024 tokens. Drop
  the rest or set `--max-seq-length`.
- **Thinking** needs no changes: Qwen's template adds an empty thinking
  box to every answer, matching thinking-off at test time.
- One quirk: two different "Chat" rows share an ID. Harmless.
