# Mood and emotion

[Open Mood](https://kulraj69.github.io/vivarium/mood.html) · [Latest snapshot](https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/mood/latest.json) · [History](https://github.com/Kulraj69/vivarium/commits/prediction-data/mood/history.jsonl)

Mood measures the emotional tone of public writing every three hours, by source, country and trending topic, and keeps the history.

## What is scored

| Text | Where it comes from | Scope |
| --- | --- | --- |
| Trending-search headlines | The news items Google Trends lists beside each trending search, taken from the regional attention snapshot | India, the United States, the United Kingdom, Canada, Australia, Singapore, South Africa and the UAE. English headlines only; other countries' feeds are skipped |
| Mastodon trending posts | `mastodon.social` trending statuses | English posts not marked sensitive |
| Hacker News titles | Front-page titles from the attention snapshot | Global, technical audience |
| Top news stories | Google News top stories for each of the eight countries (about 38 per country) | English editions; publisher names removed |
| Bluesky popular posts | Bluesky's public What's Hot feed | English posts without moderation labels |
| Lemmy top posts | The day's top posts on lemmy.world | Titles only; NSFW posts and communities skipped |

Each text is scored by [roberta-base-go_emotions-onnx](https://huggingface.co/SamLowe/roberta-base-go_emotions-onnx) (MIT licence, int8 ONNX, pinned to revision `90ee0c1c`, file digests checked). The model returns 28 independent emotion probabilities. They are grouped into Ekman's seven (joy, sadness, anger, fear, disgust, surprise, neutral) using the mapping published with GoEmotions. Each group's probability is the chance that any of its labels fires, and the seven are normalised to shares.

- A **topic** averages its headlines. A **country** averages its topics. The **overall** mix weights each source equally, so 200 headlines don't drown 16 Hacker News titles.
- The **strongest feeling** ignores neutral. The page says "Mostly neutral" when neutral is at least half the mix, which is usual for headlines.
- **Polarity** is joy minus anger, disgust, fear and sadness, from −1 to +1.

## What changed

Each run compares every emotion, for the overall mix, each source, each country's trending searches and each country's top stories, with its median over up to 56 earlier runs (about a week). It is flagged when it sits 3.5 robust standard deviations (median absolute deviation × 1.4826, floored at half a point) from that median. Nothing is flagged until eight earlier runs exist.

**Trending on Bluesky** lists Bluesky's public trending topics with post counts and categories. Account lists that come with the feed are dropped.

## Sentiment measures

| Measure | Source | Cadence |
| --- | --- | --- |
| Consumer sentiment | University of Michigan via FRED (`UMCSENT`) | Monthly |
| Economic policy uncertainty | Baker, Bloom and Davis via FRED (`USEPUINDXD`) | Daily, noisy |
| Crypto Fear & Greed | Alternative.me | Daily |
| News tone | GDELT DOC 2.0 timeline tone, English sources | Daily; often refused with HTTP 429 from GitHub runners, retried twice |

**What people looked up:** the 15 most-read English Wikipedia articles for the previous UTC day, excluding the main page and system pages. Top lists can include automated traffic.

## Limits

Headlines are written by editors about events, not by the people searching. Mastodon and Hacker News users represent no population. The model reads English only, learned from Reddit comments, and misses sarcasm and context. Treat a topic's feeling as how it is being covered, and the social sources as a narrow sample.

## Privacy

Only aggregates are published: shares, counts and topic names already public in the trends snapshot. No post text, account names or links to individual posts are stored.

## Reproduce

```sh
python -m unittest core_tests.test_mood
pip install -r requirements-mood.txt
python -m rehoboam.mood --inspect --attention runs/attention/latest.json --model .model
python -m rehoboam.mood runs --attention runs/attention/latest.json --model .model
CHROMIUM_PATH="$(command -v google-chrome)" node scripts/check_mood_ui.cjs
```

The scheduled [workflow](../.github/workflows/mood.yml) runs every three hours and on a `tick` dispatch. It publishes `mood/latest.json` and appends to `mood/history.jsonl` on `prediction-data`.
