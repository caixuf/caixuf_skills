"""路由真相源门禁：决策树围栏块与 README 职责边界表。"""
from __future__ import annotations

from .common import (
    README_FILE,
    README_HEADER,
    RE_FENCE,
    RE_ROUTER_ID,
    RE_SKILL_TOKEN,
    ROUTER_FILE,
    ROUTER_ID,
    read_text,
    rel_path,
)


def fenced_blocks(text: str, info: str):
    """取出 info string 首词等于 info 的围栏块内容。"""
    blocks = []
    fence = None
    fence_info = ""
    buf = []
    for line in text.splitlines():
        m = RE_FENCE.match(line)
        if fence is None:
            if m:
                fence = m.group(1)
                fence_info = m.group(2)
                buf = []
            continue
        if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
            tokens = fence_info.split()
            if tokens and tokens[0] == info:
                blocks.append("\n".join(buf))
            fence = None
            fence_info = ""
            buf = []
            continue
        buf.append(line)
    return blocks


def check_router(skills: dict, issues) -> None:
    """router-tree 围栏块必须恰好一个，且恰好覆盖全部叶子技能。"""
    rel = rel_path(ROUTER_FILE)
    if not ROUTER_FILE.is_file():
        issues.error(rel, "缺少路由入口技能文件")
        return
    blocks = fenced_blocks(read_text(ROUTER_FILE), "router-tree")
    if len(blocks) != 1:
        issues.error(rel, "router-tree 围栏块必须恰好一个，实际 %d 个" % len(blocks))
    ids = set()
    for block in blocks:
        ids.update(RE_ROUTER_ID.findall(block))
    leaves = set(skills) - {ROUTER_ID}
    unknown = sorted(ids - set(skills))
    if unknown:
        issues.error(rel, "决策树引用了不存在的技能: " + ", ".join(unknown))
    if ROUTER_ID in ids:
        issues.error(rel, "决策树不许自引用 " + ROUTER_ID)
    missing = sorted(leaves - ids)
    if missing:
        issues.error(rel, "决策树未覆盖叶子技能: " + ", ".join(missing))
    extra = sorted((ids & set(skills)) - leaves)
    if extra:
        issues.error(rel, "决策树只应包含叶子技能，多出: " + ", ".join(extra))


def check_readme(skills: dict, issues) -> None:
    """README 职责边界表必须恰好一张，且其首选 skill 集合等于全部技能。"""
    rel = rel_path(README_FILE)
    if not README_FILE.is_file():
        issues.error(rel, "缺少 README.md")
        return
    lines = read_text(README_FILE).splitlines()
    headers = [i for i, line in enumerate(lines) if line.strip() == README_HEADER]
    if len(headers) != 1:
        issues.error(rel, "README 职责边界表必须恰好一张，实际 %d 张" % len(headers))
    found = []
    for start in headers:
        index = start + 1
        while index < len(lines):
            line = lines[index].strip()
            if not line or not line.startswith("|"):
                break
            cells = [c.strip() for c in line.strip("|").split("|")]
            column = cells[1] if len(cells) > 1 else ""
            found.extend(RE_SKILL_TOKEN.findall(column))
            index += 1
    seen = set()
    dups = []
    for token in found:
        if token in seen and token not in dups:
            dups.append(token)
        seen.add(token)
    if dups:
        issues.error(rel, "README 表格中 skill 重复出现: " + ", ".join(dups))
    unknown = sorted(set(found) - set(skills))
    if unknown:
        issues.error(rel, "README 表格引用了不存在的技能: " + ", ".join(unknown))
    missing = sorted(set(skills) - set(found))
    if missing:
        issues.error(rel, "README 表格未覆盖技能: " + ", ".join(missing))
