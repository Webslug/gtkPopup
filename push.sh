#!/usr/bin/env bash
set -euo pipefail

# GitHub push helper.
# Usage:
#   ./push.sh
#   ./push.sh "your commit message"

WORK_DIR="${WORK_DIR:-/home/kim/projects/gtk}"
REPO_URL="${REPO_URL:-https://github.com/Webslug/gtkpopup.git}"
BRANCH="${BRANCH:-main}"

MSG="${1:-GTK Popup update $(date '+%Y-%m-%d %H:%M:%S')}"

cd "$WORK_DIR"

echo "[INFO] Working directory: $WORK_DIR"

# Mark this Apache-owned folder as safe for Git if needed.
git config --global --add safe.directory "$WORK_DIR" >/dev/null 2>&1 || true

# Initialise local Git repo if needed.
if [ ! -d .git ]; then
    echo "[INFO] Initialising Git repository..."
    git init
    git branch -M "$BRANCH"
fi

# Ensure origin points to the intended private GitHub repo.
if git remote get-url origin >/dev/null 2>&1; then
    git remote set-url origin "$REPO_URL"
else
    git remote add origin "$REPO_URL"
fi

echo "[INFO] Checking ignored files..."
git status --ignored --short

echo "[INFO] Staging files..."
git add -A

if git diff --cached --quiet; then
    echo "[INFO] Nothing new to commit."
else
    echo "[INFO] Committing: $MSG"
    git commit -m "$MSG"
fi

echo "[INFO] Pushing to GitHub..."
git push -u origin "$BRANCH"

echo "[DONE] GTK Popup has been pushed to GitHub."
