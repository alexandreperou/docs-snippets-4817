#!/bin/bash
{
python3 k0101_probe.py
echo "== ts $(date -u +%FT%TZ) done"
} > out_k0101.txt 2>&1
git config user.email ci@example.com
git config user.name ci
git add out_k0101.txt
git commit -m "out k0101" || true
for i in 1 2 3; do git fetch origin k0101 && git rebase origin/k0101 && git push origin HEAD:k0101 && break; sleep 3; done
