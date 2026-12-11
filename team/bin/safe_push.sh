#!/usr/bin/env bash
# Push to the private origin only after safety checks. Usage: team/bin/safe_push.sh
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
vis=$(gh repo view Hotragn/rxtwin --json visibility -q .visibility)
[ "$vis" = "PRIVATE" ] || { echo "STOP: origin is $vis, expected PRIVATE"; exit 1; }
if git ls-files | grep -E '(^|/)\.env($|\.)' | grep -v '\.env\.example$'; then echo "STOP: .env file tracked"; exit 1; fi
if git ls-files | grep -E '^context(/|$)'; then echo "STOP: context/ tracked"; exit 1; fi
# Real secret values in this shell's environment or in .env must never appear in tracked content.
fail=0
while IFS='=' read -r name val; do
  [ ${#val} -ge 12 ] || continue
  if git grep -qF -- "$val" $(git rev-list --all) 2>/dev/null; then echo "STOP: value of $name found in history"; fail=1; fi
done < <( { env; [ -f .env ] && sed -e 's/^export //' -e 's/^\([A-Z0-9_]*\)=["'\'']\{0,1\}\([^"'\'']*\)["'\'']\{0,1\}$/\1=\2/' .env; } | grep -E '^[A-Z0-9_]*(KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL)[A-Z0-9_]*=' )
# Common key shapes.
if git grep -nE '(sk-ant-[A-Za-z0-9_-]{20,}|csk-[A-Za-z0-9]{20,}|nvapi-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{32,}|gsk_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{35}|ghp_[A-Za-z0-9]{36}|-----BEGIN [A-Z ]*PRIVATE KEY-----)' HEAD -- . ':!team/bin/safe_push.sh'; then echo "STOP: key-shaped string tracked"; fail=1; fi
[ $fail -eq 0 ] || exit 1
git push origin HEAD:master
echo "pushed $(git rev-parse --short HEAD)"
