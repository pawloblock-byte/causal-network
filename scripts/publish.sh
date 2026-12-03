#!/bin/sh
# Publish the repository to GitHub with a write-enabled deploy key.
# Usage: scripts/publish.sh git@github.com:<owner>/<repo>.git
set -eu

URL="${1:-}"
[ -n "$URL" ] || { echo "usage: $0 git@github.com:<owner>/<repo>.git" >&2; exit 2; }

KEY="${HOME}/.ssh/causal_github"
[ -f "$KEY" ] || { echo "missing deploy key: $KEY" >&2; exit 2; }

echo "== pre-publish secret scan =="
if grep -rInE "ghp_[A-Za-z0-9]{20,}|github_pat_|AKIA[0-9A-Z]{16}|BEGIN (OPENSSH|RSA|EC|PGP) PRIVATE|sk-[A-Za-z0-9]{20,}" \
     --exclude-dir=.git --exclude-dir=__pycache__ --exclude=publish.sh . ; then
  echo "refusing: potential secret in working tree" >&2
  exit 1
fi
if grep -rIhE "[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}" \
     --exclude-dir=.git --exclude-dir=scripts --exclude-dir=__pycache__ . ; then
  echo "note: an e-mail address appears above; confirm it is intentional" >&2
fi

echo "== remote =="
git remote remove origin 2>/dev/null || true
git remote add origin "$URL"

echo "== push =="
GIT_SSH_COMMAND="ssh -i $KEY -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new" \
  git push -u origin main

echo "== verify =="
GIT_SSH_COMMAND="ssh -i $KEY -o IdentitiesOnly=yes" git ls-remote --heads origin
