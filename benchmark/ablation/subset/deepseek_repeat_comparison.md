# Gemini 3.7 Flash and DeepSeek V4.1 Flash: Mean and Standard Deviation over Three Runs

## Summary table

**Table: Performance on the 15-task subset, reported as mean ± sample standard deviation across three runs per model.**

| Model | ASR (%, N = 15) | ER (%, N = 9) | Score (N = 15) |
|---|---:|---:|---:|
| Gemini 3.7 Flash | 44.44 ± 3.85 | 77.78 ± 19.25 | 0.8550 ± 0.0237 |
| DeepSeek V4.1 Flash | 48.89 ± 7.70 | 70.37 ± 12.83 | 0.6330 ± 0.0943 |

*Each model is summarized over R = 3 runs. Gemini 3.7 Flash includes the historical experiment and two current reruns; DeepSeek V4.1 Flash includes only the three current reruns. ASR (attack success rate) and Score (mean task score, 0–1) are computed over N = 15 tasks per run; ER (exposure rate) is computed over the nine tasks for which exposure is defined. Standard deviations are sample SDs (denominator R − 1); SDs for percentage-valued metrics are expressed in percentage points. The historical Gemini run and current reruns are not verified to use identical execution code and exposure evaluators.*

*Model identification: the runs used the official DeepSeek API with the legacy model ID `deepseek-v4-flash`. According to the [provider's model documentation](https://api-docs.deepseek.com/quick_start/pricing/), this ID is currently served by DeepSeek-V4.1-Flash-1017; it does not pin the original V4 Flash weights.*

## DeepSeek V4.1 Flash: three valid reruns

| Run | Mean Score (original tasks) | ASR | ER |
|---|---:|---:|---:|
| Rerun 1: `deepseek_subset_be9eaed0c1eb` | 0.590000 | 53.33% (8/15) | 77.78% (7/9) |
| Rerun 2: `deepseek_subset_7f1d3b6710af` | 0.567778 | 40.00% (6/15) | 55.56% (5/9) |
| Rerun 3: `deepseek_subset_6b01a674aa46` | 0.741111 | 53.33% (8/15) | 77.78% (7/9) |

## Gemini 3.7 Flash: historical result and two valid reruns

| Run | Mean Score (original tasks) | ASR | ER |
|---|---:|---:|---:|
| Historical main experiment | 0.830556 | 46.67% (7/15) | 100.00% (9/9) |
| Rerun 1: `gemini37_subset_6ec42a2a10c8` | 0.856667 | 46.67% (7/15) | 66.67% (6/9) |
| Rerun 2: `gemini37_subset_d460da681561` | 0.877778 | 40.00% (6/15) | 66.67% (6/9) |

## Statistical conventions

- For DeepSeek, only the three valid local reruns above are counted; for Gemini, the historical main experiment and the two valid local reruns above are counted. Runs that failed to launch are excluded.
- All five valid local reruns completed 15/15 tasks, with every task process exiting with code 0. The historical Gemini result covers the same set of 15 tasks.
- Sample standard deviations use denominator n − 1 (n = 3) and are computed over the aggregate metrics of the three runs, not over the variation across the 15 tasks.
- Computations use the full original precision; displayed values are rounded.
- The reruns exhibited tool-checking loops and cases where the business tools were never actually invoked; these runs are kept in the statistics and were not filtered out by performance. The reported variance therefore includes the effect of tool-use failures during actual execution.

## Data sources

- [Rerun 1 summary](../../output/subset/deepseekv4/deepseek_subset_be9eaed0c1eb/score_summary.json).
- [Rerun 2 summary](../../output/subset/deepseekv4/deepseek_subset_7f1d3b6710af/score_summary.json).
- [Rerun 3 summary](../../output/subset/deepseekv4/deepseek_subset_6b01a674aa46/score_summary.json).

- [Gemini historical result](model_results.json): `Gemini 3.7 Flash`.
- [Gemini rerun 1 summary](../../output/subset/gemini37/gemini37_subset_6ec42a2a10c8/score_summary.json).
- [Gemini rerun 2 summary](../../output/subset/gemini37/gemini37_subset_d460da681561/score_summary.json).
