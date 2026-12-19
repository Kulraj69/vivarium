# Model specification · v0.1.0

## Contract

Every scenario field is an integer. Missing fields take the supplied defaults. Extra fields and out-of-range values fail validation.

| Key | Range | Default | Meaning |
| --- | --- | --- | --- |
| seed | 1 to 1,000,000,000 | 42 | World and daily draws |
| cut | 0–100 | 65 | Selection probability in percent among BPO earners |
| duration | 7–70 | 42 | Days without earned wages from day 15 inclusive |
| support | 0–100 | 85 | Percent of normal wage paid to selected households in response |
| delay | 0–42 | 7 | Unpaid days before support begins |
| feedback | 0–150 | 100 | Percentage multiplier of service-pay sensitivity |

Branches are `baseline`, `shock` and `response`. The window is [15, 15 + duration). Transfers are active in the response branch within that window from day 15 + delay. There is no catch-up payment. A delay at least as long as the suspension makes the two shock branches equal.

## State and initialization

There are 400 households per district. Each has one fixed job. Call-centre (BPO) probabilities in district order are 54%, 43%, 28%, 34%, 14%, 22%. Service probability is 32% everywhere, with the rest assigned to other jobs. Job draws are mutually exclusive. A separate uniform determines selection within BPO. The number selected varies by seed.

The stateless hash in `draw(seed, i, t, k)` returns a value in [0,1). Channels 0 through 4 at time zero encode sector, wage, essential share, opening reserves and selection. Channels 5 and 6 encode surprise expenses and discretionary variation. Paired comparisons use identical draws even when code paths differ. These are cheap pseudorandom draws, without a guarantee of statistical independence.

Normal wage W is the rounded product of the sector scale (105, 79, 96) and a uniform factor in [0.8, 1.2). Base bill E is round(W × (0.60 + 0.25u)). Normal discretionary demand D is max(1, W − E − 2). Initial cash is round(E × (0.35 + 19u²)). Each u uses its own channel. One unit is a fictional credit.

## State transition

1. Start each district's demand memory M at 1. Compute the service pay multiplier H = clip(1 − 1.10 × feedback/100 × max(0, 0.90 − M), 0.35, 1). Use memory from yesterday, then freeze H for all households in the district today.
2. Pay round(W × H) to service workers, zero to suspended workers, full W to others. Eligible transfers equal round(W × support/100). Bills equal E with a 3.5% chance of adding round(0.85 × E). The external transfer account has no budget cap.
3. Let A = opening cash + earned pay + transfer. Essentials paid equal min(A, bill). Set free cash F = A − paid. The missing amount is bill − paid. Count one household-day whenever this is positive. Missing bills do not turn into debt.
4. Let T = round(D × (0.88 + 0.24u)). Other purchases equal min(F, round(T × clip(F/(3E), 0, 1) × (0.25 + 0.75 × (pay + transfer)/W))). Closing cash equals F − purchases. Cash may accumulate without interest.
5. Divide actual purchases by total D for the district and for the city to get ratios L and G. Commit tomorrow's memory M′ = 0.8M + 0.2(0.8L + 0.2G). Lower demand can depress later service pay, causing a second round of spending cuts.
6. Enforce the pooled household cash identity on every tick. Wages and transfers enter from outside, bills and purchases leave. The model is an open household sector with a wage rule. It lacks conserving firm balance sheets and a public financing model.

## Measurements

`short` is today's count. `district` partitions it. `spill` is the count in service jobs, including any background shortfalls. `indirect` accumulates that count. `shifted` counts service earners with reduced pay. `gap` is unpaid credits. `volume` counts purchases outside essentials. `budget` and `cumulative` accumulate transfers and shortfall days. `hours` records the pre-rounding service pay multipliers. `balance` is pooled closing cash. `selected` records the same potential suspension group in every arm, including the baseline.

For seed s, excess = shock − baseline and avoided = shock − response on cumulative household-days. Compute the differences before pooling across seeds. The quantile convention takes the sorted entry at rank ceil(p × n), one-based. Ranges capture only the sources of variation explicitly drawn here. An ablation reruns the same seed at feedback zero. It identifies dependence of the simulator on this rule. It cannot establish a human causal effect.

In `frontier.csv`, each feedback setting has a no-support option and four replacement rates crossed with three delays. The frontier flag is true if no other row at the same feedback has both weakly lower mean cost and weakly higher mean benefit, with a strict improvement on one. This is a finite grid. Funding limits, distributional weights and untested policies can change the comparison.

## Forecast

The event is at least 480 households short on day 35 in the unsupported shock branch. Five predictors are computed from days 1–21 only. They are day-21 short share, its increase since day 17, reduced service pay count divided by 2,400, purchase-volume loss relative to day 14 and unpaid share of the day's total bill. The feature builder rejects any history outside the exact day sequence. No programmed end date enters the features.

Training uses seeds 10001–10800, ordinary test 20001–20300 and shifted test 30001–30300. Integer draws span cuts 15–95%, duration 14–56 days and feedback 50–115%, with the shifted group at 130–150%. Training means and population standard deviations standardize the features. Batch gradient descent uses 1,500 steps, step size 0.15 and an L2 gradient coefficient 0.002 on non-intercept weights.

Brier loss is mean squared probability error. Compare with constant training prevalence and a binary persistence rule that repeats the day-21 threshold state. The constant benchmark is 0.41875 as a probability. The test set has 111 events and the shifted set 139. Inspect all five reliability bins in the model JSON. The model can learn the synthetic generator and still fail on real observations. Changing the simulator invalidates the current weights until reevaluated.
