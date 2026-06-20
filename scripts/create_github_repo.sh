#!/usr/bin/env bash
# Create kunusa/openfacturacion19 on GitHub and push branches.
# Requires: GitHub CLI (gh) authenticated as kunusa, or create the empty repo manually first.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REMOTE="git@github.com:kunusa/openfacturacion19.git"

if ! git -C "$REPO_ROOT" remote get-url origin >/dev/null 2>&1; then
  git -C "$REPO_ROOT" remote add origin "$REMOTE"
fi

if command -v gh >/dev/null 2>&1; then
  gh repo create kunusa/openfacturacion19 --public --source="$REPO_ROOT" --remote=origin || true
else
  echo "Create empty repo at https://github.com/new named openfacturacion19 under kunusa"
  echo "Then run: git push -u origin 17.0-baseline && git push -u origin 19.0"
fi

git -C "$REPO_ROOT" push -u origin 17.0-baseline
git -C "$REPO_ROOT" push -u origin 19.0
