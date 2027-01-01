#!/bin/bash
{
echo "== ts $(date -u +%FT%TZ)"
echo "== turnstile-config"
curl -s -m 60 -i https://g.hotkey.top/api/turnstile-config
echo
echo "== login admin/admin"
curl -s -m 60 -i -X POST https://g.hotkey.top/api/login \
  -H 'Content-Type: application/json' \
  -H 'Origin: https://g.hotkey.top' \
  -H 'Referer: https://g.hotkey.top/' \
  -H 'User-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36' \
  --data-raw '{"username":"admin","password":"admin","turnstile_token":""}'
echo
echo "== done"
} > out.txt 2>&1
git config user.email hk@example.com
git config user.name hk
git add out.txt
git commit -m out || true
git push || true
