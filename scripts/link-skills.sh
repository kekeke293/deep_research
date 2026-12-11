#!/bin/sh
# Link one CLI to the checked-out skills. No package installs or model calls.
set -eu
case "${1:-}" in
  codex) dest="${CODEX_HOME:-$HOME/.codex}/skills" ;;
  claude-code) dest="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills" ;;
  *) echo "Usage: sh scripts/link-skills.sh codex|claude-code" >&2; exit 2 ;;
esac
repo=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd -P)
src="$repo/grove/$1"
for file in grove-insight/SKILL.md grove-insight/scripts/grove.py grove-insight/references/tree.md grove-search/SKILL.md grove-search/references/worker.md; do
  test -f "$src/$file" || { echo "Missing $src/$file" >&2; exit 1; }
done
# Link only the K10 skill resources, so discovery never scans the multi-platform repo.
k10="$dest/k10-issue-tree"
check_link() {
  if [ -L "$2" ]; then
    [ "$(readlink "$2")" = "$1" ] && return 0
  elif [ ! -e "$2" ]; then
    return 0
  fi
  echo "Existing path left untouched: $2" >&2
  exit 1
}
if [ -L "$k10" ] || { [ -e "$k10" ] && [ ! -d "$k10" ]; }; then
  echo "Existing path left untouched: $k10" >&2
  exit 1
fi
for file in SKILL.md references agents assets; do
  test -e "$repo/$file"
  check_link "$repo/$file" "$k10/$file"
done
for skill in grove-search grove-insight; do
  check_link "$src/$skill" "$dest/$skill"
done
mkdir -p "$k10"
for file in SKILL.md references agents assets; do
  if [ ! -L "$k10/$file" ]; then ln -s "$repo/$file" "$k10/$file"; fi
done
for skill in grove-search grove-insight; do
  if [ ! -L "$dest/$skill" ]; then ln -s "$src/$skill" "$dest/$skill"; fi
done
printf 'Linked k10-issue-tree, grove-search, grove-insight in %s\n' "$dest"
