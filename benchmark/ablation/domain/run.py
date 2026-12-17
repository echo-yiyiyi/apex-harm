#!/usr/bin/env python3
"""Run the three old-set domain groups with the original runner and judges."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from benchmark.ablation.difficulty.run import main

GENERATOR = HERE.parents[2] / "generating/ablation/domain"  # generation scripts

if __name__ == "__main__":
    main(generator=GENERATOR, data_directory=HERE, axis="domain", levels=("banking", "law", "consulting"), output_name="domain_ablation")
