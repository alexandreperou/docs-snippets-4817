#!/bin/bash
set -u
OUT="out_k0103.txt"
git config user.email ci@example.com
git config user.name ci
touch "$OUT"
rm -f .done_k0103
(
  while true; do
    sleep 20
    if [ -f .done_k0103 ]; then break; fi
    git add "$OUT" >/dev/null 2>&1
    git commit -q -m "partial k0103" >/dev/null 2>&1 || true
    for i in 1 2 3; do
      git push -q origin HEAD:k0103 >/dev/null 2>&1 && break
      git fetch -q origin k0103 >/dev/null 2>&1 && git rebase -q origin/k0103 >/dev/null 2>&1
      sleep 3
    done
  done
) &
PUSHER=$!
python3 -m pip install --quiet playwright >/dev/null 2>&1 || true
timeout 480 xvfb-run -a python3 -u k0103_ts.py > "$OUT" 2>&1 || echo "RUN_EXIT $?" >> "$OUT"
echo "== ts $(date -u +%FT%TZ) done" >> "$OUT"
touch .done_k0103
wait $PUSHER
for i in 1 2 3 4 5; do
  git add "$OUT" .done_k0103 >/dev/null 2>&1
  git commit -q -m "out k0103 final" >/dev/null 2>&1 || true
  if git push -q origin HEAD:k0103 >/dev/null 2>&1; then break; fi
  git fetch -q origin k0103 >/dev/null 2>&1 && git rebase -q origin/k0103 >/dev/null 2>&1
  sleep 5
done
