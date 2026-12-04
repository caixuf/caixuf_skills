"""caixuf_skills 校验器公共层：常量、正则、文件与 frontmatter 工具。"""
from __future__ import annotations

import os
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SKILLS_ROOT = REPO / "skills"
ROLES_SPEC = REPO / "roles" / "roles_spec.json"
EVALS_FILE = REPO / "evals" / "trigger-queries.json"
README_FILE = REPO / "README.md"
ROUTER_ID = "skill-router"
ROUTER_FILE = SKILLS_ROOT / "_entry" / ROUTER_ID / "SKILL.md"

FRONTMATTER_KEYS = ("name", "description", "version", "author", "license", "platforms", "metadata")
SECTION_TITLES = ("技能定位", "触发条件", "工作流", "边界", "详细参考", "Changelog")
DETAIL_TITLE = "详细参考"
CHANGELOG_TITLE = "Changelog"
README_HEADER = "| 场景 | 首选 skill | 避免重复写到 |"
EVAL_SCHEMA = "caixuf_skills/trigger-queries/v1"
SKIP_NAMES = {"__pycache__", ".DS_Store", ".git", ".pytest_cache", "node_modules"}

RE_H2 = re.compile(r"^##[ \t]+(.+?)[ \t]*$")
RE_BACKTICK = re.compile(r"`([^`\n]+)`")
RE_BARE_LINE = re.compile(
    r"\b[\w./-]+\.(?:py|md|ts|tsx|js|jsx|json|yaml|yml|sh|toml|cfg|ini):\d+\b"
)
RE_ROUTER_ID = re.compile(r"→\s*([a-z][a-z0-9-]*)")
RE_SKILL_TOKEN = re.compile(r"`([a-z][a-z0-9-]*)`")
RE_FENCE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})[ \t]*(\S*)[ \t]*$")
EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U0001F000-\U0001F2FF\U00002600-\U000027BF"
    "\U00002B00-\U00002BFF\U0000FE0F\U0000203C\U00002049\U00003030"
    "\U0000303D\U00003297\U00003299]"
)
ABS_HOSTS = ("/home/", "/Users/", "/root/", "/tmp/", "C:\\")
REPO_PREFIXES = ("skills/", "docs/", "scripts/", "evals/", "roles/")
SKILL_PREFIXES = ("references/", "scripts/")

try:  # 契约指定用 PyYAML 解析 frontmatter；缺失时退回等价的标准库子集解析
    import yaml
except ImportError:  # pragma: no cover - 取决于运行环境
    yaml = None


class Issues:
    """收集 error / warning 两类问题。"""

    def __init__(self) -> None:
        self.errors = []
        self.warnings = []

    def error(self, path: str, message: str) -> None:
        self.errors.append((path, message))

    def warn(self, path: str, message: str) -> None:
        self.warnings.append((path, message))


def rel_path(path: Path) -> str:
    """相对仓根的展示路径。"""
    try:
        return path.resolve().relative_to(REPO).as_posix()
    except ValueError:
        return path.as_posix()


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def walk_files(base: Path):
    """递归列出文件，排除 __pycache__ / *.pyc / .DS_Store。"""
    out = []
    for root, dirs, files in os.walk(base):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_NAMES)
        for name in sorted(files):
            if name in SKIP_NAMES or name.endswith(".pyc"):
                continue
            out.append(Path(root) / name)
    return sorted(out)


def skill_dir_of(path: Path):
    """文件所属的技能目录（skills/<分类>/<技能>/... -> 该技能目录）。"""
    for parent in path.parents:
        grandparent = parent.parent
        if grandparent is not None and grandparent.parent == SKILLS_ROOT:
            return parent
    return None


def section_lines(body: str, title: str):
    """取某个二级标题小节的正文行（到下一个二级标题为止）。"""
    lines = body.splitlines()
    start = None
    for index, line in enumerate(lines):
        m = RE_H2.match(line)
        if m and m.group(1).strip() == title:
            start = index
            break
    if start is None:
        return []
    out = []
    for line in lines[start + 1:]:
        if RE_H2.match(line):
            break
        out.append(line)
    return out


def discover_skills():
    """扫描 skills/<分类>/<技能>/SKILL.md，返回 {技能 id: 技能目录}。"""
    skills = {}
    if not SKILLS_ROOT.is_dir():
        return skills
    for path in sorted(SKILLS_ROOT.glob("*/*/SKILL.md")):
        if path.is_file():
            skills[path.parent.name] = path.parent
    return skills
