#!/bin/bash
set -u
git config user.email ci@example.com
git config user.name ci
echo "== g_run start $(date -u +%FT%TZ)"
xvfb-run -a -s "-screen 0 1366x1000x24" python3 -u g_solve.py >> out_g0101.txt 2>&1 || true
echo "== g_run done $(date -u +%FT%TZ)" >> out_g0101.txt
git add -A out_g0101.txt resp_g0101_*.json 2>/dev/null || true
git commit -q -m "g0101 out" 2>/dev/null || true
for i in 1 2 3; do git push -q origin HEAD:g0101 2>/dev/null && break; sleep 3; done
