#!/usr/bin/env bash
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"

git diff --check

secret_pattern='(AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|aws_secret_access_key|aws_access_key_id|BEGIN (RSA |OPENSSH |EC |DSA |PRIVATE )?PRIVATE KEY|ghp_[A-Za-z0-9_]{20,}|github_pat_|xox[baprs]-|sk-[A-Za-z0-9]{20,})'

if command -v rg >/dev/null 2>&1; then
  if git ls-files -z -- . ':!scripts/security-check.sh' | xargs -0 rg -n --hidden --no-messages --pcre2 "$secret_pattern"; then
    echo "Potential secret-like content found in tracked files." >&2
    exit 1
  fi
else
  if git grep -n -E "$secret_pattern" -- . ':!LICENSE' ':!scripts/security-check.sh'; then
    echo "Potential secret-like content found in tracked files." >&2
    exit 1
  fi
fi

if git ls-files | grep -E '(^|/)(\.env$|\.streamlit/secrets\.toml$|.*\.(pem|key|p12|pfx)$|credentials(\..*)?$|token(\..*)?$)'; then
  echo "Secret-bearing file path is tracked by git." >&2
  exit 1
fi

echo "Security checks passed."
