#!/usr/bin/env bash
# Upload an approved draft to YouTube and close its review issue: pipeline/approve.sh <draft-id> <issue> <video.mp4>
# Needs GH_TOKEN, MARKET and YT_* secrets in the environment. Used by `ok` replies and by auto_approve in config.json.
set -euo pipefail
DID="$1"; ISSUE="$2"; VIDEO="$3"
YT=$(python pipeline/youtube_upload.py "$VIDEO" "drafts/$DID/content.json" 2> >(tee /tmp/when.txt >&2))  # errors stay visible in the log
SYM=$(python -c "import json;print(json.load(open('drafts/$DID/content.json',encoding='utf-8'))['symbol'])")
echo "$(date +%F),$SYM,$MARKET,$YT" >> pipeline/history.csv
git config user.name "fairscope-bot" && git config user.email "actions@users.noreply.github.com"
git add pipeline/history.csv && git commit -qm "Scheduled $DID on YouTube"
for i in 1 2 3 4 5; do git pull -q --rebase --autostash && git push -q && break || sleep $((i*5)); done
gh issue comment "$ISSUE" --body "📺 Uploaded to YouTube: $YT — $(cat /tmp/when.txt)"
gh issue edit "$ISSUE" --remove-label waiting --add-label scheduled
gh issue close "$ISSUE"
