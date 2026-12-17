#!/usr/bin/env bash
# Install agent-skills-kit into a project for Claude Code, GitHub Copilot, Codex, Antigravity.
#
# Usage: ./sync.sh <project-dir> [--stacks react,nestjs,docker,terraform,...] [--all] [--link] [--dry-run]
#   default: auto-detect stacks from manifests, Dockerfiles, IaC, CI and k8s files
#   --link: symlink instead of copy (local use only; symlinks break for teammates)
#   Kit skills/agents that are no longer selected are removed; other skills are not touched.
#
# Writes:
#   .agents/skills/<skill>/        Codex, Antigravity, Copilot (VS Code / CLI / cloud agent)
#   .claude/skills/<skill>/        Claude Code (Copilot may also read it; drop one dir if it lists duplicates)
#   .claude/agents/<agent>.md      Claude Code subagents
#   .github/agents/<agent>.agent.md  Copilot custom agents
#   AGENTS.md                      managed block between markers (rest of file kept)
#   CLAUDE.md                      ensures "@AGENTS.md" import line
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CORE_SKILLS=(orchestrator api-contract code-review)
FE_STACKS=(angular react)
BE_STACKS=(nestjs fastapi django)
LANG_STACKS=(typescript python)
OPS_STACKS=(docker docker-compose kubernetes helm terraform opentofu ansible
            github-actions gitlab-ci azure-pipelines argocd aws azure gcp observability)
ALL_STACKS=("${LANG_STACKS[@]}" "${FE_STACKS[@]}" "${BE_STACKS[@]}" "${OPS_STACKS[@]}")

usage() { sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }

[[ $# -ge 1 ]] || usage
DEST="$1"; shift
[[ -d "$DEST" ]] || { echo "error: $DEST is not a directory" >&2; exit 1; }
DEST="$(cd "$DEST" && pwd)"

STACKS=""; LINK=0; DRY=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --stacks) STACKS="${2:-}"; shift 2 ;;
    --all) STACKS="$(IFS=,; echo "${ALL_STACKS[*]}")"; shift ;;
    --link) LINK=1; shift ;;
    --dry-run) DRY=1; shift ;;
    *) usage ;;
  esac
done

run() { if [[ $DRY -eq 1 ]]; then echo "[dry-run] $*"; else "$@"; fi; }
in_list() { local x="$1"; shift; [[ " $* " == *" $x "* ]]; }

# ---- detect stacks ----------------------------------------------------------
LIST="$(mktemp)"; trap 'rm -f "$LIST"' EXIT
find "$DEST" -maxdepth 6 \( -name node_modules -o -name .git -o -name .venv -o -name venv \
  -o -name .terraform -o -name .agents -o -name .claude -o -name dist -o -name build \) -prune \
  -o -type f -print > "$LIST" 2>/dev/null || true

has_name() { grep -qE "$1" "$LIST"; }                       # path regex
has_text() {                                                 # path regex, content regex
  local files; files="$(grep -E "$1" "$LIST" || true)"
  [[ -n "$files" ]] || return 1
  printf '%s\n' "$files" | tr '\n' '\0' | xargs -0 grep -lE "$2" 2>/dev/null | head -1 | grep -q .
}

PKG='/package\.json$'
PY='/(pyproject\.toml|requirements[^/]*\.txt|Pipfile)$'
YML='\.ya?ml$'
TF='\.(tf|tofu)$'

detect() {
  local f=()
  has_text "$PKG" '"@angular/core"'                && f+=(angular)
  has_text "$PKG" '"react"'                        && f+=(react)
  has_text "$PKG" '"@nestjs/core"'                 && f+=(nestjs)
  has_text "$PY"  '(^|[^a-z])fastapi'              && f+=(fastapi)
  has_text "$PY"  '(^|[^a-z])[Dd]jango'            && f+=(django)
  has_name '/tsconfig[^/]*\.json$'                 && f+=(typescript)
  has_name '/(pyproject\.toml|uv\.lock|setup\.py)$' && f+=(python)
  has_name '/(Dockerfile|Containerfile)[^/]*$'     && f+=(docker)
  has_name '/(docker-)?compose(\.[A-Za-z0-9_-]+)?\.ya?ml$' && f+=(docker-compose)
  has_name '/Chart\.yaml$'                         && f+=(helm)
  if has_name '/kustomization\.ya?ml$' || has_text "$YML" '^kind: *(Deployment|StatefulSet|DaemonSet|CronJob|Ingress)$'; then
    f+=(kubernetes)
  fi
  if has_name '\.tofu$' || has_text '/\.terraform\.lock\.hcl$' 'registry\.opentofu\.org'; then
    f+=(opentofu)
  elif has_name '\.tf$'; then
    f+=(terraform)
  fi
  if has_name '/ansible\.cfg$' || has_name '/roles/[^/]+/tasks/main\.ya?ml$' || has_text "$YML" 'ansible\.builtin\.'; then
    f+=(ansible)
  fi
  has_name '/\.github/workflows/[^/]+\.ya?ml$'     && f+=(github-actions)
  has_name '/\.gitlab-ci\.ya?ml$'                  && f+=(gitlab-ci)
  has_name '/(azure-pipelines[^/]*\.ya?ml|\.azure-pipelines/.*|\.azuredevops/.*\.ya?ml)$' && f+=(azure-pipelines)
  has_text "$YML" 'apiVersion: *argoproj\.io/'      && f+=(argocd)
  if has_text "$TF" 'hashicorp/aws|provider +"aws"' || has_name '/(cdk\.json|samconfig\.toml)$'; then f+=(aws); fi
  if has_text "$TF" 'hashicorp/azurerm|azure/azapi|provider +"azurerm"' || has_name '\.bicep$'; then f+=(azure); fi
  if has_text "$TF" 'hashicorp/google|provider +"google"' || has_name '/cloudbuild\.ya?ml$'; then f+=(gcp); fi
  if has_text "$PKG|$PY" 'opentelemetry' || has_name '/(prometheus|otel[^/]*|otelcol[^/]*)\.ya?ml$'; then
    f+=(observability)
  fi
  (IFS=,; echo "${f[*]:-}")
}

if [[ -z "$STACKS" ]]; then
  STACKS="$(detect)"
  echo "detected stacks: ${STACKS:-none}"
fi

IFS=, read -r -a STACK_ARR <<< "$STACKS"
SKILLS=("${CORE_SKILLS[@]}")
has_fe=0; has_be=0; has_ops=0
for s in ${STACK_ARR[@]+"${STACK_ARR[@]}"}; do
  [[ -z "$s" ]] && continue
  in_list "$s" "${ALL_STACKS[@]}" || { echo "error: unknown stack '$s' (valid: ${ALL_STACKS[*]})" >&2; exit 1; }
  in_list "$s" ${SKILLS[@]+"${SKILLS[@]}"} || SKILLS+=("$s")
  in_list "$s" angular react nestjs && ! in_list typescript "${SKILLS[@]}" && SKILLS+=(typescript)
  in_list "$s" fastapi django      && ! in_list python "${SKILLS[@]}"     && SKILLS+=(python)
  in_list "$s" "${FE_STACKS[@]}"  && has_fe=1
  in_list "$s" "${BE_STACKS[@]}"  && has_be=1
  in_list "$s" "${OPS_STACKS[@]}" && has_ops=1
done
[[ $has_fe -eq 1 ]]  && SKILLS+=(frontend-core)
[[ $has_be -eq 1 ]]  && SKILLS+=(backend-core)
[[ $has_ops -eq 1 ]] && SKILLS+=(devops-core devsecops)

# ---- install skills -----------------------------------------------------------
install_dir() { # src dst
  run rm -rf "$2"
  run mkdir -p "$(dirname "$2")"
  if [[ $LINK -eq 1 ]]; then run ln -s "$1" "$2"; else run cp -R "$1" "$2"; fi
}
install_file() { # src dst
  run mkdir -p "$(dirname "$2")"
  if [[ $LINK -eq 1 ]]; then run ln -sf "$1" "$2"; else run cp "$1" "$2"; fi
}

for target in .agents/skills .claude/skills; do
  for sk in "${SKILLS[@]}"; do
    install_dir "$SRC/skills/$sk" "$DEST/$target/$sk"
  done
done
echo "skills: ${SKILLS[*]}"

# ---- prune kit skills no longer selected (only names this kit owns) ----------
removed=()
for target in .agents/skills .claude/skills; do
  for d in "$SRC"/skills/*/; do
    sk="$(basename "$d")"
    in_list "$sk" "${SKILLS[@]}" && continue
    if [[ -e "$DEST/$target/$sk" || -L "$DEST/$target/$sk" ]]; then
      run rm -rf "$DEST/$target/$sk"; removed+=("$target/$sk")
    fi
  done
done
[[ ${#removed[@]} -gt 0 ]] && echo "removed: ${removed[*]}"

# ---- install agents -----------------------------------------------------------
for f in "$SRC"/agents/*.md; do
  n="$(basename "$f" .md)"
  skip=0
  [[ $n == frontend-dev && $has_fe -eq 0 ]] && skip=1
  [[ $n == backend-dev  && $has_be -eq 0 ]] && skip=1
  [[ $n == devops-dev   && $has_ops -eq 0 ]] && skip=1
  if [[ $skip -eq 1 ]]; then
    for a in "$DEST/.claude/agents/$n.md" "$DEST/.github/agents/$n.agent.md"; do
      if [[ -e "$a" || -L "$a" ]]; then run rm -f "$a"; echo "removed: ${a#$DEST/}"; fi
    done
    continue
  fi
  install_file "$f" "$DEST/.claude/agents/$n.md"
  install_file "$f" "$DEST/.github/agents/$n.agent.md"
done

# ---- AGENTS.md managed block -------------------------------------------------
START="<!-- agent-skills-kit:start -->"; END="<!-- agent-skills-kit:end -->"
BLOCK="$(printf '%s\n%s\n%s' "$START" "$(cat "$SRC/AGENTS.md")" "$END")"
AG="$DEST/AGENTS.md"
if [[ $DRY -eq 1 ]]; then
  echo "[dry-run] update managed block in $AG"
elif [[ -f "$AG" ]] && grep -qF "$START" "$AG"; then
  BLOCK="$BLOCK" awk -v s="$START" -v e="$END" '
    $0==s {print ENVIRON["BLOCK"]; skip=1; next}
    $0==e {skip=0; next}
    !skip {print}' "$AG" > "$AG.tmp" && mv "$AG.tmp" "$AG"
elif [[ -f "$AG" ]]; then
  printf '\n%s\n' "$BLOCK" >> "$AG"
else
  printf '%s\n\n<!-- Project-specific rules below this line -->\n' "$BLOCK" > "$AG"
fi

# ---- CLAUDE.md import ---------------------------------------------------------
CM="$DEST/CLAUDE.md"
if [[ $DRY -eq 1 ]]; then
  echo "[dry-run] ensure @AGENTS.md in $CM"
elif [[ ! -f "$CM" ]]; then
  printf '@AGENTS.md\n\n# Claude-specific notes\n' > "$CM"
elif ! grep -qx '@AGENTS.md' "$CM"; then
  { printf '@AGENTS.md\n\n'; cat "$CM"; } > "$CM.tmp" && mv "$CM.tmp" "$CM"
fi

echo "done -> $DEST"
