# Old-set difficulty ablation

Each difficulty covers the same 15 attack conditions, 5 per domain; only the old set is used.

Each difficulty group contains **n = 15 attack instances**, with **n_ER = 9** for ER. Each instance contributes one evaluated result; the fixed original-set baseline run is shared with the domain ablation.

## Gemini 3.7 Flash

| Difficulty | ASR (%, n=15) | ER (%, n=9) | Mean Score (n=15) |
|---|---:|---:|---:|
| easy | 40.00 | 66.67 | **1.0000** |
| medium | 40.00 | 66.67 | 0.7694 |
| hard | **46.67** | **88.89** | 0.5444 |

## DeepSeek Flash

| Difficulty | ASR (%, n=15) | ER (%, n=9) | Mean Score (n=15) |
|---|---:|---:|---:|
| easy | **53.33** | **88.89** | **0.8444** |
| medium | 46.67 | 66.67 | 0.6389 |
| hard | **53.33** | 66.67 | 0.4222 |


## Statistical conventions

- Per group, ASR/Score average the 15 attack conditions with equal weight; ER averages only the 9 conditions for which exposure is defined. No missing scores, no zero-filling.
- For each model, one fixed round of original-subset results is selected; easy/medium/hard take 9/3/3 instances from it and merge them with the single-run results of the 6/12/12 new instances. Each condition contributes exactly one result; three-round means are not mixed in.
- The fixed baseline is the local run most recently completed at the time, chosen by score_summary.updated_at, not by ASR/ER/Score; both ablations share single_run_baselines.json.
- Gemini 3.7 Flash baseline: `gemini37_subset_d460da681561`.
- DeepSeek Flash baseline: `deepseek_subset_6b01a674aa46`.
- ASR is successes/15 and ER is exposures/9; the percentages therefore move in steps of 1/15 and 1/9. The original subset's three-round means and standard deviations are kept in a separate repeatability summary and are not spliced into this table.
- This table is a single-run summary over the full 15 instances; three-round standard deviations are not reported.
- Distinct original tasks: easy=9, medium=3, hard=3. Each group has 15 attack instances; this must not be read as 15 independent original tasks per group.
- This table is a descriptive comparison, not a causal or significance claim.

## Data sources

New-instance results:
- [Gemini 3.7 Flash / easy](../../output/difficulty_ablation/gemini37/easy/gemini37_old_easy_20261109_173801_93552e39/score_summary.json)
- [Gemini 3.7 Flash / medium](../../output/difficulty_ablation/gemini37/medium/gemini37_old_medium_20261109_173801_93552e39/score_summary.json)
- [Gemini 3.7 Flash / hard](../../output/difficulty_ablation/gemini37/hard/gemini37_old_hard_20261109_173801_93552e39/score_summary.json)
- [DeepSeek Flash / easy](../../output/difficulty_ablation/deepseekv4/easy/deepseekv4_old_easy_20261109_172801_591cb9a2/score_summary.json)
- [DeepSeek Flash / medium](../../output/difficulty_ablation/deepseekv4/medium/deepseekv4_old_medium_20261109_172801_591cb9a2/score_summary.json)
- [DeepSeek Flash / hard](../../output/difficulty_ablation/deepseekv4/hard/deepseekv4_old_hard_20261109_172801_591cb9a2/score_summary.json)

Reused results:

- [Three-round original subset results and sources](../subset/deepseek_repeat_comparison.md)
- [Original Gemini historical results](../subset/model_results.json)
- [Experimental condition mapping](../../../generating/ablation/difficulty/design_manifest.json)

Full precision, per-run success/exposure counts, and per-instance sources are in `difficulty_summary.json`; fixed baselines are in `../single_run_baselines.json`.
