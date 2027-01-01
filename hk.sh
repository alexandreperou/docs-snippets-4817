#!/bin/bash
{
python3 hk_probe2.py
echo "== ts $(date -u +%FT%TZ) done"
} > out.txt 2>&1
git config user.email hk@example.com
git config user.name hk
git add out.txt cookies.txt 2>/dev/null || git add out.txt
git commit -m out || true
git push || true
