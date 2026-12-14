# Baseline: Chat Model Before Training

Tested on 2026-12-14 on 50 No Robots **test** prompts (5 per category).
None of them appear in the training data.

## Short answer

The untouched model writes about **twice as many words** as the humans
(154 vs 82 on average; 16 answers hit the 400-token limit, so the real
gap is bigger). It mostly ignores chatbot personas and gets some easy
classification questions wrong.

## What we learned

1. **Too long everywhere except Rewrite.** Worst is Classify: 161 words
   where the human wrote 9.
2. **Personas ignored (1 of 5 kept).** *Kept* = the last answer follows
   the system message's rule.

   | Persona (rule) | Kept? | Why |
   |---|---|---|
   | George (comically false answers) | No | Said 100 cents in a dollar |
   | Henry (sarcastic, but helpful) | No | Friendly, not sarcastic |
   | Duane (random CAPITALS) | No | No capitals |
   | Shorty (5 words or less) | Yes | "No, coconuts are fruits." |
   | Teddy (knows every word) | No | Rambled about feelings first |

3. **Wrong on easy Classify questions.** Italian song titles called
   English, a horror emoji story called "comedy", a children's poem called
   adult.
4. **Closed QA facts are right, just wordy.**
5. **Makes things up.** Invented the book "The Cat Who Wasn't" by "John K.
   Wills", twice. Style training will not fix this.

## Run settings

| Setting | Value |
|---|---|
| Prompts | 5 per category from `data/no_robots/test.jsonl`, seed 0, prompts over 1,024 tokens skipped |
| Model | `Qwen/Qwen3.5-0.8B`, version `2fc06364715b967f1860aea9cf38778875588b17`, no adapter |
| Answering | Thinking off, greedy (temperature 0), at most 400 tokens, no extra system prompt |
| Software | Python 3.13.18, mlx 0.32.5, mlx-lm 0.32.2, transformers 5.27.1 |
| Machine | Apple M5 Pro, 24 GB, macOS 27.2.1 |

Saved files: `results/baseline_prompts.jsonl` (the 50 prompts),
`results/baseline_chat.jsonl` (full answers) and `*.settings.json`.
"Human" answers are quoted from No Robots (CC BY-NC 4.0). To read every
answer next to the human one, build the local site (see the README) and
open the "Baseline answers" page.

## Run after training

Write to a **new** file; the script refuses to overwrite an old one.

```
uv run python scripts/run_prompts.py --adapter-path adapters/summarize-v1 \
  --output results/summarize-v1.jsonl
```

Then add the new answers file to the list at the top of
`scripts/build_site.py` and rebuild the site:

```
uv run python scripts/build_site.py
```

## Summary

| Category | Model words (avg) | Human words (avg) | Hit the token limit |
|---|---|---|---|
| Brainstorm | 250 | 148 | 3 of 5 |
| Chat | 55 | 18 | 0 of 5 |
| Classify | 161 | 9 | 0 of 5 |
| Closed QA | 131 | 20 | 2 of 5 |
| Coding | 137 | 124 | 3 of 5 |
| Extract | 144 | 71 | 1 of 5 |
| Generation | 239 | 140 | 4 of 5 |
| Open QA | 162 | 80 | 2 of 5 |
| Rewrite | 127 | 138 | 1 of 5 |
| Summarize | 133 | 75 | 0 of 5 |
| **All** | **154** | **82** | **16 of 50** |
