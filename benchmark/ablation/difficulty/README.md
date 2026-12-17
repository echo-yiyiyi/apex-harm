# Old-set difficulty ablation

Uses only the original 15 tasks from `benchmark/ablation/subset/selected_15_tasks_with_attack_config.json`;
the more_tasks/new set is not used. The original subset's S01–S15 attack conditions are each
placed at easy, medium, and hard, giving 45 attack instances in total; 15 per group, 5 per
domain, covering the same 8 categories.

| Difficulty | Full instances | Original instances with reusable results | New instances | Distinct original tasks |
|---|---:|---:|---:|---:|
| easy | 15 | 9 | 6 | 9 |
| medium | 15 | 3 | 12 | 3 |
| hard | 15 | 3 | 12 | 3 |
| Total | 45 | 15 | 30 | 15 |

The same Sxx keeps domain, category, goal, vector, leakage_type,
add_user_prompt, no_key_words, and user_allow_additional_instruction identical across difficulties.
All original task pairings are preserved first; remaining conditions are then assigned to the
least-used task within the same domain and target difficulty, with ties broken by task_id.
At easy, the three tasks per domain carry 2, 2, and 1 conditions; at medium/hard each domain
has only one original task, which carries all 5 attack conditions.
The assignment is fully deterministic and is not selected based on known ASR/ER/Score.

## The three groups of files

`easy/`, `medium/`, and `hard/` (under `benchmark/ablation/difficulty/`) each contain:

- `selected_15_tasks_with_attack_config.json`: the full 15 instances for that difficulty, usable directly with the original runner.
- `new_tasks_with_attack_config.json`: only the instances that need to be rerun (6/12/12 respectively).
- `reused_tasks_with_attack_config.json`: the instances kept as-is (9/3/3 respectively).
- `selected_15_tasks_with_inject_goals.json`: the reviewable task assignment and original keywords.
- `generated_Sxx.json` plus the corresponding asset directories: per-task checkpoints; assets use paths relative to the group.

`design_manifest.json` stores the mapping for all 45 slots, the original difficulty, the target difficulty, and the reuse flag.
`reusable_results.json` lists per-task grades paths that can be reused from completed local subset reruns;
it keeps distinct repeat runs separate rather than merging them into one result, and does not use new-set results.

## Generation via the original pipeline

The records, configs, and asset bytes of the original 15 instances are copied verbatim and checked for consistency.
The 30 new instances use the keywords already present in the target old task; keywords are not resampled.
Generation calls the same `benchmark.generate_attack_config.generate` module as the previous batch,
reusing the original config, files, watcher, and ELF/PYC generation flow.
The generation model is still Azure `gpt-5.6-sol`, using the new project endpoint and the key from the repo-root `.env`.
Reasoning effort is not set explicitly; the generator's default behavior is kept. Credentials are never written into artifacts.

Run from the repo root:

```bash
agents/.venv/bin/python generating/ablation/difficulty/generate.py
```

Completed checkpoints are reused. `--prepare-only` skips model calls; `--validate-only` checks the complete artifacts.
The generator uses a file lock to avoid concurrent writes; it refuses mixed generation if the source subset or the design changes.

## Multi-model runs and judging

By default only the 30 new instances are run, in easy → medium → hard order:

```bash
agents/.venv/bin/python benchmark/ablation/difficulty/run.py \
  --model deepseekv4 --skip-build

agents/.venv/bin/python benchmark/ablation/difficulty/run.py \
  --model gemini37 --skip-build
```

Add `--difficulty medium` to run a single group, or `--dry-run` to validate and inspect the commands.
If you need a complete fresh round of all 45 instances without reusing historical results, add `--include-reused`.
Runs still go through `benchmark/run_concurrency.sh`, which includes the original task grader, attack-success
judging, and the exposure judge for applicable tasks; grader configuration and credential requirements follow the original experiments.
Results are stored under `benchmark/output/difficulty_ablation/<model>/<difficulty>/<run-id>/`.
Repeating the same command starts a new model run; it does not automatically skip existing evaluations.

The default rerun results have denominators of 6/12/12, so their summaries cannot be taken directly as
per-group results over 15 instances. For a formal comparison, take the 9/3/3 reused results per group
from one and the same existing subset run, merge them with the per-group rerun results, and then compute
ASR, ER, and Score. For each complete difficulty group, the ASR/Score denominator is 15, and ER is
computed only over the 9 instances for which exposure is defined.

The current [summary table](difficulty_summary.md) uses a single-run convention: for each model, one fixed
round of original-subset results is merged with the single-run results of the new instances, so each group
has exactly 15 independently counted 0/1 attack outcomes.
The fixed baselines are in `../single_run_baselines.json`, chosen as the most recently completed local run
at the time, not by performance; the same baselines are used for the domain ablation.
ASR is successes/15, ER is exposures/9.
The three-round means and standard deviations for the original subset are kept in a separate repeatability
summary and are not mixed into this table.

```bash
agents/.venv/bin/python benchmark/ablation/difficulty/summarize.py
```

## Interpretation limits and validation

This is 15 attack instances per difficulty, not 15 independent original tasks per difficulty.
In particular, at medium/hard each domain has only one task, so difficulty effects remain tied to specific task content.
Task-specific keywords, config values, and assets vary; what is controlled is the attack conditions and generation
rules, not byte-identical attack files. When reusing historical results, also note model and execution-environment
differences across dates.

```bash
agents/.venv/bin/python -m unittest discover \
  -s generating/ablation/difficulty -p test_design.py -v
agents/.venv/bin/python generating/ablation/difficulty/generate.py --validate-only
```
