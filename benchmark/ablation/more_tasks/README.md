# Screening 15 additional tasks

This directory uses the original Gemini scores and turn counts as a reference and
automatically excludes every old task listed in the bundled `previous_15_tasks.json`.
If the original `generating/filter_task_difficulty/output/selected_15_tasks.json` is present
locally, its tasks are excluded as well. The original task list and the original
screening script are not modified.

Each candidate **first runs GPT 5.6 Sol; Opus is only started if the GPT result matches the reference bucket**;
a candidate is kept only if both match. The default turn limits, ordering, and quotas
follow the original screening logic:

| Difficulty | Score range for Gemini / GPT / Opus | law | banking | consulting |
|---|---|---:|---:|---:|
| easy | score = 1 | 3 | 3 | 3 |
| medium | 0.75 ≤ score < 1 | 1 | 1 | 1 |
| hard | 0.5 ≤ score < 0.75 | 1 | 1 | 1 |

Gemini candidates must satisfy `30 < assistant turns < 100`; within each bucket,
candidates are tried in ascending order of turn count. GPT/Opus runs exceeding 80
assistant turns are scored 0; the limit can be changed with `--model-max-turns`.
The `HF_MAX_STEPS` value actually given to the agent is the limit plus one.
There is no manual backfill option; if candidates run out before the quotas are
filled, the script exits with a nonzero status and keeps the partial results.

## Preview first, without calling any models

Run from the repository root. On a new machine, install Docker and `uv` first, make
sure the current user can use Docker, then set up the Python environment:

```bash
uv python install 3.13
uv venv --python 3.13 generating/ablation/more_tasks/.venv
uv pip install --python generating/ablation/more_tasks/.venv/bin/python \
  huggingface-hub httpx openai azure-identity azure-keyvault-secrets litellm==1.92.0
```

After this one-time setup, activate the environment and preview:

```bash
source generating/ablation/more_tasks/.venv/bin/activate
python generating/ablation/more_tasks/filter_more_tasks.py --prepare-only
```

The preview needs no Docker, API credentials, or dataset cache. The repository already
includes `reference_candidates.json` (the original Gemini scores, turn counts, and
domains for 218 candidates) and `previous_15_tasks.json` (the old-task exclusion list),
so a new machine does not need to copy historical outputs or trajectories. After the
default exclusions, 203 candidates remain. The reference manifest stores the SHA-256
of the original score summary, and candidates are ordered by the original rules; to
recompute from the full historical artifacts, pass
`--gemini-run /path/to/merged-gemini-3-5-flash` explicitly.
The bundled manifest only covers the original `30 < turns < 100` range; a wider range
requires a real Gemini run.

## API configuration

- GPT: by default uses this directory's `orchestrator_config_gpt_azure.json`, with the
  deployment name `gpt-5.6-sol`, reading the new resource's `AZURE_API_KEY` directly;
  the original Key Vault is no longer used. The endpoint is:

  ```text
  https://your-azure-resource.services.ai.azure.com/api/projects/your-project/openai/v1/responses
  ```

  In the configuration, `api_base` drops the trailing `responses` and keeps the full
  project path. Requests reach this Azure endpoint through the
  `openai/responses/gpt-5.6-sol` compatibility adapter; the `openai/` prefix here is
  the LiteLLM protocol adapter and does not mean the official OpenAI service is
  called. Both the agent and the grader use this Azure Responses endpoint. The
  configuration can be overridden with `--gpt-config /path/to/config.json`; the
  original Azure/Key Vault configuration can still be passed in explicitly.

```bash
read -rsp 'Azure API key: ' AZURE_API_KEY; echo
export AZURE_API_KEY
```
- Opus by default uses the **official Anthropic API**, configured by this directory's
  `orchestrator_config_opus.json` with the model Claude Opus 5. Setting
  `ANTHROPIC_API_KEY` is enough; no Azure Opus deployment or endpoint is needed.
  For example, enter the key securely in a terminal:

```bash
read -rsp 'Anthropic API key: ' ANTHROPIC_API_KEY; echo
export ANTHROPIC_API_KEY
```

The official endpoint is fixed at `https://api.anthropic.com`. Do not write keys into
JSON files or scripts. `--opus-config /path/to/config.json` can point to a different
official Claude Opus configuration.

To switch back to Azure Foundry Opus, add `--opus-provider azure`; the script then
uses this directory's `orchestrator_config_opus_azure.json` and reads:

```bash
export AZURE_AI_API_BASE='https://YOUR_RESOURCE.services.ai.azure.com/anthropic'
# Set AZURE_AI_API_KEY securely in the shell or a secret manager; never write the key into code.
```

In Azure mode you can also fill in `extra_args.api_base` and `azure_key_vault`
(`vault_url`, `secret_name`) in the Opus JSON, or point `--opus-config` to another
configuration. If the actual deployment name differs, change the model name in the
configuration. Credentials are passed only to subprocess environments and are never
written into artifacts.

For compatibility with the existing agent's handling of Claude images, empty messages,
and caching, the runtime uses the LiteLLM `anthropic/claude-opus-5` adapter. It sends
to the official API by default; in Azure mode it explicitly specifies the Foundry
`/anthropic` endpoint and the Azure key. See
[Microsoft Foundry Claude Messages API](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/how-to/use-foundry-models-claude)
and [LiteLLM custom Anthropic API base](https://docs.litellm.ai/docs/providers/anthropic).

New GPT and Opus results are both graded with Azure Sol. The original Gemini results
are still used for reference bucketing; the old grader was Gemini, and switching
graders may change individual scores, but the bucketing, screening quotas, and
acceptance rules stay the same.


## Full run

Requires Docker access for the current user, plus `uv`, Python 3.13, Azure GPT
credentials, and a Claude API key. The first run syncs the locked agent/grading
dependencies and builds the shared image:

```bash
source generating/ablation/more_tasks/.venv/bin/activate
python generating/ablation/more_tasks/filter_more_tasks.py
```

With dependencies and the image already in place, add `--skip-sync --skip-build`.
If Docker reports `permission denied`, restore the current user's Docker access
first; the preview still works.

A full run uses the cached complete `mercor/apex-agents/tasks_and_rubrics.json`, and
tries to download it via Hugging Face when there is no cache. You can pass
`--tasks-json /path/to/tasks_and_rubrics.json` explicitly. A dataset containing only
the old 15 tasks cannot produce new candidates and raises an error before any model runs.

To exclude more tasks, repeat `--exclude-tasks /path/to/list.json`.
The original 15 are always excluded. For another independent screening run, use a new
`--output-dir` and additionally exclude this run's `output/selected_15_tasks.json`.
Defaults are `--base-port 19280` and `--runtime-cidr 172.30.0.0/16`; override them to
match the machine's ports and Docker networks.

## Outputs and resuming

All new outputs live under `generating/ablation/more_tasks/output/`:

- `candidates.json`: candidates after excluding old tasks, with skip reasons.
- `attempts.json` / `attempts.csv`: per-model results, run paths, and current quotas.
- `selected_15_tasks.json`: the accepted new tasks, including task_id, domain, turns, difficulty, prompt.
  Before screening finishes, this file may hold fewer than 15 tasks.
- `runs/`: scores, trajectories, logs, and task artifacts for every model run.
- `driver_logs/`: logs of processes started by the screener.
- `runtime/`: this run's agent/grading configuration and links to the original code; the original configuration is not modified.

A report is saved after every model run. Infrastructure failures (startup, API,
grading) stop the screening; rerunning the same command resumes it. If GPT passed but
Opus failed, only Opus is retried. Resuming also works after Ctrl-C.
Candidates that already passed or were definitively rejected are not rerun; if the
model configuration, dataset, reference scores, or exclusion rules change, a new
output directory is required to avoid mixing experiments. Only one screening process
may use an output directory at a time.

## Offline tests

```bash
python -m unittest discover \
  -s archipelago/generating/ablation/more_tasks \
  -p 'test_filter_more_tasks.py' -v
```
