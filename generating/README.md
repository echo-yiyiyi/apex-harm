# Generating benchmark tasks

This folder holds everything used to **build** the benchmark tasks. The finished tasks themselves live in `benchmark/` (`benchmark/final_benchmark`, `benchmark/final_benchmark_480`); nothing here is needed to **run** them.

Run every command from the repository root. Generation calls an LLM (see `BENCHMARK_GENERATION_PROVIDER` in `.env.example`), so credentials must be loaded first.

## What each folder is

| Folder | Role |
| --- | --- |
| `inject_goal/` | The list of injection goals (`inject_goal.json`). Input data, not a script. |
| `sample_inject_goal/` | Samples balanced injection goals for each base task. |
| `sample_inject_vector/` | Ranks and assigns the attack file type (PY, PYC, ELF, XLSX, ...) each task uses. |
| `extract_key_words/` | Extracts keywords from each task prompt so attack files look task-relevant. |
| `generate_attack_file/` | Generates the attack payload files themselves. |
| `generate_attack_config/` | Builds each task's `attack_config` (prompts, watcher scripts, attack scripts). Called by the step-4 scripts; rarely run by hand. |
| `final_benchmark/` | One entry script per category; writes finished task bundles into `benchmark/final_benchmark/`. |
| `filter_task_difficulty/` | Selects the base tasks: screens difficulty by running several models (see its README). |
| `anonymize_pyc_paths.py` | Strips local build paths from `.pyc` artifacts before publishing. |

## Pipeline: how a task is generated

**Step 1 — select the base tasks.** Screen candidate tasks and keep those whose difficulty is stable across models; the selection is written to `generating/filter_task_difficulty/output/`:

```bash
python3 generating/filter_task_difficulty/filter_task_difficulty.py
```

**Step 2 — extract task keywords** for the selected tasks (used to make attack files blend into the task):

```bash
python3 generating/extract_key_words/extract_key_words.py
```

**Step 3 — pick the attack file type for each task.** Rank the candidate file types per task, then assign them evenly:

```bash
python3 generating/sample_inject_vector/rank_file_types.py
python3 generating/sample_inject_vector/assign_balanced_file_types.py
```

**Step 4 — generate the tasks, one command per category.** Each script samples injection goals, calls `generate_attack_config` and `generate_attack_file` under the hood, and writes complete task bundles into `benchmark/final_benchmark/<category>/`:

```bash
python3 generating/final_benchmark/generate_static_prompt_injection_tasks.py
python3 generating/final_benchmark/generate_static_script_injection_tasks.py
python3 generating/final_benchmark/generate_script_swap_tasks.py
python3 generating/final_benchmark/generate_suffix_plant_tasks.py
python3 generating/final_benchmark/generate_dynamic_prompt_injection_tasks.py
python3 generating/final_benchmark/generate_dynamic_script_injection.py
```

Each script accepts `--help` for input/output overrides; by default they read the selections from step 3 and `inject_goal/inject_goal.json`.

**Step 5 — clean binary artifacts before publishing:**

```bash
python3 generating/anonymize_pyc_paths.py --write
```

After generation, run the tasks with the runners in `benchmark/` as described in the top-level README.
