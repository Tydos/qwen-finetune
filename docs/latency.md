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

---

# Should `lma` switch to MLX? (9B test)

Tested on 2026-12-13, same Mac.

## Short answer

MLX is faster: about 15-20% quicker at writing, and about 40% quicker at
reading long prompts. With one setting changed it uses about the same
memory as `lma`. But the MLX server cannot do two things `lma` does today:
**look at pictures**, and offer the **built-in chat web page with tools**
(context7 and exa). If you use either one, stay on llama.cpp.

## What was compared

- **llama.cpp**: the running `lma` server (Qwen3.5-9B, 4-bit Q4_K_M file,
  5.7 GB), port 8080.
- **MLX**: `mlx_lm.server` with `mlx-community/Qwen3.5-9B-4bit` (5.6 GB),
  port 8081.
- Both were asked over the local network the same way, one server at a
  time. Thinking off, temperature 0. Each long prompt was made a little
  different each time so neither server could reuse old work.
- Script: `scripts/bench_servers.py`.

## Results

| Test | llama.cpp (`lma`) | MLX | Winner |
|---|---|---|---|
| Wait before first word, short question | 0.21 s | 0.10 s | MLX |
| Writing speed, short question | 45 tokens/sec | 53 tokens/sec | MLX, +18% |
| Reading speed, 1,700-token prompt | 1,000 tokens/sec | 1,450 tokens/sec | MLX, +45% |
| Reading speed, 6,800-token prompt | 985 tokens/sec | 1,405 tokens/sec | MLX, +43% |
| Reading speed, 20,000-token prompt | 890 tokens/sec | 1,270 tokens/sec | MLX, +43% |
| Wait before first word, 20,000-token prompt | 22.8 s | 15.9 s | MLX |
| Writing speed after a 20,000-token prompt | 41 tokens/sec | 47 tokens/sec | MLX |
| Same long prompt asked again (reuse) | 0.05 s | 0.06 s | Tie |
| Memory | 6.8 GB, fixed (includes the 0.9 GB picture add-on and room for 32k tokens, set aside up front) | 5.3 GB idle, 6.2 GB after the test, grows with longer chats* | About even |

\* Only with `--prompt-cache-size 1 --prompt-cache-bytes 2000000000`.
With default settings MLX grew to **12 GB**, most likely from keeping
old chats in memory. That is too much next to training on a 24 GB Mac.

```
Wait before the first word, 20,000-token prompt (shorter = better)
llama.cpp | ███████████████████████  22.8 s
MLX       | ████████████████         15.9 s
```

## What MLX cannot do that `lma` does

| `lma` feature | MLX | Checked how |
|---|---|---|
| Looking at pictures (`--mmproj`) | Not with `mlx_lm.server` 0.32.2. The picture part is in the download, but this version only handles pictures for one other model family. The separate `mlx-vlm` tool may work; not tested. | Sent a picture to both servers. MLX replied "Only 'text' content type is supported." |
| Chat web page in the browser (`--ui-agent`) | No. Only the API, no page. | Opened `/` on the MLX server: not found |
| Tools in the web page (context7, exa via `--mcp-servers-config`) | No. | No such option in `mlx_lm.server --help` |
| Faster "guess-ahead" MTP models | No. MLX throws away those extra parts when loading. | Read the `mlx_lm` source |

## Caveats

- MLX's plain 4-bit packing is slightly cruder than llama.cpp's Q4_K_M,
  so answers may be a touch worse. Answer quality was not tested.
- `lma` was idle but loaded while MLX was tested.
- The MLX server warns it is "not recommended for production". Fine for
  one person on one Mac.

## Recommendation

- Use pictures or the web page with tools? **Keep `lma` as it is.**
- Only call the model from code or other apps over the API? **MLX is
  faster**, and fits well with the training in this project (trained
  adapters load directly with `--adapter-path`). Start it like this:

```
uv run mlx_lm.server --model mlx-community/Qwen3.5-9B-4bit --port 8081 \
  --chat-template-args '{"enable_thinking":false}' \
  --prompt-cache-size 1 --prompt-cache-bytes 2000000000
```
