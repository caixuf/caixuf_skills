#!/usr/bin/env bash
# caixuf_skills 安装器：先校验，再拍平复制到目标目录，最后清理幽灵技能。
#
# 用法:
#   bash scripts/install-skills.sh [--dry-run]
#
# 目标目录:
#   默认  ${HERMES_HOME:-$HOME/.hermes}/skills
#   追加  CAIXUF_SKILLS_EXTRA_DIRS（冒号分隔）
#
# 设计约定:
#   1. 第一步先跑校验，不通过就拒绝安装（校验输出原样透传）。
#   2. 拍平安装：skills/<分类>/<技能>/ -> <target>/<技能名>/，复制而非软链，跨工具通用。
#   3. 幽灵清理只认清单：清单外的目录一律不碰（用户自己装的别的技能要留着）。
#   4. 清单写在目标目录之外，避免与其它安装器的目录一致性比对冲突。

set -euo pipefail

DRY_RUN=0
PYTHON_BIN="${PYTHON_BIN:-python3}"

usage() {
  cat <<'EOF'
用法: bash scripts/install-skills.sh [--dry-run]
  --dry-run  只打印计划，不写文件、不删目录

环境变量:
  HERMES_HOME              安装根，默认 $HOME/.hermes
  CAIXUF_SKILLS_EXTRA_DIRS 额外目标目录，冒号分隔
  PYTHON_BIN               校验用的 python，默认 python3
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY_RUN=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "[INSTALL] 未知参数: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO}"

if "${PYTHON_BIN}" scripts/validate_skills.py; then
  :
else
  rc=$?
  echo "[INSTALL] 技能校验未通过，拒绝安装（上面的 FAIL 行就是失败详情）" >&2
  exit "${rc}"
fi

HERMES_ROOT="${HERMES_HOME:-${HOME}/.hermes}"
TARGETS=("${HERMES_ROOT}/skills")
if [ -n "${CAIXUF_SKILLS_EXTRA_DIRS:-}" ]; then
  IFS=':' read -r -a EXTRA_DIRS <<< "${CAIXUF_SKILLS_EXTRA_DIRS}"
  for extra in "${EXTRA_DIRS[@]}"; do
    [ -n "${extra}" ] || continue
    TARGETS+=("${extra%/}")
  done
fi

shopt -s nullglob
SKILL_DIRS=()
for dir in skills/*/*/; do
  [ -f "${dir}SKILL.md" ] || continue
  SKILL_DIRS+=("${dir%/}")
done
shopt -u nullglob

if [ "${#SKILL_DIRS[@]}" -eq 0 ]; then
  echo "[INSTALL] 源目录 skills/ 下没有可安装的技能" >&2
  exit 1
fi

CURRENT_NAMES=()
CURRENT_SET=()
for dir in "${SKILL_DIRS[@]}"; do
  name="$(basename "${dir}")"
  CURRENT_NAMES+=("${name}")
  CURRENT_SET+=("${name}")
done

is_current() {
  local want="$1"
  local item
  for item in "${CURRENT_SET[@]}"; do
    [ "${item}" = "${want}" ] && return 0
  done
  return 1
}

TOTAL_INSTALLED=0
TOTAL_UPDATED=0
TOTAL_DELETED=0

for target in "${TARGETS[@]}"; do
  target="${target%/}"
  parent="$(dirname "${target}")"
  base="$(basename "${target}")"
  manifest="${parent}/.caixuf_skills_install_${base}.txt"
  installed=0
  updated=0
  deleted=0

  # 1) 幽灵清理：只删旧清单里记录过、当前源里已经没有的技能目录
  old_names=()
  if [ -f "${manifest}" ]; then
    while IFS= read -r line || [ -n "${line}" ]; do
      line="${line%$'\r'}"
      [ -n "${line}" ] || continue
      old_names+=("${line}")
    done < "${manifest}"
  fi
  for old in "${old_names[@]}"; do
    if is_current "${old}"; then
      continue
    fi
    ghost="${target}/${old}"
    [ -d "${ghost}" ] || continue
    if [ "${DRY_RUN}" -eq 1 ]; then
      echo "[INSTALL][dry-run] would delete  ${old}  (${ghost})"
    else
      rm -rf "${ghost}"
      echo "[INSTALL] delete  ${old}  (幽灵技能，源目录已不存在)"
    fi
    deleted=$((deleted + 1))
  done

  # 2) 拍平复制
  for dir in "${SKILL_DIRS[@]}"; do
    name="$(basename "${dir}")"
    dst="${target}/${name}"
    if [ -d "${dst}" ]; then
      verb="update"
    else
      verb="install"
    fi
    if [ "${DRY_RUN}" -eq 1 ]; then
      echo "[INSTALL][dry-run] would ${verb}  ${name}  -> ${dst}"
      continue
    fi
    mkdir -p "${parent}" "${target}"
    tmp="$(mktemp -d "${parent}/.caixuf_skills_tmp_${name}_XXXXXX")"
    tar -C "${dir}" --exclude='__pycache__' --exclude='*.pyc' --exclude='.DS_Store' -cf - . \
      | tar -C "${tmp}" -xpf -
    chmod 755 "${tmp}"
    rm -rf "${dst}"
    mv "${tmp}" "${dst}"
    if [ "${verb}" = "update" ]; then
      updated=$((updated + 1))
    else
      installed=$((installed + 1))
    fi
    echo "[INSTALL] ${verb}  ${name}  -> ${dst}"
  done

  # 3) 写清单（放在目标目录之外）
  if [ "${DRY_RUN}" -eq 1 ]; then
    echo "[INSTALL][dry-run] manifest would be written: ${manifest}"
  else
    if [ "${#CURRENT_NAMES[@]}" -eq 0 ]; then
      : > "${manifest}.tmp"
    else
      printf '%s\n' "${CURRENT_NAMES[@]}" > "${manifest}.tmp"
    fi
    mv "${manifest}.tmp" "${manifest}"
  fi

  TOTAL_INSTALLED=$((TOTAL_INSTALLED + installed))
  TOTAL_UPDATED=$((TOTAL_UPDATED + updated))
  TOTAL_DELETED=$((TOTAL_DELETED + deleted))
  if [ "${DRY_RUN}" -eq 1 ]; then
    echo "[INSTALL][dry-run] target=${target} would_install=${installed} would_update=${updated} would_delete=${deleted}"
  else
    echo "[INSTALL] target=${target} installed=${installed} updated=${updated} deleted=${deleted} manifest=${manifest}"
  fi
done

if [ "${DRY_RUN}" -eq 1 ]; then
  echo "[INSTALL][dry-run] 完成：未写入任何文件，未删除任何目录"
else
  echo "[INSTALL] 完成：installed=${TOTAL_INSTALLED} updated=${TOTAL_UPDATED} deleted=${TOTAL_DELETED}"
fi
