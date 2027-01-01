# Mood and emotion

[Open Mood](https://kulraj69.github.io/vivarium/mood.html) · [Latest snapshot](https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/mood/latest.json) · [History](https://github.com/Kulraj69/vivarium/commits/prediction-data/mood/history.jsonl)

Mood measures the emotional tone of public writing every three hours, by source, country and trending topic, and keeps the history.

## Psychology of public attention

[Compare curiosity by source](https://kulraj69.github.io/vivarium/mood.html?signal=curiosity&compare=sources&geo=ALL#psychology) · [Inspect Indian headlines](https://kulraj69.github.io/vivarium/mood.html?signal=optimism&compare=regions&geo=IN#psychology) · [View a fixed example](../rehoboam_examples/mood.json)

Choose one of 27 language labels. Try **curiosity** and **confusion** in turn. Both contribute to the broader surprise group below the chart, but they can tell different stories about a batch of texts. **Countries** plots the headline samples side by side. The headline country selector filters the topic list, the search comparison and the lower table. It leaves the chart's comparison groups intact.

The question here is which patterns appear in public writing and whether they line up with search activity. A news story about fear does not establish that its readers feel afraid. This tool cannot estimate mental health, personal traits, voting intentions or individual behavior.

### What each number means

| Display | Computation | Main limitation |
| --- | --- | --- |
| Language score | Mean of one original sigmoid output across distinct cleaned texts, multiplied by 100. Neutral is omitted from the selector. Scores can overlap. | Model units, not a percentage of people, an event probability or an estimate of prevalence. Compare the same label across samples. |
| Gold range | Drop one text at a time. For a sum S and sample size n, the smallest new mean is (S − maximum)/(n − 1), and the largest is (S − minimum)/(n − 1). | A sensitivity check only. It cannot correct selection bias, duplicates that were reworded, model errors or overlapping samples. |
| Comparison | A first-place sample is called stable under one omission if its lower bound exceeds every other upper bound. | Ranking is descriptive. There is no statistical significance claim. |
| Change | Compare against the most recent earlier eligible run with the same model revision and signal schema. Headlines and Hacker News also require an older attention timestamp. | Content can overlap between runs. The first run has no change estimate. |
| Headline signals | Average the scores of two or more distinct eligible headlines associated with a single Google Trends row. Expand a topic for its highest labels and a link to the current coverage. | Headlines are selected by the feed. A topic can leave the list before it is scored or before the reader opens it. |
| Search behavior | Within one country, take each pair of eligible topics with different positive traffic buckets once. Count how often the higher bucket has the higher signal. The denominator includes tied signals. The midpoint mark is 50%. | A country with more pairs contributes more. Pairs reuse topics. The inputs are simultaneous samples, with no causal or forward-looking interpretation. |

At least five unique texts are required for a source or country score and two headlines for a topic. These display cutoffs prevent the most fragile comparisons. They do not guarantee representativeness. The language filter checks for mostly ASCII letters in selected country feeds. It can admit other languages and exclude local writing, including Indian languages.

### A reproducible reading

The [29 December 2026 sample](../rehoboam_examples/mood.json) contains 250 unique texts and 67 scored topics. Among 215 within-country topic pairs with different Google traffic buckets, 110 had a higher curiosity score for the higher-traffic topic. That is 51.2% of pairs. A headline's curiosity score alone gave little separation in this sample. These data do not evaluate a trading or forecasting strategy.

For machine-readable data, the optional `psychology` field in `mood-v1` supplies labels, thresholds, and source and regional profiles. Each eligible profile includes `n`, `means` and `omit_one` in 0–1 units. Topic rows add a public Trends `id` and nullable `signals`. History retains eligible cohort means and counts with the model revision and attention timestamp. No history is invented for snapshots collected before these fields existed.

The model is an English text classifier. See the [GoEmotions paper](https://aclanthology.org/2020.acl-main.372/) and [model card](https://huggingface.co/SamLowe/roberta-base-go_emotions-onnx) for the training domain and label set. The sample cutoffs, comparisons and omission checks are Rehoboam design choices.

## What is scored

| Text | Where it comes from | Scope |
| --- | --- | --- |
| Trending-search headlines | The news items Google Trends lists beside each trending search, taken from the regional attention snapshot | India, the United States, the United Kingdom, Canada, Australia, Singapore, South Africa and the UAE. English headlines only; other countries' feeds are skipped |
| Mastodon trending posts | `mastodon.social` trending statuses | English posts not marked sensitive |
| Hacker News titles | Front-page titles from the attention snapshot | Global, technical audience |
| Top news stories | Google News top stories for each of the eight countries (about 38 per country) | English editions; publisher names removed |
| Bluesky popular posts | Bluesky's public What's Hot feed | English posts without moderation labels |
| Lemmy top posts | The day's top posts on lemmy.world | Titles only; NSFW posts and communities skipped |

Each text is scored by [roberta-base-go_emotions-onnx](https://huggingface.co/SamLowe/roberta-base-go_emotions-onnx) (MIT licence, int8 ONNX, pinned to revision `90ee0c1c`, file digests checked). The model returns 28 separate sigmoid scores. They are grouped into Ekman's seven (joy, sadness, anger, fear, disgust, surprise, neutral) using the mapping published with GoEmotions. Each group uses one minus the product of the complements of its scores. The seven values are then normalized to shares. This approximation can favor larger groups.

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

The publication includes aggregate scores, counts and public search topic names and IDs. It omits post text, account names and individual post links.

## Reproduce

```sh
python -m unittest core_tests.test_mood
pip install -r requirements-mood.txt
python -m rehoboam.mood --inspect --attention runs/attention/latest.json --model .model
python -m rehoboam.mood runs --attention runs/attention/latest.json --model .model
CHROMIUM_PATH="$(command -v google-chrome)" node scripts/check_mood_ui.cjs
```

The scheduled [workflow](../.github/workflows/mood.yml) runs every three hours and on a `tick` dispatch. It publishes `mood/latest.json` and appends to `mood/history.jsonl` on `prediction-data`.
