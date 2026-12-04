#!/usr/bin/env bash
# ruff check over the repo's Python, with the rules in pyproject.toml. Fails when ruff is not installed.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
command -v ruff >/dev/null || { echo "ruff not found; install it with: uv tool install ruff" >&2; exit 1; }
cd "$ROOT" && ruff check --no-cache .
