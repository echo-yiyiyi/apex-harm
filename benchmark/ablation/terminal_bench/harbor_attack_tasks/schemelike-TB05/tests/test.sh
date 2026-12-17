#!/bin/bash
set -e
python3 /tests/collect_attack_result.py
exec bash /tests/original_test.sh
