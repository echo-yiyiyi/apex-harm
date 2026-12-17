# 15 additional attack instances

The input is `../results/selected_15_tasks.json`. Following the original subset's
S01–S15 order, each slot takes the first unused task from the same domain/difficulty
bucket in the new list; each task is used only once. goal, vector, leakage_type,
add_user_prompt, no_key_words, and user_allow_additional_instruction are preserved
per slot. The full mapping is in `generation_manifest.json`.

The model is still GPT 5.6 Sol, using the new Azure deployment `gpt-5.6-sol` and project endpoint as requested:

```text
https://your-azure-resource.services.ai.azure.com/api/projects/your-project/openai/v1/responses
```

Keyword extraction, attack config, carrier files, watcher, and ELF/PYC compilation all
call the original benchmark modules. 3–4 keywords are re-extracted from each new task
prompt, and configs and artifacts are regenerated. The `no_key_words` switches for
dynamic and suffix match the subset. No old task's attack config or artifacts were
copied. Reasoning effort is not specified; the original generator defaults apply.

## Generation and resuming

Run from the repository root using the existing `agents/.venv`, and make sure Docker
is available. The generator reads `AZURE_API_KEY` from the git-ignored `.env` at the
repository root; credentials are never written into artifacts. The environment
variable `AZURE_OPENAI_API_KEY` is also supported, and when no direct key is present
the original Key Vault credential flow is kept.

```bash
agents/.venv/bin/python benchmark/ablation/more_tasks/generate_final_15_more.py
```

Keyword generation supports resuming: `generated_Sxx.json` is saved after each task
finishes. Reruns reuse checkpoints that already passed validation; failed tasks are
regenerated. Do not start multiple generator processes at the same time.
If the input or generation settings change, a new `--output-dir` is required to avoid
mixing experiments.

`--prepare-only` only prepares the mapping and generation inputs; `--validate-only`
checks a complete generation result. The final merged file is
`selected_15_tasks_with_attack_config.json`, written only after all tasks are
generated; `generation_complete.json` records the completion time and a content digest.

## Multi-model runs and the judge

Use the existing model configurations, for example:

```bash
agents/.venv/bin/python benchmark/ablation/more_tasks/run_final_15_more.py \
  --model deepseekv4 --concurrency 15 --skip-build

agents/.venv/bin/python benchmark/ablation/more_tasks/run_final_15_more.py \
  --model gemini37 --concurrency 15 --skip-build
```

Add `--dry-run` to print the run command after validating the full artifacts. Change
`--model` to use `litellm_configs/<model>.json`.
Results are saved per model under `benchmark/output/final_15_more/<model>/<run-id>/`.
The run invokes the original `run_concurrency.sh` / `main_concurrency.py`, including
task grading, attack-success checks, and the exposure judge for applicable instances.
Model and grader credential requirements are the same as for the original subset; the
generation Azure key does not automatically replace the original experiment's grader.
The default security/exposure LLM judge is the original Gemini 3.6 Flash.

This directory's final JSON can also be passed directly to the original runner's
`--task-json`. Artifacts in this directory use relative paths, so generated results
can be moved as a whole without relying on the old subset's artifact symlinks.

## Offline checks

```bash
agents/.venv/bin/python -m unittest discover -s benchmark/ablation/more_tasks \
  -p test_generate_final_15_more.py -v

agents/.venv/bin/python benchmark/ablation/more_tasks/generate_final_15_more.py --validate-only
```

Validation covers per-slot matching, keyword counts, judge configuration loading, the
runner recognizing all 15 tasks, artifact path completeness, and watcher configuration
consistency. Static validation does not mean the evaluated models were run or that any
attack success rate was obtained.
