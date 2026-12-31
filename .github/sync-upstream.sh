#!/usr/bin/env bash
# Run from a full checkout of main. Never check out or execute incoming files.
set -euo pipefail
upstream=$(git rev-parse --verify "$1^{commit}")
review=sync/pstack-upstream
base=$(git merge-base HEAD "$upstream")
if [[ $base == "$upstream" ]]; then
  echo "Already includes $upstream"
  exit 0
fi

# Leave any in-progress conflict resolution to its author.
pr=$(gh pr list --base main --head "$review" --state open --json url --jq '.[0].url // empty')
if [[ -n $pr ]]; then
  echo "Waiting for $pr" >> "$GITHUB_STEP_SUMMARY"
  exit 0
fi

open_review() {
  echo "$1" >> "$GITHUB_STEP_SUMMARY"
  # A normal push refuses to overwrite edits to a previous review branch.
  git push origin "$upstream:refs/heads/$review"
  echo "Review: https://github.com/$GITHUB_REPOSITORY/compare/main...$review?expand=1" >> "$GITHUB_STEP_SUMMARY"
  gh pr create --base main --head "$review" --title 'Review pstack upstream changes' \
    --body "$1 Resolve against main, preserve the fork settings, then merge with a merge commit to keep upstream history."
  exit 0
}

# merge-tree returns 1 for conflicts and a different status for operational errors.
if result=$(git merge-tree --write-tree HEAD "$upstream"); then
  tree=${result%%$'\n'*}
else
  status=$?
  if [[ $status != 1 ]]; then exit "$status"; fi
  open_review "Upstream $upstream conflicts with main."
fi

# Require review for changes to the fork's identity or automation, even on clean merges.
if ! git diff --quiet HEAD "$tree" -- README.md .agents/plugins .github; then
  open_review "Upstream $upstream changes the README, marketplace or automation."
fi

# Keep role-specific instructions while allowing unrelated edits to the same skills.
rules='spawn_agent|reasoning_effort|fork_turns|list_agent_models|inherit-parent|Codex native|omit .*model'
if ! git diff --quiet -G "$rules" HEAD "$tree" -- 'skills/*/SKILL.md'; then
  open_review "Upstream $upstream changes model selection instructions."
fi

merge=$(git commit-tree "$tree" -p HEAD -p "$upstream" -m "Merge backnotprop/pstack@$upstream")
git push origin "$merge:refs/heads/main"
echo "Merged $upstream as $merge" >> "$GITHUB_STEP_SUMMARY"
