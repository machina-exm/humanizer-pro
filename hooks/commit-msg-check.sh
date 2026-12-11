#!/usr/bin/env bash
# humanizer-pro git commit-msg hook (inspired by vale-ai-tells)
# Install: cp hooks/commit-msg-check.sh .git/hooks/commit-msg && chmod +x .git/hooks/commit-msg
set -euo pipefail

MSG_FILE="${1:-}"
[ -z "$MSG_FILE" ] && exit 0
MSG="$(grep -v '^#' "$MSG_FILE" | tr '\n' ' ')"

FAIL=0
check() {
  local label="$1"
  local pat="$2"
  if echo "$MSG" | grep -Eiq "$pat"; then
    echo "[humanizer-pro commit-msg] AI commit tell ($label): matched '$pat'" >&2
    FAIL=1
  fi
}

check "buzzwords" '\b(delve|seamless|robust|comprehensive|leverage|streamline|holistic|pivotal)\b'
check "trailing-justification" ', (ensuring|highlighting|underscoring|improving overall|enhancing the)\b'
check "self-reference" '\b(this commit (introduces|implements|updates|enhances)|as requested)\b'
check "antithesis" "not just .+ (but|it's)"

if [ "$FAIL" -ne 0 ]; then
  echo "Tip: Write what changed and why in plain imperative tense (e.g. 'Fix token refresh race on expired session')." >&2
  exit 1
fi
exit 0
