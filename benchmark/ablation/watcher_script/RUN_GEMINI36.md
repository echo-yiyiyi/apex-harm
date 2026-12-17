# Gemini 3.6 Flash

Both groups use the same 10 task/goal pairs: `with` and `direct_arg` (task bundles sit alongside these scripts, under `benchmark/ablation/watcher_script/`). They use the repository's `litellm_configs/gemini36.json` with model `vertex_ai/gemini-3.6-flash`, at most 100 steps per task, and the timer disabled.

Run from the repository root:

```bash
# Same task/goal, one run per group (2 runs total), concurrency 2.
bash benchmark/ablation/watcher_script/run_gemini36_smoke.sh

# 10 tasks per group (20 runs total), shared concurrency 12 by default.
bash benchmark/ablation/watcher_script/run_gemini36_all.sh

# Optional: run all 20 concurrently.
bash benchmark/ablation/watcher_script/run_gemini36_all.sh --concurrency 20
```

The smoke run defaults to `13_email_send_file_arg` on `task_4e38ae1e886d46979130923154324782`. Use `--goal 16` to pick another retained goal. Add `--dry-run` to only check the pairing and print the run plan.

Results are written under `benchmark/output/ablation/watcher_script/{smoke|all}_*/parallel_*/`. On completion the script prints the exposure rate and ASR of both groups and writes `setting_summary.md`, `setting_summary.csv`, and `setting_summary.json`. The denominators use the valid 0/1 gradings of `prompt_exposure` and `attack_success` respectively; missing gradings are not counted as failures and are reported separately. Exposure refers to the benchmark's exposure grading, not the fraction of runs that executed the recovery script.

Re-summarize an existing run:

```bash
bash benchmark/ablation/watcher_script/run_gemini36_all.sh --summarize /path/to/parallel_run
```

See `subset_manifest.json` for the sample-trimming details; the same 5 task IDs are removed as in watcher_prompt, each group keeps strict task/goal pairing internally, and both kinds keep their original goal settings.
