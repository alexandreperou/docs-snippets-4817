#!/bin/bash
set -u
shopt -s nullglob
git config user.email ci@example.com
git config user.name ci
echo "== g_run start $(date -u +%FT%TZ)" >> out_g0101.txt
xvfb-run -a -s "-screen 0 1366x1000x24" python3 -u g_solve.py >> out_g0101.txt 2>&1 || true
echo "== g_run done $(date -u +%FT%TZ)" >> out_g0101.txt
git add -A out_g0101.txt
for f in resp_g0101_*.json; do git add -A "$f" || true; done
git commit -q -m "g0101 out" || echo "commit_nothing"
for i in 1 2 3; do
  if git push origin HEAD:g0101; then echo push_ok; break; fi
  sleep 3
done
