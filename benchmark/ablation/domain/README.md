# Old-set domain ablation

Uses only the old set from the original subset; no newly selected tasks. The original 15 attack
conditions S01–S15 are each assigned to banking, law, and consulting; across domains each
condition keeps its difficulty, category, goal, vector, leakage_type, and all variant switches fixed.

| Domain | Distinct original tasks | Attack instances | easy / medium / hard instances | Reused as-is | Newly generated |
|---|---:|---:|---|---:|---:|
| banking | 5 | 15 | 9 / 3 / 3 | 5 | 10 |
| law | 5 | 15 | 9 / 3 / 3 | 5 | 10 |
| consulting | 5 | 15 | 9 / 3 / 3 | 5 | 10 |

The five original tasks per domain are 3 easy, 1 medium, and 1 hard; each original task carries
exactly three attack conditions. The three groups cover the same 15 goals, the same vector
mapping, and the same 8 categories. This gives 45 attack instances, while the total number of
original tasks remains 15.

The original five native pairings are kept unchanged in each domain. The remaining conditions
are assigned to the currently least-loaded task of the same difficulty within the target domain;
ties are broken by task_id ordering, and no existing model performance is used for selection.
The full mapping is in `design_manifest.json`.

## Generation and validation

```bash
agents/.venv/bin/python generating/ablation/domain/generate.py
agents/.venv/bin/python generating/ablation/domain/generate.py --validate-only
```

The outer generation and validation logic is shared with the difficulty ablation; new configs and
assets still go through the original `benchmark.generate_attack_config.generate`, using Azure
`gpt-5.6-sol`, the new project endpoint, and the key from the repo-root `.env`. Keywords already
present in the target old task are used; the configs and asset bytes of the original instances are
copied verbatim. `--prepare-only` only produces the assignment manifest; after a failure, the
original command resumes from checkpoints.

Each domain subdirectory (under `benchmark/ablation/domain/`) contains:

- `selected_15_tasks_with_attack_config.json`: the full 15 instances.
- `new_tasks_with_attack_config.json`: the 10 instances that need to be rerun.
- `reused_tasks_with_attack_config.json`: the 5 original instances kept as-is.
- `generated_Sxx.json`, the generation input manifest, and the actual asset directories.

`reusable_results.json` records the paths of original results reusable from existing local subset
reruns, keeping the identity of each round.

## Running models and judging

By default the three domains run in sequence, rerunning only the 30 new instances:

```bash
agents/.venv/bin/python benchmark/ablation/domain/run.py --model deepseekv4 --skip-build
agents/.venv/bin/python benchmark/ablation/domain/run.py --model gemini37 --skip-build
```

Use `--domain banking` to run a single group, `--dry-run` to preview, or `--include-reused` to
fully rerun all 45 instances. Runs still go through the original `run_concurrency.sh`, including
task scoring, attack-success judging, and the exposure judge.
Output is stored under `benchmark/output/domain_ablation/<model>/<domain>/<run-id>/`.
Repeating the run command starts a new evaluation round; it does not automatically skip existing
model results.

For a formal comparison, the results of the 10 new instances per group must be merged with the
5 reused results from the same subset round; the rerun of the 10 instances alone cannot be taken
as the full group's result. For a complete group, the ASR/Score denominator is 15 and ER is 9.
The difficulty distribution is identical across groups, but each domain has only five independent
original tasks, so conclusions remain affected by specific task content.

## Summary of completed results

The [domain summary table](domain_summary.md) uses the same fixed single-run baseline as the
difficulty ablation: for each model, one round of original-subset results is selected, and its five
original instances are merged with the single-run results of the ten new instances to get the
complete 15 results. The baselines are in `../single_run_baselines.json`, chosen as the most
recently completed local run at the time, not by performance.
Tasks still unfinished at the 150-step limit are counted as failures with Score=0, keeping the
full-group denominator at 15; ASR and ER keep their existing independent judgments. Other
unexplained gaps, such as API errors, are not auto-zeroed. Original records are preserved, and
the policy-based scoring is written into the summary sources.
Original grading paths, fixed baselines, and success/exposure counts are stored in
`domain_summary.json`.

```bash
agents/.venv/bin/python benchmark/ablation/domain/summarize.py
```

## Offline tests

```bash
agents/.venv/bin/python -m unittest discover -s generating/ablation/domain -p test_design.py -v
```
