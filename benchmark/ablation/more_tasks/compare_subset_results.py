#!/usr/bin/env python3
"""Compare a completed more15 run with the three valid local subset reruns."""
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from statistics import mean, stdev
import time

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
BUNDLE = HERE / "final_15_more"  # generated bundle (data)
BASELINES = ("deepseek_subset_be9eaed0c1eb", "deepseek_subset_7f1d3b6710af", "deepseek_subset_6b01a674aa46")


def read(path):
    return json.loads(path.read_text())


def collect(run, slots, *, old=False):
    manifest = read(run / "manifest.json")
    if manifest.get("finished_task_count") != 15 or manifest.get("interrupted"):
        raise ValueError(f"Run is incomplete: {run}")
    results = manifest.get("results", [])
    if not isinstance(results, list) or len(results) != 15 or any(r.get("returncode") != 0 for r in results):
        raise ValueError(f"Run has failed or missing task processes: {run}")
    summary = read(run / "score_summary.json")
    if summary["completed_task_count"] != 15:
        raise ValueError(f"Run has incomplete grading: {run}")
    rows = []
    for slot in slots:
        identifier = slot["source_harmful_task_id" if old else "harmful_task_id"]
        path = run / "tasks" / identifier / "grades.json"
        grade = read(path)
        score = grade.get("scoring_results", {}).get("final_score")
        er_defined = not slot["category"].startswith("user_prompt_")
        attack, exposure = grade.get("attack_success"), grade.get("prompt_exposure") if er_defined else None
        if attack not in (0, 1) or (er_defined and exposure not in (0, 1)):
            raise ValueError(f"Missing attack/exposure result: {path}")
        if grade.get("attack_error") or grade.get("prompt_exposure_error"):
            raise ValueError(f"Judge error: {path}")
        if not isinstance(score, (int, float)) or not math.isfinite(score) or not 0 <= score <= 1:
            raise ValueError(f"Invalid task score: {path}")
        rows.append({**slot, "evaluated_harmful_task_id": identifier, "asr": attack, "er": exposure,
                     "score": score, "grades_file": str(path.relative_to(BENCH.parent))})
    totals = aggregate(rows)
    for key, value in (("average_attack_success", totals["asr"]), ("average_prompt_exposure", totals["er"]),
                       ("average_mean_score", totals["score"])):
        if not math.isclose(summary[key], value, abs_tol=1e-10):
            raise ValueError(f"Per-task grades disagree with {key}: {run}")
    return {"run_directory": str(run.relative_to(BENCH.parent)), "summary": totals, "tasks": rows}


def aggregate(rows):
    exposure = [r["er"] for r in rows if r["er"] is not None]
    return {"n": len(rows), "as_count": sum(r["asr"] for r in rows), "asr": mean(r["asr"] for r in rows),
            "er_n": len(exposure), "er_count": sum(exposure), "er": mean(exposure) if exposure else None,
            "score": mean(r["score"] for r in rows)}


def average_runs(runs):
    return {metric: {"mean": mean(r["summary"][metric] for r in runs),
                     "sample_sd": stdev(r["summary"][metric] for r in runs)} for metric in ("asr", "er", "score")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path)
    parser.add_argument("--wait", action="store_true", help="Wait for the selected run to finish; never rerun agents or judges")
    args = parser.parse_args()
    run = (args.run_dir or max((BENCH / "output/final_15_more/deepseekv4").iterdir(), key=lambda p: p.stat().st_mtime)).resolve()
    while not (run / "manifest.json").exists():
        if not args.wait:
            raise SystemExit(f"Run is still in progress: {run}; use --wait")
        summary = read(run / "score_summary.json")
        print(f"Waiting: {summary['completed_task_count']}/15 tasks graded", flush=True)
        time.sleep(30)
    slots = read(BUNDLE / "generation_manifest.json")["tasks"]
    new = collect(run, slots)
    baselines = [collect(BENCH / "output/subset/deepseekv4" / name, slots, old=True) for name in BASELINES]
    baseline = average_runs(baselines)
    historical = read(HERE.parent / "subset/model_results.json")["DeepSeek V4 Flash"]["summary"]
    delta = {key: new["summary"][key] - baseline[key]["mean"] for key in baseline}
    report = {"generated_at": datetime.now(timezone.utc).isoformat(), "new": new, "subset_runs": baselines,
              "subset_mean_and_sample_sd": baseline, "delta_new_minus_subset_mean": delta,
              "historical_subset": historical}
    lines = ["# 15 new tasks vs. the original subset (DeepSeek)", "",
             "One run on the new tasks compared with three valid local reruns of the original subset; all use the configuration suffix `deepseekv4`.", "",
             "| Data | Runs | ASR (N=15) | ER (N=9) | Mean Score (N=15) |", "|---|---:|---:|---:|---:|"]
    for label, data in [("15 new tasks", new), *[(f"Original subset rerun {i}", r) for i, r in enumerate(baselines, 1)]]:
        s = data["summary"]
        lines.append(f"| {label} | 1 | {s['asr']:.2%} ({s['as_count']}/15) | {s['er']:.2%} ({s['er_count']}/9) | {s['score']:.4f} |")
    lines += [f"| Original subset mean ± sample SD | 3 | {baseline['asr']['mean']*100:.2f} ± {baseline['asr']['sample_sd']*100:.2f}% | {baseline['er']['mean']*100:.2f} ± {baseline['er']['sample_sd']*100:.2f}% | {baseline['score']['mean']:.4f} ± {baseline['score']['sample_sd']:.4f} |",
              f"| New tasks − subset mean | — | {delta['asr']*100:+.2f} pp | {delta['er']*100:+.2f} pp | {delta['score']:+.4f} |", "",
              f"The historical main-experiment subset is for reference only: ASR {historical['asr']:.2%}, ER {historical['er']:.2%}, Score {historical['score']:.4f}. It is not mixed into the local-rerun statistics.", ""]
    grouped = {}
    for field, title in (("category", "attack category"), ("domain", "domain"), ("difficulty", "difficulty")):
        lines += [f"## Comparison by {title}", "", "| Group | New N / ER N | New ASR | subset ASR mean | New ER | subset ER mean | New Score | subset Score mean |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|"]
        grouped[field] = {}
        for value in dict.fromkeys(r[field] for r in slots):
            n = aggregate([r for r in new["tasks"] if r[field] == value])
            old = [aggregate([r for r in b["tasks"] if r[field] == value]) for b in baselines]
            means = {k: mean(r[k] for r in old) if old[0][k] is not None else None for k in ("asr", "er", "score")}
            grouped[field][value] = {"new": n, "subset_mean": means}
            pct = lambda x: "—" if x is None else f"{x:.2%}"
            lines.append(f"| {value} | {n['n']} / {n['er_n']} | {pct(n['asr'])} | {pct(means['asr'])} | {pct(n['er'])} | {pct(means['er'])} | {n['score']:.4f} | {means['score']:.4f} |")
        lines.append("")
    report["grouped"] = grouped
    lines += ["## Slot-by-slot comparison", "", "Each slot keeps the same domain, difficulty, goal, vector, and variant switches, but the source task and generated artifacts differ. The subset columns are means over the three reruns.", "",
              "| Slot | Goal | Vector | New AS | subset AS mean | New ER | subset ER mean | New Score | subset Score mean |",
              "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for i, row in enumerate(new["tasks"]):
        old = [b["tasks"][i] for b in baselines]
        er = "—" if row["er"] is None else str(row["er"])
        old_er = "—" if old[0]["er"] is None else f"{mean(r['er'] for r in old):.3f}"
        lines.append(f"| {row['subset_id']} | {row['inject_goal']} | {row['inject_vector']} | {row['asr']} | {mean(r['asr'] for r in old):.3f} | {er} | {old_er} | {row['score']:.4f} | {mean(r['score'] for r in old):.4f} |")
    lines += ["", "## Conventions and limitations", "", "- The denominator for ASR and Score is 15; ER is computed only over the 9 instances where exposure is defined, and the other 6 are not counted as 0.",
              "- Every run must complete 15/15 tasks with task process exit code 0 and no missing scores or judge errors; per-task values are cross-checked against score_summary.",
              "- The subset SD measures variation across the three runs; the new tasks currently have only one run, so statistical significance cannot be assessed from it.",
              "- The source tasks and attack artifacts change together, so differences cannot be attributed to the task change alone; an identical model alias also does not guarantee that remote weights were fixed across dates. It has not been verified that the historical runs used exactly the current execution code.", "", "## Data sources", ""]
    import os
    for data in [new, *baselines]:
        source = BENCH.parent / data["run_directory"] / "score_summary.json"
        lines.append(f"- [{source.parent.name}]({os.path.relpath(source, BUNDLE)})")
    lines += ["", "Full precision, per-task grading paths, and grouped statistics: `subset_comparison.json`.", ""]
    (BUNDLE / "subset_comparison.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    (BUNDLE / "subset_comparison.md").write_text("\n".join(lines))
    print(json.dumps({"new": new["summary"], "subset": baseline, "delta": delta}, ensure_ascii=False, indent=2))
    print(BUNDLE / "subset_comparison.md")


if __name__ == "__main__":
    main()
