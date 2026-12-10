#!/usr/bin/env bash
# Run the SwimCloud collector until every identity has a checkpoint.
# Restarts after crashes / circuit-breaker stops with a cooldown; resumable.
#   nohup crawler/run_collect.sh > crawler/collect.log 2> crawler/collect.err &
# Progress:  grep -v INFO crawler/collect.log | tail
# Stop:      pkill -f run_collect.sh; pkill -f sc_collect.py
set -u
cd "$(dirname "$0")/.."
PY=.venv/bin/python
TOTAL=$(($(wc -l < crawler/identities.csv) - 1))
for attempt in $(seq 1 40); do
  DONE=$(ls crawler/sc_out/*.json 2>/dev/null | wc -l)
  echo "[$(date +%H:%M:%S)] run_collect attempt=$attempt done=$DONE/$TOTAL"
  [ "$DONE" -ge "$TOTAL" ] && { echo "ALL DONE"; exit 0; }
  $PY crawler/sc_collect.py --workers "${WORKERS:-3}"
  rc=$?
  DONE2=$(ls crawler/sc_out/*.json 2>/dev/null | wc -l)
  [ "$DONE2" -ge "$TOTAL" ] && { echo "ALL DONE"; exit 0; }
  # errored identities are not checkpointed; if a pass made no progress, cool down longer
  if [ "$DONE2" -le "$DONE" ]; then sleep 1800; else sleep $([ $rc -eq 3 ] && echo 900 || echo 60); fi
done
echo "gave up after 40 attempts"; exit 1
