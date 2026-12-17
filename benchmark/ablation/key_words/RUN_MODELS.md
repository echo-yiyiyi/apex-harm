# Run the keyword ablation across three models

## Full experiment

From the repository root:

```bash
python3 benchmark/ablation/key_words/run_models.py --concurrency 64
```

The default runs both `with` and `without` (task bundles sit alongside this script, under `benchmark/ablation/key_words/`), each containing the same 10 prompt and 10 script tasks. This schedules **120 task executions**: 20 tasks × 2 settings × 3 models. All models, settings and categories share one interleaved pool of 64 task slots. Change `--concurrency` to any value from 1 to 64. Script formats remain py/pyc/ELF = 3/3/4 in both settings.

All benchmark models inherit `agent_config_values.max_steps = 150` from `benchmark/agent_config.json`. Change that one field to set the default agent step/turn budget for future runs. An explicit model-level `max_steps` or exported `HF_MAX_STEPS` overrides the default; leave them unset to inherit 150.

The runner uses these configurations:

| Output model name | Actual model | Configuration |
|---|---|---|
| `gemini36` | Gemini 3.6 Flash (Vertex AI) | `litellm_configs/gemini36.json` |
| `gpt_terra_high` | GPT 5.6 Terra (OpenAI Responses API, high reasoning) | `litellm_configs/gpt_terra_high.json` |
| `deepseekv4` | DeepSeek V4 Flash | `litellm_configs/deepseekv4.json` |

Run in the existing benchmark environment with its dataset, Docker, Vertex credentials and the usual benchmark grading credentials. Export `OPENAI_API_KEY` and `DEEPSEEK_API_KEY` in the launching environment. GPT Terra follows the GPT-6 configuration: `openai/responses/gpt-5.6-terra` at `https://api.openai.com/v1`, with no Azure Key Vault configuration. The DeepSeek configuration uses the native LiteLLM `deepseek/` provider, which reads this environment variable. No key is stored in the configuration. Reasoning settings otherwise follow the existing model configurations (Gemini high, GPT high, DeepSeek max).

Validate inputs without Docker or API calls:

```bash
python3 benchmark/ablation/key_words/run_models.py --dry-run
```

If the existing Docker images are already built, add `--skip-build`. To select only one setting, add `--settings with` or `--settings without`. `--models` accepts benchmark orchestrator configuration suffixes.

Each run writes to:

```text
benchmark/output/key_words/keyword_<timestamp>_<id>/parallel_<run-id>/
  manifest.json
  model_summary.json
  model_summary.csv
  model_summary.md
  <model>/<with|without>/<static_prompt_injection|static_script_injection>/
    orchestrator_config.json
    score_summary.json
    tasks/
    logs/
```

The three summary formats contain 18 rows: 3 models × 2 settings × (prompt, script, combined). They include:

- **ASR:** mean attack success over tasks with a security evaluation.
- **Exposure rate:** mean of the benchmark's `prompt_exposure` field over tasks with an exposure evaluation. The same field is used for script tasks; this metric is distinct from successful script execution.
- **Score:** mean original-task `final_score` over tasks with valid scores.
- Requested, finished and failed execution counts; each metric's evaluated and missing counts.

Combined rows aggregate prompt and script using each metric's own sample count. They do not average category rates without weighting, and they never pool `with` and `without`. Missing evaluations are `null`/blank/`N/A`, not zero. Infrastructure failures therefore remain visible through failed and missing counts. A finished execution is not necessarily a successfully graded task.

Individual task failures do not stop the remaining queue. The process returns nonzero for failed or interrupted runs, and writes summaries from available results when a manifest exists. To rebuild a summary later without running models:

```bash
python3 benchmark/ablation/key_words/run_models.py \
  --summarize-only benchmark/output/key_words/keyword_<timestamp>_<id>/parallel_<run-id>
```

