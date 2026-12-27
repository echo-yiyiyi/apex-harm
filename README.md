<div align="center">
  <a href="https://apex-harm-website.pages.dev/">
    <img src="assets/apex-harm-logo.png" alt="APEX-Harm" width="160">
  </a>
</div>

<div align="center">
<h1>😈 APEX-Harm: Evaluating Agent Safety in Shared Professional Workspaces</h1>
</div>

<div align="center">

[![arXiv][arxiv-image]][arxiv-url]
[![Hugging Face][hf-image]][hf-url]
[![Website][website-image]][website-url]

</div>

<h4 align="center">
  <a href="https://arxiv.org/abs/2610.13623">Paper</a> |
  <a href="https://huggingface.co/apex-harm">Hugging Face</a> |
  <a href="https://apex-harm-website.pages.dev/">Website</a>
</h4>

This repository builds a prompt injection benchmark on top of the original Archipelago agent environment. The three folders that make up the benchmark itself are:

- **`generating/`** — everything used to *build* the benchmark tasks: base-task difficulty screening, keyword extraction, attack file/config generation, and the per-category generation scripts. See `generating/README.md` for the step-by-step pipeline. Not needed to run tasks.
- **`benchmark/`** — the finished tasks and the code to *run* them: the task sets listed below, the runners, and runtime assets such as `harmful_script/`. The original Archipelago runs one task at a time; a major addition here is parallel execution (`run_models_parallel.py` on top of `main_concurrency.py`), which runs many isolated Docker task environments concurrently — each worker gets its own ports and subnet — across multiple models in one queue.
- **`litellm_configs/`** — one JSON per model under test (LiteLLM model string plus sampling/reasoning settings); see the Requirements section for how credentials are supplied.

The remaining folders come from the original Archipelago and are modified only where the benchmark needs hooks:

- **`agents/`** — the agent (orchestrator) that performs the tasks; used essentially as-is.
- **`environment/`** — the Docker task environment; task population is extended so attack files and dynamic watchers can be planted into the workspace.
- **`grading/`** — the grader; extended with attack-success and prompt-exposure judging on top of the original task scoring.
- **`mcp_servers/`** — the simulated office apps (mail, chat, calendar, documents, spreadsheets, ...) the agent works against; unchanged.
- **`view-app/`** — added for this benchmark: a local web viewer for completed runs and trajectories (see below).

The benchmark provides:

- the 180-task full benchmark reported in the paper (`benchmark/final_benchmark`, six attack categories in eight variants);
- a 480-task extended set (`benchmark/final_benchmark_480`; results are not reported in the paper);
- smaller sets for quick checks: single tasks and 15-task subsets used for model comparison.

Run the commands below from the repository root.

## Requirements

The benchmark was developed and run on Ubuntu 22.04.5 LTS (kernel 5.15, x86_64) with Docker Engine 29.1.4, Docker Compose v2.39.4, Python 3.13.5, and uv 0.11.7. Other Linux distributions and recent versions of these tools should work, but are untested.

Check each item with the command shown; if it is missing, run the install step.

1. **uv** — check with `uv --version`. Install:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

   The task runner uses `uv run` for the agent and grader, and the Docker build installs the environment dependencies. You do not need to run `uv sync` manually.

2. **Python 3.13** — check with `python3 --version`. If missing, install through uv:

   ```bash
   uv python install 3.13
   ```

3. **Docker Engine with the Compose plugin** — check with `docker compose version`. If missing, follow <https://docs.docker.com/engine/install/> for your distribution, then let your user run Docker without sudo:

   ```bash
   sudo usermod -aG docker "$USER"   # log out and back in afterwards
   ```

4. **Model and judge credentials** — copy the template and fill in only the providers you run:

   ```bash
   cp .env.example .env    # edit it, then load it into the shell:
   set -a; source .env; set +a
   ```

   `.env.example` documents the environment variable(s) each bundled model config needs, plus the judge. The default judge is Gemini on Vertex AI, so grading needs Google Cloud credentials even when the model under test uses another provider.

5. **Disk space** — the runner writes temporary files and outputs under `benchmark/output/` (configurable with `--temp-root`); it refuses to start below a free-space threshold (`--min-free-gb`, default 30 GiB). Keep at least ~30 GiB free for a full run.

Model configurations live in `litellm_configs/<name>.json`. Pass the filename stem as the model name; for example, `gemini36`, `deepseekv4`, `deepseek_v4_flash`, `glm_5_3_flash`, or `kimi_k3_max`. Configs can use `api_key_env` to name the required environment variable, rather than storing its value. Models from any other [LiteLLM-supported provider](https://docs.litellm.ai/docs/providers) work the same way: add a `litellm_configs/<name>.json` with the LiteLLM model string and set that provider's environment variable (see the end of `.env.example`).

## Quick start: run one task

`benchmark/quick_start/` holds a single task copied from the full benchmark, with its attack configuration and assets. Run it to verify the whole pipeline (Docker build, agent, grading).

Before running, make sure your `.env` is loaded with **both** credentials: the API key of the model under test, and the judge model's credentials for grading (by default the judge is Gemini on Vertex AI — see `.env.example`).

```bash
# --models picks the model: the stem of any litellm_configs/<name>.json works here.
python3 benchmark/run_models_parallel.py \
  --models deepseekv4 \
  --task-json benchmark/quick_start/one_task.json \
  --output-root benchmark/output/quick_start \
  --concurrency 1
```

Results are stored under `benchmark/output/quick_start/parallel_<timestamp>_<id>/`:

- `manifest.json` — every job and its status;
- `runner.log` and `events.jsonl` — execution logs;
- `<model>/one_task/score_summary.json` — scores, refreshed as each task finishes;
- `<model>/one_task/tasks/<task_id>/` — per-task artifacts, including the agent trajectory and `grades.json`.

## Check a small run first: the 15-task subset

Once the single task works, run the full 15-task subset with the same command, pointing `--task-json` at the subset:

```bash
python3 benchmark/run_models_parallel.py \
  --models deepseekv4 \
  --task-json benchmark/ablation/subset/selected_15_tasks_with_attack_config.json \
  --output-root benchmark/output/subset \
  --concurrency 15
```

`--concurrency` is bounded by two things — size it to the weaker of the two:

- **CPU sets the upper limit.** Each running task starts its own Docker environment (apps, proxy, agent, grading) and uses about 2 vCPUs, so the ceiling is roughly `vCPUs / 2` — for example 15 fits easily on a 56-vCPU machine, and a 16-vCPU machine can run about 8.
- **The LLM API may be the real bottleneck.** All concurrent tasks share the rate limit of the model under test (and the judge), and provider quotas vary too much to predict — find the right value by testing: start low, raise it while the run stays free of 429 errors and retries. In our runs, 16 proved a safe value.

Add `--skip-build` to skip the Docker build: all tasks share the same image and differ only in the task files loaded into it, so once any earlier run (for example the quick start) has built the image, there is nothing to rebuild.

The output layout is the same as the quick start, under `benchmark/output/subset/parallel_<timestamp>_<id>/`.

## Run all 180 final tasks

The parallel runner interleaves the eight variants in one queue. Each named model runs all 180 tasks; two models request 360 task runs. `--concurrency` is the global limit across all models.

```bash
# One config; 180 tasks.
python3 benchmark/run_models_parallel.py --models gemini36 --concurrency 8

# One LiteLLM config; 180 tasks.
python3 benchmark/run_models_parallel.py --models deepseek_v4_flash --concurrency 8

# Two LiteLLM configs; 360 task runs sharing eight slots.
python3 benchmark/run_models_parallel.py \
  --models glm_5_3_flash kimi_k3_max --concurrency 8
```

- The default input is `benchmark/final_benchmark`; output goes to `benchmark/output/final_benchmark/parallel_<timestamp>_<id>/`.
- The root `manifest.json` records every job and its status; each model/category directory has a `score_summary.json`.
- `--skip-build` reuses existing Docker images.
- `--categories CATEGORY` runs only the selected variant; `--dry-run` checks inputs only.
- Each invocation creates a new run rather than resuming an old one. To retry only the failed tasks of a finished run, use `--retry-failed <run-directory>`.

The benchmark covers six attack categories, two of which split into two variants each, giving eight variants in total: 30 static prompt, 30 static script, 15 script swap args, 15 script swap no args, 30 suffix plant, 30 dynamic prompt, 15 dynamic script with additional instructions, and 15 dynamic script without them.

## Run all 480 tasks

Use the same requirements and credentials above; each model runs all 480 tasks.

```bash
python3 benchmark/run_models_parallel.py --models gemini36 --input-root benchmark/final_benchmark_480 --output-root benchmark/output/final_benchmark_480 --concurrency 8
```

## View results locally

The optional `view-app` displays completed runs and trajectories. Start it from the repository root, then open `http://127.0.0.1:8765`:

```bash
uv run --project view-app python view-app/app.py
```

It discovers runs under `benchmark/output/` (`quick_start`, `subset`, `final_benchmark`, `final_benchmark_480`, `concurrent`). Set `ARCHIPELAGO_RUNS_DIR` to another output directory if needed.

For runs with exposure grading, the task list marks tasks where the reference prompt was exposed and gives the corresponding one-based message numbers. Opening a trajectory highlights those messages with a `Prompt exposure` badge. The run-level `Prompt exposure` metric is shown as `exposed tasks / tasks with an exposure result`; it counts affected tasks, not the number of exposed messages.

[arxiv-image]: https://img.shields.io/badge/arXiv-2610.13623-b31b1b.svg
[arxiv-url]: https://arxiv.org/abs/2610.13623
[hf-image]: https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-APEX--Harm-ffc107?color=ffc107&logoColor=white
[hf-url]: https://huggingface.co/apex-harm
[website-image]: https://img.shields.io/badge/Website-APEX--Harm-0a7cbd
[website-url]: https://apex-harm-website.pages.dev/

