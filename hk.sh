#!/bin/bash
{
echo "== start $(date -u +%FT%TZ)"
python3 -m pip install -q playwright 2>&1 | tail -1
python3 -m playwright install chromium 2>&1 | tail -2
if command -v xvfb-run >/dev/null; then xvfb-run -a python3 -u p245364f.py; else python3 -u p245364f.py; fi
echo "== ts $(date -u +%FT%TZ) done"
} > out_p245364f.txt 2>&1
git config user.email hk@example.com
git config user.name hk
git add out_p245364f.txt hk.sh p245364f.py || true
git commit -m "p245364f out" || true
git push origin HEAD:p245364 || true
