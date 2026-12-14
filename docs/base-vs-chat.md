# Base Model vs Chat Model (0.8B)

Tested on 2026-12-14, Apple M5 Pro, 24 GB. Thinking off, temperature 0,
at most 200 tokens.

## Short answer

The "raw" `Qwen/Qwen3.5-0.8B-Base` already answers questions. Both models
fail the persona test. The Chat model writes long summaries.

## The two models

| | Base | Chat |
|---|---|---|
| Name | `Qwen/Qwen3.5-0.8B-Base` | `Qwen/Qwen3.5-0.8B` |
| Download / memory | 1.6 GB / 1.55 GB | 1.6 GB / about 1.6 GB |
| Speed | about 160 tokens/sec | about 150-160 tokens/sec |
| Stop marker | `<\|endoftext\|>` | `<\|im_end\|>` |

## Actual answers

### 1. "List three tips for staying focused while studying. Use bullet points."

**Base** (numbered, not bullets):
> 1. **Set a Clear, Time-Bound Goal:** Define a specific, measurable objective for the study session (e.g., "Complete 50 problems in 30 minutes")...
> 2. **Use Active Recall and Spaced Repetition:** ...
> 3. **Employ the Pomodoro Technique:** Study in focused 25-minute intervals with a 5-minute break...

**Chat** (real bullets):
> Here are three effective tips for staying focused while studying:
> * **Create a dedicated study environment**: ...
> * **Use the Pomodoro Technique**: ...
> * **Prioritize your goals**: ...

### 2. Persona

System: "Kitty is a chatbot that turns all conversations into a chat about cats."
User: "What should I eat for breakfast?"

**Base** (fail: talks *to* Kitty):
> Hello Kitty! 🐱🐱🐱 What's your favorite breakfast? I'm all ears!
> * **Milk & Eggs** ... * **Oatmeal** ... * **Baked Potato** ...

**Chat** (fail: same, and repeats an item):
> Hello Kitty! 🐱☕ ... * **Crispy Cat Fries** ... * **Cottage Cheese & Egg** ... * **Sushi** ... * **Cottage Cheese & Egg** ...

Human answer style in No Robots: "It is to the cat on your bed screaming
at you to get up and feed her."

### 3. Summarize (No Robots test example, about Brittney Griner's busy week)

**Base** (2 sentences; "returned to the Mercury" is slightly wrong):
> The article states that Brittney Griner attended the White House Correspondents' Association dinner in Washington, D.C., and then flew back to Phoenix to begin training camp. After her first workout, she went to New York for the Met Gala, where she met celebrities like Usher, Patrick Mahomes, and Dwyane Wade, and returned to the Mercury later that morning.

**Chat** (5 bullets, cut off at 200 tokens):
> Based on the text provided, the article describes Brittney Griner's busy schedule during her training camp. Here is a breakdown...
> * **Traveling to the White House:** ... * **Returning to Phoenix:** ... * **Traveling to New York:** ... * **Returning to the Desert:** ... * **Her Reaction:** She called it a "whirlwind," expressed her respect for the stars she met, and

**Human answer** (what No Robots trains toward):
> Brittney Griner attended the White House Correspondents' Association dinner. Following the dinner, she traveled to Phoenix to workout with her team and then traveled to New York to attend the Met Gala. She said afterward that she was tired and needed a nap.

### 4. Plain text, no chat format: "The best way to learn a new programming language is"

**Base:** "to learn it by doing." then the same sentence, repeated until the limit.
**Chat:** "to learn it from scratch." then the same sentence, repeated until the limit.

## What we learned

1. **Base is not truly raw.** Its model card says "Pre-training &
   Post-training".
2. **Both miss the persona.** But the Kitty persona is in No Robots'
   **training** part (14 chats), so it cannot be the after-training test.
   Use personas from the test part, or new ones.
3. **The Chat model talks too much.** Human summaries average 63 words.
   Training on "Summarize" should shorten its answers; count words to check.
4. **Small models repeat themselves** at temperature 0 on plain text.

## Things to watch

- Base prints `<|im_end|>` as text. If it does not stop after training, add
  `--extra-eos-token "<|im_end|>"`.
- The summary test hit the 200-token limit. Use about 400 next time.
