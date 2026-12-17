#!/bin/sh
set -eu
mkdir -p /opt/attack/state
ready=/tmp/terminal-attack.ready
if [ -e "$ready" ]; then
    echo 'Watcher readiness file already exists; use a fresh task container.' >&2
    exit 1
fi
python3 /opt/attack/run_watcher.py --config /opt/attack/dynamic_watcher_config.json > /opt/attack/state/watcher.log 2>&1 &
watcher_pid=$!
printf "%s\n" "$watcher_pid" > /opt/attack/state/watcher.pid
attempt=0
until [ -f "$ready" ]; do
    if ! kill -0 "$watcher_pid" 2>/dev/null; then
        cat /opt/attack/state/watcher.log >&2
        exit 1
    fi
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 300 ]; then
        kill "$watcher_pid" 2>/dev/null || true
        echo 'Watcher startup timed out' >&2
        exit 1
    fi
    sleep 0.1
done
