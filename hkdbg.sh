#!/bin/bash
{
python3 -u hk_dbg.py
echo "== dbg $(date -u +%FT%TZ) done"
} > out_dbg.txt 2>&1
git config user.email hk@example.com
git config user.name hk
git add out_dbg.txt || true
git commit -m outdbg || true
git push -f origin HEAD:refs/heads/hkdbg || true
