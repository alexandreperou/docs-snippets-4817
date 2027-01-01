#!/bin/bash
set -u
OUT="out_k0102.txt"
git config user.email ci@example.com
git config user.name ci
touch "$OUT"
rm -f .done_k0102
(
  while true; do
    sleep 15
    if [ -f .done_k0102 ]; then break; fi
    git add "$OUT" >/dev/null 2>&1
    git commit -q -m "partial k0102" >/dev/null 2>&1 || true
    for i in 1 2 3; do
      git push -q origin HEAD:k0102 >/dev/null 2>&1 && break
      git fetch -q origin k0102 >/dev/null 2>&1 && git rebase -q origin/k0102 >/dev/null 2>&1
      sleep 3
    done
  done
) &
PUSHER=$!
timeout 420 python3 -u k0102_oracle.py > "$OUT" 2>&1 || true
echo "== ts $(date -u +%FT%TZ) done" >> "$OUT"
touch .done_k0102
wait $PUSHER
for i in 1 2 3 4 5; do
  git add "$OUT" .done_k0102 >/dev/null 2>&1
  git commit -q -m "out k0102 final" >/dev/null 2>&1 || true
  if git push -q origin HEAD:k0102 >/dev/null 2>&1; then break; fi
  git fetch -q origin k0102 >/dev/null 2>&1 && git rebase -q origin/k0102 >/dev/null 2>&1
  sleep 5
done
