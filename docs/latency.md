# Speed Test: llama.cpp vs MLX

Tested on 2026-12-13, on an Apple M5 Pro with 24 GB of memory.

## Short answer

For the same 0.8B model shrunk to the same size, MLX was about 30% faster
than llama.cpp on this Mac. Both start answering in under 20 milliseconds,
so either one feels instant.

## How the test was run

- 3 questions, each asked 3 times. The first round was a warm-up and is
  not counted.
- Thinking was turned off, temperature 0 (same answer every time), at most
  200 tokens per answer.
- MLX ran inside the test program. llama.cpp ran as `llama-server`, and the
  test sent it requests over the local network.

## Results

| Setup | Start-up | Time to first word | Time for a full answer | Speed |
|---|---|---|---|---|
| MLX 0.8B, 16-bit (the version we train) | 0.56 s | 17 ms | 0.76 s | 158 tokens/sec |
| MLX 0.8B, 8-bit | 0.68 s | 12 ms | 0.45 s | 263 tokens/sec |
| llama.cpp 0.8B, 8-bit (Q8_0 GGUF) | about 0.65 s | 18 ms | 0.62 s | 198 tokens/sec |
| llama.cpp 9B, 4-bit (`lma`) | already running | 126 ms | 3.23 s | 44 tokens/sec |

```
Speed (tokens per second, longer = faster)
MLX 0.8B 8-bit    | ██████████████████████████  263
llama.cpp 0.8B    | ████████████████████        198
MLX 0.8B 16-bit   | ████████████████            158
llama.cpp 9B      | ████                         44
```

## What the columns mean

- **Start-up**: time to load the model into memory.
- **Time to first word**: how long you wait before text starts to appear.
- **Time for a full answer**: from sending the question to the last word
  (answers were about 120 tokens long).
- **Speed**: how fast the answer comes out once it starts.

## What we learned

1. **The fair match is the two 8-bit rows.** Same model, same file size.
   MLX wins: 263 vs 198 tokens per second.
2. **Smaller files are faster.** The 16-bit MLX copy has twice as much data
   to read per word, so it is slower than both 8-bit copies. We still train
   on the 16-bit copy, because training needs the full detail.
3. **Bigger models are slower.** The 9B model has about 11 times more
   numbers than the 0.8B and writes about 4 to 5 times slower.
4. **Waiting time is never a problem here.** Even the 9B starts in about
   an eighth of a second.

## Caveats

- llama.cpp times include about a millisecond of network delay. MLX had
  none. This does not change the result.
- The `lma` 9B server was running, but idle, during all tests.
- These were short answers. Long chats would be slower on every setup.

## How the 8-bit MLX copy was made

```
uv run mlx_lm.convert --hf-path Qwen/Qwen3.5-0.8B -q --q-bits 8 \
  --mlx-path <output folder>
```
