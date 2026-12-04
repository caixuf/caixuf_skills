"""技能结构门禁：frontmatter、正文骨架、references/scripts 双向引用。"""
from __future__ import annotations

from .common import (
    CHANGELOG_TITLE,
    DETAIL_TITLE,
    FRONTMATTER_KEYS,
    RE_BACKTICK,
    RE_H2,
    SECTION_TITLES,
    SKILL_PREFIXES,
    rel_path,
    section_lines,
    walk_files,
)
from .yamlio import load_frontmatter


def check_skill(sid: str, skill_dir, issues) -> None:
    """校验单个技能的 SKILL.md 与其附属目录。"""
    md_path = skill_dir / "SKILL.md"
    rel = rel_path(md_path)
    data, body, fm_errors = load_frontmatter(md_path)
    for message in fm_errors:
        issues.error(rel, message)
    if data is not None:
        check_frontmatter(sid, data, rel, issues)
    if body is None:
        return
    titles = check_skeleton(body, rel, issues)
    if DETAIL_TITLE in titles:
        check_references(skill_dir, body, rel, issues)


def check_frontmatter(sid: str, data: dict, rel: str, issues) -> None:
    """frontmatter 键集合必须恰好，name 对齐目录名，description 与 tags 受限。"""
    keys = set(data)
    missing = [k for k in FRONTMATTER_KEYS if k not in keys]
    extra = sorted(keys - set(FRONTMATTER_KEYS))
    if missing:
        issues.error(rel, "frontmatter 缺少键: " + ", ".join(missing))
    if extra:
        issues.error(rel, "frontmatter 多余键: " + ", ".join(extra))
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        issues.error(rel, "frontmatter.name 缺失或不是非空字符串")
    elif name != sid:
        issues.error(rel, "frontmatter.name(%s) 与技能目录名(%s) 不一致" % (name, sid))
    desc = data.get("description")
    if not isinstance(desc, str) or not desc.strip():
        issues.error(rel, "frontmatter.description 缺失或为空")
    elif len(desc) > 1024:
        issues.error(rel, "frontmatter.description 长度 %d 超过 1024 字符上限" % len(desc))
    meta = data.get("metadata")
    if not isinstance(meta, dict):
        issues.error(rel, "frontmatter.metadata 必须是映射")
        return
    hermes = meta.get("hermes")
    if not isinstance(hermes, dict):
        issues.error(rel, "frontmatter.metadata.hermes 必须是映射")
        return
    tags = hermes.get("tags")
    if not isinstance(tags, list) or not tags:
        issues.error(rel, "frontmatter.metadata.hermes.tags 必须是非空列表")


def check_skeleton(body: str, rel: str, issues):
    """六个二级标题齐全有序、Changelog 唯一、行数预算；返回全部二级标题。"""
    lines = body.splitlines()
    if len(lines) > 350:
        issues.error(rel, "SKILL.md 行数 %d 超过 350" % len(lines))
    elif len(lines) > 200:
        issues.warn(rel, "SKILL.md 行数 %d 超过 200，建议精简" % len(lines))
    positions = {}
    titles = []
    changelog = 0
    for index, line in enumerate(lines):
        m = RE_H2.match(line)
        if not m:
            continue
        title = m.group(1).strip()
        titles.append(title)
        if title == CHANGELOG_TITLE:
            changelog += 1
        if title in SECTION_TITLES and title not in positions:
            positions[title] = index
    for title in SECTION_TITLES:
        if title not in positions:
            issues.error(rel, "缺少二级标题 '## %s'" % title)
    order = [positions[t] for t in SECTION_TITLES if t in positions]
    if len(order) == len(SECTION_TITLES) and order != sorted(order):
        issues.error(
            rel,
            "二级标题顺序必须为: " + " -> ".join("## " + t for t in SECTION_TITLES),
        )
    if changelog != 1:
        issues.error(rel, "## Changelog 必须有且仅有一个，实际 %d 个" % changelog)
    return titles


def check_references(skill_dir, body: str, rel: str, issues) -> None:
    """references/ 必须存在且有 md；详细参考与实际文件双向对齐。"""
    refs = skill_dir / "references"
    if not refs.is_dir():
        issues.error(rel_path(skill_dir), "缺少 references/ 目录")
    elif not [p for p in refs.glob("*.md") if p.is_file()]:
        issues.error(rel_path(skill_dir), "references/ 目录下没有 .md 文件")
    section = "\n".join(section_lines(body, DETAIL_TITLE))
    plain = section.replace("`", "")
    for token in RE_BACKTICK.findall(section):
        tok = token.strip()
        if any(c.isspace() for c in tok) or not tok.startswith(SKILL_PREFIXES):
            continue
        if not (skill_dir / tok).exists():
            issues.error(rel, "## 详细参考 引用的路径不存在: %s" % tok)
    for sub in ("references", "scripts"):
        base = skill_dir / sub
        if not base.is_dir():
            continue
        for item in walk_files(base):
            rel_file = item.relative_to(skill_dir).as_posix()
            if rel_file not in plain:
                issues.error(rel_path(item), "孤儿文件: %s 未在 ## 详细参考 中列出" % rel_file)
