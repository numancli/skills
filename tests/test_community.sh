#!/usr/bin/env bash
# Runs community.py in a throwaway home with a fake claude CLI and local repositories (no network).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FAKE="$(mktemp -d)"
trap 'rm -rf "${FAKE}"' EXIT
export HOME="${FAKE}/home" COMMUNITY_REPO_BASE="file://${FAKE}/remote" PATH="${FAKE}/bin:${PATH}"
unset CLAUDE_CONFIG_DIR
mkdir -p "${HOME}" "${FAKE}/bin"
die() { echo "FAIL $*" >&2; exit 1; }

printf '#!/bin/sh\necho "$*" >> "%s/calls"\n' "${FAKE}" > "${FAKE}/bin/claude"
chmod +x "${FAKE}/bin/claude"
repo() { # repo NAME FILE...
  local dir="${FAKE}/remote/$1" f; shift
  for f in "$@"; do mkdir -p "$(dirname "${dir}/${f}")"; echo "${f}" > "${dir}/${f}"; done
  git -C "${dir}" init -q && git -C "${dir}" add -A
  git -C "${dir}" -c user.name=t -c user.email=t@example.com commit -qm x
}
repo ArnavPuri/designskills skills/poster/SKILL.md skills/poster/ref.md LICENSE
repo futurepitcher/claude-design-kit skills/audit.md skills/frontend-design.md skills/frontend-design-reference/color.md
repo howardz27/poster-generator-skill SKILL.md
repo ComposioHQ/awesome-claude-skills composio-skills/slack/SKILL.md file-organizer/SKILL.md

out="$("${ROOT}/community.py" --dry-run)"
[[ "${out}" == *"would install obra/superpowers"* ]] || die "--dry-run"
[[ ! -e "${HOME}/.claude" && ! -e "${FAKE}/calls" ]] || die "--dry-run changed something"
if "${ROOT}/community.py" --only no-such-skill 2>/dev/null; then die "unknown name accepted"; fi
echo "ok  --dry-run and bad names"

for name in arnavpuri design-intelligence poster-generator composio; do
  "${ROOT}/community.py" --only "${name}" >/dev/null || die "install ${name}"
done
S="${HOME}/.claude/skill-packs/plugins"
for f in designskills-arnavpuri/skills/poster/ref.md designskills-arnavpuri/LICENSE \
         design-intelligence-kit/skills/audit/SKILL.md design-intelligence-kit/skills/frontend-design/reference/color.md \
         poster-generator/skills/poster-generator/SKILL.md composio-apps/skills/slack/SKILL.md \
         composio-general/skills/file-organizer/SKILL.md; do
  [[ -f "${S}/${f}" ]] || die "missing ${f}"
done
[[ ! -e "${S}/composio-general/skills/slack" ]] || die "exclude ignored"
[[ -z "$(find "${S}" -name '.build-*' -o -name .git)" ]] || die "leftovers"
grep -q "plugin disable composio-apps@skill-packs" "${FAKE}/calls" || die "off pack left on"
if grep -q "plugin disable composio-general" "${FAKE}/calls"; then die "on pack turned off"; fi
echo "ok  packs are built, installed and switched"

echo '{"enabledPlugins": {"poster-generator@skill-packs": false}}' > "${HOME}/.claude/settings.json"
: > "${FAKE}/calls"
out="$("${ROOT}/community.py" --only poster-generator)"
[[ "${out}" == *"already installed"* ]] || die "re-run"
if grep -q "plugin install" "${FAKE}/calls"; then die "re-run reinstalled"; fi
echo "ok  re-run keeps existing plugins and their on/off state"

if "${ROOT}/community.py" --only purvanshi >/dev/null 2>&1; then die "failed clone reported as success"; fi
echo "ok  failures set the exit code"
