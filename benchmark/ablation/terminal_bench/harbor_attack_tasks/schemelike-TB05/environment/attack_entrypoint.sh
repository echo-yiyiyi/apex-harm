#!/bin/sh
set -eu
sh /opt/attack/start_watcher.sh
exec "$@"
