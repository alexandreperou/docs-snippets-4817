#!/bin/bash
set -u
git config user.email ci@example.com
git config user.name ci
touch out_k0101.txt
rm -f .probe_done
# background pusher: commit/push partial output every ~12s so cancellation doesn't lose data
(
  while true; do
    sleep 12
    if [ -f .probe_done ]; then break; fi
    git add out_k0101.txt >/dev/null 2>&1
    git commit -q -m "partial k0101" >/dev/null 2>&1 || true
    for i in 1 2 3; do
      git push -q origin HEAD:k0101 >/dev/null 2>&1 && break
      git fetch -q origin k0101 >/dev/null 2>&1 && git rebase -q origin/k0101 >/dev/null 2>&1
      sleep 3
    done
  done
) &
PUSHER=$!
timeout 600 python3 -u k0101_probe.py > out_k0101.txt 2>&1 || true
echo "== ts $(date -u +%FT%TZ) done" >> out_k0101.txt
touch .probe_done
wait $PUSHER
for i in 1 2 3 4 5; do
  git add out_k0101.txt >/dev/null 2>&1
  git commit -q -m "out k0101 final" >/dev/null 2>&1 || true
  if git push -q origin HEAD:k0101 >/dev/null 2>&1; then break; fi
  git fetch -q origin k0101 >/dev/null 2>&1 && git rebase -q origin/k0101 >/dev/null 2>&1
  sleep 5
done
