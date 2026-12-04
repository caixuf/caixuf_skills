"""frontmatter 解析：PyYAML 优先，缺失时用标准库子集解析兜底。"""
from __future__ import annotations

from .common import read_text, yaml


def mini_yaml(text: str):
    """标准库 YAML 子集解析（仅在没有 PyYAML 时兜底）。"""
    rows = [(len(r) - len(r.lstrip()), r.strip()) for r in text.splitlines()
            if r.strip() and not r.strip().startswith("#")]

    def scalar(s: str):
        s = s.strip()
        if len(s) > 1 and s[0] == s[-1] and s[0] in "\"'":
            return s[1:-1]
        if s.startswith("[") and s.endswith("]"):
            inner = s[1:-1].strip()
            return [scalar(p) for p in inner.split(",")] if inner else []
        if s.lower() in ("true", "false"):
            return s.lower() == "true"
        if s.lower() in ("null", "~"):
            return None
        try:
            return int(s)
        except ValueError:
            return s

    def parse(idx: int, indent: int):
        if idx < len(rows) and rows[idx][1].startswith("- "):
            out = []
            while idx < len(rows) and rows[idx][0] == indent and rows[idx][1].startswith("- "):
                out.append(scalar(rows[idx][1][2:]))
                idx += 1
            return out, idx
        out = {}
        while idx < len(rows) and rows[idx][0] == indent and not rows[idx][1].startswith("- "):
            key, _, rest = rows[idx][1].partition(":")
            key, rest = key.strip(), rest.strip()
            idx += 1
            if rest:
                out[key] = scalar(rest)
            elif idx < len(rows) and rows[idx][0] > indent:
                out[key], idx = parse(idx, rows[idx][0])
            else:
                out[key] = None
        return out, idx

    return parse(0, rows[0][0])[0] if rows else {}


def parse_yaml(text: str):
    if yaml is not None:
        try:
            return yaml.safe_load(text)
        except Exception as exc:  # noqa: BLE001 - 解析器错误原样报出
            raise ValueError("PyYAML 解析失败: %s" % exc) from exc
    return mini_yaml(text)


def split_frontmatter(text: str):
    """切出 frontmatter 原文与正文。"""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, None, "缺少以 --- 起始的 YAML frontmatter"
    for index in range(1, len(lines)):
        if lines[index].strip() in ("---", "..."):
            return "\n".join(lines[1:index]), "\n".join(lines[index + 1:]), None
    return None, None, "YAML frontmatter 缺少结束分隔符 ---"


def load_frontmatter(path):
    """读取 SKILL.md，返回 (frontmatter dict | None, 正文 | None, 错误列表)。"""
    text = read_text(path)
    fm_text, body, err = split_frontmatter(text)
    if err:
        return None, None, [err]
    try:
        data = parse_yaml(fm_text)
    except ValueError as exc:
        return None, body, [str(exc)]
    if not isinstance(data, dict):
        return None, body, ["frontmatter 必须是键值映射"]
    return data, body, []
