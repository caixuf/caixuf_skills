"""引用门禁：裸行号、宿主绝对路径、emoji、仓内相对路径。"""
from __future__ import annotations

from .common import (
    ABS_HOSTS,
    EMOJI_RE,
    RE_BACKTICK,
    RE_BARE_LINE,
    REPO,
    REPO_PREFIXES,
    SKILLS_ROOT,
    SKILL_PREFIXES,
    read_text,
    rel_path,
    skill_dir_of,
    walk_files,
)


def check_ref_gates(skills: dict, issues) -> None:
    """全仓文本文件逐项过引用门禁。"""
    for path in walk_files(REPO):
        rel = rel_path(path)
        text = read_text(path)
        if path.suffix == ".md":
            hits = sorted({m.group(0) for m in RE_BARE_LINE.finditer(text)})
            for hit in hits:
                issues.error(rel, "禁止裸行号引用: %s" % hit)
        under_skills = path.resolve().is_relative_to(SKILLS_ROOT)
        if under_skills:
            for literal in ABS_HOSTS:
                if literal in text:
                    issues.error(rel, "禁止宿主绝对路径: %s" % literal)
        for char in sorted(set(EMOJI_RE.findall(text))):
            issues.error(rel, "禁止 emoji 字符: %s (U+%04X)" % (char, ord(char)))
        if path.suffix == ".md" and (under_skills or rel.startswith("docs/")):
            check_repo_refs(path, text, rel, issues)


def check_repo_refs(path, text: str, rel: str, issues) -> None:
    """backtick 包着的仓内相对路径必须能解析到真实文件或目录。"""
    skill_dir = skill_dir_of(path)
    for token in RE_BACKTICK.findall(text):
        tok = token.strip().split("#")[0].rstrip("/")
        if "/" not in tok:
            continue
        if not tok.startswith(REPO_PREFIXES + SKILL_PREFIXES):
            continue
        candidates = []
        if skill_dir is not None and tok.startswith(SKILL_PREFIXES):
            candidates.append(skill_dir / tok)
        candidates.append(REPO / tok)
        if not any(c.exists() for c in candidates):
            issues.error(rel, "引用了不存在的仓内路径: %s" % tok)
