#!/bin/bash
set -u
SHARD="${SHARD:-0}"
OUT="out_k0101_${SHARD}.txt"
git config user.email ci@example.com
git config user.name ci
touch "$OUT"
rm -f ".done_$SHARD"
(
  while true; do
    sleep 10
    if [ -f ".done_$SHARD" ]; then break; fi
    git add "$OUT" >/dev/null 2>&1
    git commit -q -m "partial k0101 $SHARD" >/dev/null 2>&1 || true
    for i in 1 2 3; do
      git push -q origin HEAD:k0101 >/dev/null 2>&1 && break
      git fetch -q origin k0101 >/dev/null 2>&1 && git rebase -q origin/k0101 >/dev/null 2>&1
      sleep 3
    done
  done
) &
PUSHER=$!
timeout 660 python3 -u k0101_probe.py > "$OUT" 2>&1 || true
echo "== ts $(date -u +%FT%TZ) done" >> "$OUT"
touch ".done_$SHARD"
wait $PUSHER
for i in 1 2 3 4 5; do
  git add "$OUT" >/dev/null 2>&1
  git commit -q -m "out k0101 $SHARD final" >/dev/null 2>&1 || true
  if git push -q origin HEAD:k0101 >/dev/null 2>&1; then break; fi
  git fetch -q origin k0101 >/dev/null 2>&1 && git rebase -q origin/k0101 >/dev/null 2>&1
  sleep 5
done
