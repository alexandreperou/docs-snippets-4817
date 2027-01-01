#!/bin/bash
{
python3 -u hk_browser.py
echo "== chromeprobe $(date -u +%FT%TZ) done"
} > out_browser.txt 2>&1
git config user.email hk@example.com
git config user.name hk
git add out_browser.txt || true
git commit -m outbrowser || true
git push -f origin HEAD:refs/heads/hkres || true
