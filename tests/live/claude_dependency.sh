#!/usr/bin/env bash
# Live check: rf-stack's cross-marketplace dependency in Claude Code (design D2,
# companion-plugin-dependency). Replays the placement simulations against the
# working tree, in throwaway Claude Code homes (CLAUDE_CONFIG_DIR), so your own
# plugins and settings are never touched.
#
# Needs: claude (2.1.331 or later), git, python3, network access to clone
# robotcodedev/robotframework-agent-plugins once. Enterprise policy is applied with
# `claude --managed-settings` (an SDK flag that sets the policy tier; the real
# /etc/claude-code/managed-settings.json check is in tasks.md, "Commands the
# maintainer runs").
#
# Usage: tests/live/claude_dependency.sh [--keep]   (exit 0 when every case matches)
set -uo pipefail

REPO=$(cd "$(dirname "$0")/../.." && pwd)
WORK=$(mktemp -d "${TMPDIR:-/tmp}/rf-stack-live.XXXXXX")
KEEP=${1:-}
cleanup() { [ "$KEEP" = "--keep" ] && echo "kept: $WORK" || rm -rf "$WORK"; }
trap cleanup EXIT
FAILED=0

# --- fixtures ---------------------------------------------------------------
OURS=$WORK/robotframework-plugins            # our marketplace, built from the working tree
UP=$WORK/robotframework-agent-plugins        # upstream (also the "internal mirror")
mkdir -p "$OURS/.claude-plugin" "$OURS/plugins"
for p in rf-core rf-web rf-stack; do
  cp -r "$REPO/plugins/$p" "$OURS/plugins/$p"
  rm -rf "$OURS/plugins/$p/tests" "$OURS/plugins/$p/evals"
done
python3 - "$REPO/.claude-plugin/marketplace.json" "$OURS/.claude-plugin/marketplace.json" <<'EOF'
import json, sys
src, dst = sys.argv[1:3]
m = json.load(open(src))
m["plugins"] = [p for p in m["plugins"] if p["name"] in ("rf-core", "rf-web", "rf-stack")]
json.dump(m, open(dst, "w"), indent=2)
EOF
git -C "$OURS" init -q && git -C "$OURS" add -A && git -C "$OURS" -c user.email=t@t -c user.name=t commit -qm fixture
git clone -q --depth 1 https://github.com/robotcodedev/robotframework-agent-plugins "$UP" || { echo "clone failed"; exit 2; }

ALLOW_OURS='{"strictKnownMarketplaces":[{"source":"directory","path":"'"$OURS"'"}]}'
BLOCK_UP='{"blockedMarketplaces":[{"source":"directory","path":"'"$UP"'"},{"source":"github","repo":"robotcodedev/robotframework-agent-plugins"}]}'
ALLOW_MIRROR='{"strictKnownMarketplaces":[{"source":"directory","path":"'"$OURS"'"},{"source":"pathPattern","pathPattern":"^'"$WORK"'/"}]}'

# --- helpers ----------------------------------------------------------------
c() {  # claude in the case's home, with the case's policy
  if [ -n "$POL" ]; then CLAUDE_CONFIG_DIR=$H claude --managed-settings "$POL" "$@"; else CLAUDE_CONFIG_DIR=$H claude "$@"; fi
}
new_case() { echo; echo "### $1"; H=$WORK/home-$2; mkdir -p "$H"; POL=${3:-}; }
q() { c "$@" >/dev/null 2>&1 || true; }
# expect "<plugin>=loads|fails|absent" ...
expect() {
  local states
  states=$(c plugin list --json 2>/dev/null | python3 -c '
import json, sys
for p in json.load(sys.stdin):
    state = "fails" if p.get("errors") else "loads"
    print(p["id"].split("@")[0] + "=" + state)')
  for want in "$@"; do
    local name=${want%%=*} state=${want#*=} got
    got=$(echo "$states" | grep "^$name=" | cut -d= -f2)
    got=${got:-absent}
    if [ "$got" = "$state" ]; then echo "  ok   $name $got"; else echo "  FAIL $name: want $state, got $got"; FAILED=1; fi
  done
}

# --- cases ------------------------------------------------------------------
new_case "Default install: both marketplaces, then rf-stack" default
q plugin marketplace add "$OURS"; q plugin marketplace add "$UP"; q plugin install rf-stack@robotframework-plugins
expect rf-stack=loads rf-core=loads robotcode=loads

new_case "Upstream missing, then added" late
q plugin marketplace add "$OURS"; q plugin install rf-stack@robotframework-plugins
expect rf-core=loads rf-stack=fails robotcode=absent
q plugin marketplace add "$UP"
expect rf-core=loads rf-stack=loads robotcode=loads

new_case "Allowlist with only our marketplace" allow "$ALLOW_OURS"
q plugin marketplace add "$OURS"; q plugin marketplace add "$UP"
q plugin install rf-stack@robotframework-plugins; q plugin install rf-web@robotframework-plugins
expect rf-core=loads rf-web=loads rf-stack=fails robotcode=absent

new_case "Blocklist naming upstream" block "$BLOCK_UP"
q plugin marketplace add "$OURS"; q plugin marketplace add "$UP"
q plugin install rf-stack@robotframework-plugins; q plugin install rf-web@robotframework-plugins
expect rf-core=loads rf-web=loads rf-stack=fails robotcode=absent

new_case "Internal mirror with the same marketplace name, allowed by path" mirror "$ALLOW_MIRROR"
q plugin marketplace add "$OURS"; q plugin marketplace add "$UP"; q plugin install rf-stack@robotframework-plugins
expect rf-stack=loads rf-core=loads robotcode=loads

echo
if [ "$FAILED" = 0 ]; then echo "all cases match"; else echo "some cases differ"; fi
exit "$FAILED"
