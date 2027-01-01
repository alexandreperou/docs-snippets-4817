#!/bin/bash
{
echo "=== headless"; HEADFUL=0 python3 -u hk_dbg.py
echo "=== headful xvfb"; (command -v xvfb-run >/dev/null || (sudo apt-get update -qq && sudo apt-get install -y -qq xvfb)); HEADFUL=1 xvfb-run -a -s "-screen 0 1280x1400x24" python3 -u hk_dbg.py
echo "== dbg $(date -u +%FT%TZ) done"
} > out_dbg.txt 2>&1
git config user.email hk@example.com
git config user.name hk
git add out_dbg.txt || true
git commit -m outdbg || true
git push -f origin HEAD:refs/heads/hkdbg || true
