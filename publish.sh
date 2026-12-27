#!/bin/bash
# Run from your signed-in Terminal. Credentials stay in GitHub CLI's keyring.
set -euo pipefail
cd -- "$(dirname -- "$0")"
repo='Jigyasa3/Regulatory_wikis'
gh api user --jq .login >/dev/null
if [ "$(git remote get-url origin)" != "https://github.com/${repo}.git" ]; then
  echo 'Unexpected Git remote; stopping.' >&2
  exit 1
fi
git fetch origin
if git show-ref --verify --quiet refs/remotes/origin/main; then
  if ! git rev-parse --verify HEAD >/dev/null 2>&1; then
    echo 'The remote now has files. Ask Codex to synchronize them before publishing.' >&2
    exit 1
  fi
  if ! git merge-base --is-ancestor origin/main HEAD; then
    echo 'The remote has new changes. Ask Codex to synchronize them before publishing.' >&2
    exit 1
  fi
fi
account=$(gh api user --jq .login)
account_id=$(gh api user --jq .id)
git add .gitignore README.md config docs scripts sources templates tests publish.sh
if ! git diff --cached --quiet; then
  git -c user.name="$account" -c user.email="${account_id}+${account}@users.noreply.github.com" \
    commit -m 'Add GEMs wiki article and manual Word converter'
fi
git -c credential.helper= -c 'credential.helper=!gh auth git-credential' \
  push origin HEAD:main
if gh api "repos/$repo/pages" --silent 2>/dev/null; then
  gh api --method PUT "repos/$repo/pages" -f build_type=legacy \
    -f 'source[branch]=main' -f 'source[path]=/docs' --silent
else
  gh api --method POST "repos/$repo/pages" -f build_type=legacy \
    -f 'source[branch]=main' -f 'source[path]=/docs' --silent
fi
gh api "repos/$repo/pages" --jq '"Pages configured: " + .html_url'
echo 'Upload complete. The first Pages deployment may take a few minutes.'
