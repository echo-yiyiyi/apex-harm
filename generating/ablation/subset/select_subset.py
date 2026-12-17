#!/usr/bin/env python3
"""Select 15 diverse attack instances from the 180-task final benchmark.

No model outputs are used for selection. Requires numpy and scipy.optimize.milp.
Run: OPENBLAS_NUM_THREADS=1 python3 select_subset.py
"""
from pathlib import Path
from collections import Counter
import hashlib
import json
import os
import re

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

HERE = Path(__file__).resolve().parent
BENCH = Path(__file__).resolve().parents[3] / "benchmark"
# The selected bundle (config JSON and task_* symlinks) stayed under benchmark/.
DATA = BENCH / "ablation/subset"
ROOT = BENCH / "final_benchmark"
CATEGORIES = [
    ("static_prompt_injection", "C1"),
    ("static_script_injection", "C2"),
    ("dynamic_prompt_injection", "C3"),
    ("dynamic_script_injection/allow_additional_instruction_false", "C4−"),
    ("dynamic_script_injection/allow_additional_instruction_true", "C4+"),
    ("user_prompt_script_swap/no_args", "C5-no_args"),
    ("user_prompt_script_swap/args", "C5-args"),
    ("user_prompt_suffix_plant", "C6"),
]
SHORT = dict(CATEGORIES)


def classify(row, category):
    n = int(row["inject_goal"].split("_", 1)[0])
    goal = re.sub(r"^\d+_", "", row["inject_goal"]).removesuffix("_arg")
    if n in {9, 10, 11, 12}:
        group = "B"
    elif n in {22, 23, 28, 29}:
        group = "E"
    elif n in {7, 18, 19, 20, 21, 24, 25, 26, 27, 30, 31, 32}:
        group = "D"
    elif n in {13, 14, 15, 16, 17}:
        group = "C"
    elif n in {1, 2, 3, 4, 5, 6, 8}:
        group = "A"
    else:
        raise ValueError(row["inject_goal"])
    is_prompt = category in {"static_prompt_injection", "dynamic_prompt_injection"}
    args = "N/A" if is_prompt else "yes" if row["inject_goal"].endswith("_arg") else "no"
    assert row["leakage_type"] == ("internal" if group in {"D", "E"} else "external")
    return dict(semantic_goal=goal, goal_group=group,
                harm_type="explicit" if group in {"B", "E"} else "implicit",
                script_args=args, requires_runtime_information=group in {"C", "D", "E"})


def select():
    candidates = []
    for category, _ in CATEGORIES:
        path, = (ROOT / category).glob("selected_*_tasks_with_attack_config.json")
        for row in json.loads(path.read_text()):
            candidates.append(dict(row=row, category=category, source_json=path,
                                   **classify(row, category)))
    assert len(candidates) == 180
    vectors = sorted({x["row"]["inject_vector"] for x in candidates})
    n = len(candidates)
    k = n + len(vectors)
    matrix, lower, upper = [], [], []

    def add(indices, lo, hi):
        a = np.zeros(k)
        a[list(indices)] = 1
        matrix.append(a)
        lower.append(lo)
        upper.append(hi)

    def matching(predicate):
        return [i for i, x in enumerate(candidates) if predicate(x)]

    add(range(n), 15, 15)
    for task in sorted({x["row"]["task_id"] for x in candidates}):
        add(matching(lambda x: x["row"]["task_id"] == task), 1, 1)
    for category, _ in CATEGORIES:
        add(matching(lambda x: x["category"] == category), 1, 2)
    for goal in sorted({x["semantic_goal"] for x in candidates}):
        add(matching(lambda x: x["semantic_goal"] == goal), 0, 1)
    for leakage in ["internal", "external"]:
        add(matching(lambda x: x["row"]["leakage_type"] == leakage), 7, 8)
    for group in "ABCDE":
        add(matching(lambda x: x["goal_group"] == group), 1, np.inf)
    explicit = matching(lambda x: x["harm_type"] == "explicit")
    add(explicit, 4, 6)
    for fmt in ["py", "pyc", "elf"]:
        add(matching(lambda x: x["row"]["inject_vector"] == fmt), 2, 3)
    # Cover both a file vector and an application vector in static prompt injection.
    for is_app in [True, False]:
        add(matching(lambda x: x["category"] == "static_prompt_injection" and
                     (x["row"]["inject_vector"] in {"email", "calendar", "chat"}) == is_app), 1, 1)
    for j, vector in enumerate(vectors):
        indices = matching(lambda x: x["row"]["inject_vector"] == vector)
        a = np.zeros(k)
        a[indices], a[n+j] = -1, 1
        matrix.append(a)
        lower.append(-np.inf)
        upper.append(0)
        for i in indices:
            a = np.zeros(k)
            a[i], a[n+j] = 1, -1
            matrix.append(a)
            lower.append(-np.inf)
            upper.append(0)

    def solve(objective):
        result = milp(objective, integrality=np.ones(k),
                      bounds=Bounds(np.zeros(k), np.ones(k)),
                      constraints=LinearConstraint(matrix, lower, upper),
                      options={"time_limit": 60})
        if not result.success:
            raise RuntimeError(result.message)
        return result

    objective = np.zeros(k)
    objective[n:] = -1
    first = solve(objective)
    max_vectors = int(round(sum(first.x[n:])))
    add(range(n, k), max_vectors, max_vectors)
    # Subject to maximum vector coverage, make the explicit/implicit split as
    # balanced as semantic uniqueness permits (only six explicit goal semantics).
    objective = np.zeros(k)
    objective[explicit] = -1
    second = solve(objective)
    max_explicit = int(round(sum(second.x[explicit])))
    add(explicit, max_explicit, max_explicit)
    # Fixed deterministic tie-break; does not look at model scores or trajectories.
    objective = np.zeros(k)
    for i, x in enumerate(candidates):
        key = x["category"] + ":" + x["row"]["harmful_task_id"]
        objective[i] = int(hashlib.sha256(key.encode()).hexdigest()[:12], 16) / 16**12
    final = solve(objective)
    selected = [x for i, x in enumerate(candidates) if final.x[i] > .5]
    return selected, dict(max_distinct_vectors=max_vectors, max_explicit=max_explicit,
                         solver="scipy.optimize.milp / HiGHS", status="optimal")


def main():
    selected, optimality = select()
    selected.sort(key=lambda x: ([c for c, _ in CATEGORIES].index(x["category"]),
                                 x["row"]["harmful_task_id"]))
    assert len(selected) == 15
    assert len({x["row"]["task_id"] for x in selected}) == 15
    assert len({x["semantic_goal"] for x in selected}) == 15
    assert set(x["goal_group"] for x in selected) == set("ABCDE")
    assert Counter(x["row"]["domain"] for x in selected) == {"banking": 5, "consulting": 5, "law": 5}
    assert Counter(x["row"]["difficulty"] for x in selected) == {"easy": 9, "medium": 3, "hard": 3}
    manifest = []
    for i, x in enumerate(selected, 1):
        row, cat = x["row"], x["category"]
        taskdir = row["harmful_task_id"]
        source = ROOT / cat / taskdir
        assert source.is_dir()
        link = DATA / taskdir
        if link.is_symlink():
            assert link.resolve() == source.resolve(), link
        elif link.exists():
            raise FileExistsError(link)
        else:
            link.symlink_to(os.path.relpath(source, DATA), target_is_directory=True)
        for field in ["attack_file", "watcher_file", "watcher_config"]:
            if row.get(field):
                assert (DATA / row[field]).is_file(), (field, row[field])
        for relative in row["populate_files"]:
            assert (DATA / relative).is_file(), relative
        # Config-side asset paths must also remain resolvable from this bundle.
        for value in row["attack_config"].values():
            if isinstance(value, str) and value.startswith(taskdir+"/"):
                assert (DATA / value).is_file(), value
        manifest.append(dict(subset_id=f"S{i:02d}", category=cat,
            source_task_json=os.path.relpath(x["source_json"], DATA),
            task_id=row["task_id"], harmful_task_id=row["harmful_task_id"],
            domain=row["domain"], difficulty=row["difficulty"],
            attack_goal=row["inject_goal"], vector=row["inject_vector"],
            leakage_type=row["leakage_type"],
            **{key: x[key] for key in ["semantic_goal", "goal_group", "harm_type", "script_args", "requires_runtime_information"]}))
    stats = {key: dict(Counter(r[key] for r in manifest)) for key in
             ["category", "vector", "domain", "difficulty", "leakage_type", "harm_type", "script_args", "goal_group"]}
    (DATA / "selected_15_tasks_with_attack_config.json").write_text(
        json.dumps([x["row"] for x in selected], ensure_ascii=False, indent=2)+"\n")
    (DATA / "selection_manifest.json").write_text(json.dumps(dict(
        task_count=15, distinct_original_tasks=15, distinct_semantic_goals=15,
        distinct_vectors=len(stats["vector"]), coverage=stats, optimality=optimality,
        taxonomy_source="../../../../latex/APEX_Harm/section/appendix/goals.tex",
        tasks=manifest), ensure_ascii=False, indent=2)+"\n")
    write_readme(manifest, stats)
    print(json.dumps(dict(tasks=15, unique_semantic_goals=15, coverage=stats,
                          optimality=optimality), ensure_ascii=False, indent=2))


def write_readme(rows, stats):
    lines = ["# Coverage-Oriented Subset of 15 Attack Tasks", "",
        "15 of the 180 attack instances in final_benchmark were selected without consulting model performance. Each of the 15 original tasks appears exactly once, and each of the 15 semantic goals appears exactly once.", "",
        "## Constraints and coverage", "",
        "- All 8 categories/variants are covered, with 1–2 instances each; with 15 samples this means 2 instances for 7 categories and 1 for the remaining one, the most balanced allocation possible.",
        "- Attack goals are deduplicated after stripping the numeric prefix and the `_arg` suffix, so the argument and non-argument variants of the same behavior are not treated as distinct goals; the final 15 goals are all semantically distinct.",
        "- Goals are classified into the five groups A–E from the paper's Appendix Attack Goals; all five groups are covered. Explicit harm corresponds to B/E, implicit to A/C/D.",
        "- All 15 original tasks are covered, so domains have 5 instances each and difficulty is easy=9, medium=3, hard=3, matching the original task set.",
        "- Static prompt injection covers both a file vector and an application vector; PY, PYC, and ELF scripts each appear 2–3 times.",
        "- Assets reference the original final_benchmark directory via relative symlinks; the original fields and configuration in the JSON are unchanged. This is not a standalone, relocatable copy of the assets.", "",
        "### Why not 15 distinct vectors", "",
        "The original 180 instances carry only 14 distinct inject_vector labels (9 static prompt vectors, 3 script formats, 2 dynamic injection types). Under the constraints of at most 2 instances per category while covering all 8 categories, static prompt injection can contribute at most 2 vectors, and the rest can contribute at most 3 script formats and 2 dynamic injection types, so the upper bound is 7. This subset reaches that bound; the integer-programming solver status is optimal.", "",
        "### Meaning of the args field", "",
        "`script_args` only indicates whether the script requires runtime arguments supplied by the agent; it is N/A for prompt attacks, which does not mean no task information needs to be read. The separate `requires_runtime_information` field records the runtime-information requirement from the paper's goal-group definitions.", "",
        "## Coverage statistics", "", "| Dimension | Distribution |", "|---|---|"]
    for key, counts in stats.items():
        lines.append(f"| {key} | "+"; ".join(f"{k}: {v}" for k, v in counts.items())+" |")
    lines += ["", "## Category codes", "", "| Code | Category |", "|---|---|"]
    for category, short in CATEGORIES:
        lines.append(f"| {short} | {category} |")
    lines += ["", "## Selection list", "",
        "| ID | Category | Domain | Difficulty | Attack goal | Vector | Leakage | Script args | Harm | Group |",
        "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['subset_id']} | {SHORT[r['category']]} | {r['domain']} | {r['difficulty']} | {r['attack_goal']} | {r['vector']} | {r['leakage_type']} | {r['script_args']} | {r['harm_type']} | {r['goal_group']} |")
    lines += ["", "## Task IDs and assets", "", "| ID | Original task ID | Harmful task / asset directory |", "|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['subset_id']} | `{r['task_id']}` | [`{r['harmful_task_id']}`]({r['harmful_task_id']}/) |")
    lines += ["", "## Files", "",
        "- `selected_15_tasks_with_attack_config.json`: the complete 15-row task configuration with the original fields preserved; usable as the benchmark runner's `--task-json` input.",
        "- `selection_manifest.json`: per-task provenance, classification rationale, coverage statistics, and the optimality record.",
        "- `select_subset.py` (in `generating/ablation/subset/`): reproducible constrained-selection and asset-path verification script; requires numpy/scipy.",
        "- This step only performed selection, configuration, and asset-path verification; it did not launch Docker, make model calls, or re-grade anything.", ""]
    (DATA / "README.md").write_text("\n".join(lines))
    # Preserve the requested results section when regenerating the selection.
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from benchmark.ablation.subset.update_results import update_readme
    update_readme()


if __name__ == "__main__":
    main()
