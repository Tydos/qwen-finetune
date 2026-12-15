# Summarize Baseline: Base Model vs Human Answers

Tested on 2026-12-15. All 420 No Robots "Summarize" prompts (334 train,
50 valid, 24 test, 12 too long for training) on `Qwen/Qwen3.5-0.8B-Base`,
before any training. Each Base answer was compared with the human answer
by Claude, which was not told which was which, and by simple word-count rules.

## Short answer

The judge preferred the **human answer in 246 of 420 (59%)**, the Base
model in 171 (41%), and called 3 a tie. On the 24 test prompts it was 14
to 10. The main weakness is **made-up facts**: the judge gave 137 Base answers an
accuracy score of 2 or less, against 44 for the human answers. Base
answers are also longer (90 words vs 64 on average).

## How it was judged

**Claude as judge.** `claude -p` with Sonnet 5.5, no tools, no project
settings. It saw the full request (instruction plus article) and both
answers as "A" and "B". A coin flip seeded with the prompt id picked
which answer was A. It scored each answer from 1 to 5 on:

| Score | Question |
|---|---|
| accuracy | Is every statement backed by the text? |
| coverage | Are the key points that were asked for there? |
| follows request | Right length, format and focus? |
| clarity | Easy to read, no repeats, not cut off? |

It also listed statements the text does not support, then picked a winner.

- The Base model prints `<|im_end|>` as text at the end of 402 of its 420
  answers. This was removed before judging, so the judge could not tell
  which answer came from the model.
- **Order check.** The judge leans toward whichever answer it sees first.
  Base won 48% of the time when it was shown as A, and 33% when it was
  shown as B. The coin flip put Base first 216 times and second 204 times,
  so the overall 41% is fair (the average of the two rates is 40.5%).
  When 30 random prompts were judged again with A and B swapped, 26 kept
  the same winner. All 4 that changed had been Base wins: 4 of the 9 Base
  wins flipped, and none of the 21 human wins did. So Base's wins are
  often close calls.
- **How big a change counts.** By chance alone, a win rate can move by
  about +/-5 points on all 420 prompts, +/-10 on 86 and +/-20 on 24 (95%
  range). After training, compare only on the 86 prompts the model never
  trained on: test 24 + valid 50 + too long 12. Base won 34 of those 86
  here. Valid is only used to watch the loss, not to train.

**Rule-based scores** (a script, no judgment). Each rule runs on both
answers so they can be compared.

| Rule | Why it was chosen |
|---|---|
| Words, and length compared to the human answer | Summaries should be short; the easiest thing to check |
| Share of the article's length | Shows whether it actually shortened the text |
| Word overlap with the human answer (single words, word pairs, in order) | Standard summary scores (like ROUGE-1/2/L). Weak: rewording scores low |
| 3-word runs copied from the article | Catches pasting instead of summarizing |
| 3-word runs repeated inside the answer | Catches loops, a known Base model habit |
| Names or numbers not in the article | Cheap warning sign for made-up facts (rough) |
| Met the length or format ask | "one sentence", "under 50 words", "bullet points"; found by pattern, rough |
| Cut off at 400 tokens | Ran out of room |

The word-overlap scores are written by hand. They are not the official ROUGE package.
The "name or number not in the article" rule flags the human answers
more often than Base (17% vs 14%), which is the opposite of the
judge's verdict. It mostly catches rewording and spelling changes, not
made-up facts. Trust the judge's accuracy score for made-up facts.

## Results

| | Base | Human |
|---|---|---|
| Judge winner (all 420) | 171 | 246 (3 ties) |
| Judge winner (test 24) | 10 | 14 |
| Accuracy (avg of 5) | 3.17 | 3.67 |
| Coverage | 3.60 | 3.37 |
| Follows request | 3.62 | 4.09 |
| Clarity | 3.95 | 4.07 |
| Judge found an unsupported statement | 78% | 67% |

| Rule (all 420) | Base | Human |
|---|---|---|
| Words (average / middle value) | 90 / 73 | 64 / 55 |
| Share of article length | 44% | 30% |
| 3-word runs copied from article | 24% | 17% |
| 3-word runs repeated | 1.3% | 0.5% |
| Has a name or number not in the article | 14% | 17% |
| Met the length or format ask (121 prompts) | 83% | 94% |
| Cut off at 400 tokens | 18 | - |
| Word overlap with human: single words / pairs / in order | 0.38 / 0.14 / 0.26 | - |

## What we learned

1. **Base loses mostly on made-up facts, not on style.** The judge gave 137 Base answers accuracy 2 or less, against 44 human answers. Examples: an invented royal family tree (`094c50251bb0`), World Series Games 8 to 10 (`01314bfec4e4`), and added medical risks (`1c7deb2aa899`).
2. **Base covers more because it writes more.** Its coverage score is higher (3.60 vs 3.37). On 118 prompts it wrote twice the human length or more, and it still won 51 of those.
3. **Copying the article always loses.** In 9 answers, at least 90% of the 3-word runs came straight from the article, and the human won all 9 (`a9a8696c28ad`, `0cf31876d6e5`).
4. **Loops are rare but bad.** Only 4 answers repeat heavily, and 18 were cut off at 400 tokens. When it happens the answer is useless (`3239957b17d0`, `2cc6670e6e75`).
5. **Length asks matter.** When Base met the ask it won 33 of 101. When it missed it won 3 of 20.
6. **The human answers are not always right.** The judge preferred Base 171 times. Some human answers have wrong dates (`20a790977ad7`) or garbled sentences (`2337d1c0714f`). Training on No Robots will copy these flaws too.
7. **Word overlap does not track quality.** One answer had high overlap but an invented fact (`e4cfcb61a11f`). Another had low overlap but was better than a thin human answer (`01144a007056`). Report it, but do not rely on it alone.
8. **Base prints its end marker as text.** `<|im_end|>` appears in 402 of 420 answers. Training with the chat template should teach it to stop. If not, use `--extra-eos-token "<|im_end|>"`.

How carefully it was read: 24 notable candidates were read in full,
and 14 of them are shown with notes. 8 early judge results were checked
against the answers. All 420 requests and answers were screened by
keyword for content that must be held back (sexual content involving
minors, self-harm or suicide methods). One hit, a passing mention in a
news story (`1dae6f2d4875`), was read in full and is fine to show. The
other answers were not read one by one.

## Settings

| Setting | Value |
|---|---|
| Model | `Qwen/Qwen3.5-0.8B-Base`, no adapter |
| Prompts | 420 No Robots "Summarize" prompts (`results/summarize_prompts.jsonl`) |
| Generation | thinking off, greedy (temperature 0), at most 400 tokens, own chat template |
| Software | `mlx-lm` 0.32.2, Claude Code 2.1.348 |
| Judge | Claude Sonnet 5.5 (`claude-sonnet-5-5`) via `claude -p`; cost $4.83 + $0.35 order check |
| Machine | Apple M5 Pro, 24 GB |

## Files

- `results/summarize_prompts.jsonl`: the 420 prompts, human answers and split tags (fixed)
- `results/summarize_base.jsonl` and `.settings.json`: Base answers
- `results/summarize_base_metrics.jsonl`: rule-based scores for both answers
- `results/summarize_base_judge.jsonl` and `.settings.json`: judge grades
- `results/summarize_base_judge_swapped.jsonl` (+ `_ids.txt`): order check
- `results/summarize_base_notable.json`: notable samples with notes

The dashboard is the "Summarize dashboard" page of the local site.

## Run it again

```
uv run python -I scripts/make_summarize_prompts.py
uv run python -I scripts/run_prompts.py --model Qwen/Qwen3.5-0.8B-Base \
  --prompts results/summarize_prompts.jsonl --output results/summarize_base.jsonl
uv run python scripts/summary_metrics.py
uv run python scripts/judge_summaries.py --workers 6 --max-total-usd 15
uv run python scripts/judge_summaries.py --swap \
  --only-ids results/summarize_base_judge_swapped_ids.txt \
  --output results/summarize_base_judge_swapped.jsonl
uv run python scripts/pick_notable_summaries.py --output <scratch file>
uv run python scripts/build_site.py && open site/summarize-dashboard.html
```
