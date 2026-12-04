"""站点 config.yaml 的角色接线：文本插入 + 结构比对，不做 YAML 重序列化。

为什么不用 yaml.dump 重写整份配置：用户的配置里有引号语义、注释与键顺序，
重序列化会静默改掉它们。这里只在已知父键的块尾插入文本，再用 PyYAML 只读解析
「改后结构 == 改前结构 + 我们加的键」做校验，不一致就放弃并保留原文件。
"""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

from _fsutil import backup as _backup, write_text as _write_text

CATALOG_FIELDS = ("display_name", "duty", "can_do", "boundaries")


def _q(value) -> str:
    return json.dumps(str(value), ensure_ascii=False)


def _queue(paths: dict, rid: str) -> Path:
    return paths["state"] / "colleague-queues" / rid


def _workspace(paths: dict, rid: str) -> Path:
    return paths["workspace_root"] / rid


def _find_line(lines: list[str], pattern: str, start: int = 0, stop: int | None = None) -> int:
    rx = re.compile(pattern)
    limit = len(lines) if stop is None else min(stop, len(lines))
    for idx in range(start, limit):
        if rx.match(lines[idx]):
            return idx
    return -1


def _block_end(lines: list[str], key_idx: int) -> tuple[int, int]:
    indent = len(lines[key_idx]) - len(lines[key_idx].lstrip())
    end = key_idx + 1
    while end < len(lines):
        line = lines[end]
        if line.strip() and (len(line) - len(line.lstrip())) <= indent:
            break
        end += 1
    return indent, end


def _render_colleague(spec: dict, paths: dict, rid: str, role: dict, indent: int) -> list[str]:
    pad, inner = " " * indent, " " * (indent + 2)
    roots = list(spec["allowed_roots"]) + [str(_workspace(paths, rid))]
    out = [f"{pad}{rid}:", f"{inner}queue_root: {_q(_queue(paths, rid))}", f"{inner}allowed_roots:"]
    out += [f"{inner}  - {_q(root)}" for root in roots]
    out.append(f"{inner}denied_globs:")
    out += [f"{inner}  - {_q(glob)}" for glob in spec["denied_globs"]]
    out += [f"{inner}display_name: {_q(role['display_name'])}",
            f"{inner}display_label: {_q(role['display_label'])}",
            f"{inner}duty: {_q(role['duty'])}",
            f"{inner}boundaries:"]
    out += [f"{inner}  - {_q(item)}" for item in role["boundaries"]]
    out.append(f"{inner}model_tier: {_q(role['model_tier'])}")
    return out


def _render_catalog_role(rid: str, role: dict, indent: int) -> list[str]:
    pad, inner = " " * indent, " " * (indent + 2)
    out = [f"{pad}{rid}:", f"{inner}display_name: {_q(role['display_name'])}",
           f"{inner}duty: {_q(role['duty'])}", f"{inner}can_do:"]
    out += [f"{inner}  - {_q(item)}" for item in role["can_do"]]
    out.append(f"{inner}boundaries:")
    out += [f"{inner}  - {_q(item)}" for item in role["boundaries"]]
    return out


def _expected_config(before: dict, spec: dict, paths: dict) -> dict:
    expected = copy.deepcopy(before)
    entries = expected.setdefault("plugins", {}).setdefault("entries", {})
    settings = entries.setdefault("durable-dispatch", {}).setdefault("settings", {})
    settings["roster_registry_path"] = str(paths["registry"])
    colleagues = settings.setdefault("colleagues", {})
    for rid, role in spec["roles"].items():
        colleagues[rid] = {
            "queue_root": str(_queue(paths, rid)),
            "allowed_roots": list(spec["allowed_roots"]) + [str(_workspace(paths, rid))],
            "denied_globs": list(spec["denied_globs"]),
            "display_name": role["display_name"],
            "display_label": role["display_label"],
            "duty": role["duty"],
            "boundaries": list(role["boundaries"]),
            "model_tier": role["model_tier"],
        }
    catalog = entries.setdefault("colleague-catalog", {}).setdefault("settings", {}).setdefault("roles", {})
    for rid, role in spec["roles"].items():
        catalog[rid] = {key: role[key] for key in CATALOG_FIELDS}
    return expected


def _insert_missing_roles(lines: list[str], parent_idx: int, spec: dict, paths: dict,
                          render, indent_delta: int) -> None:
    parent_indent, parent_end = _block_end(lines, parent_idx)
    missing = [rid for rid in sorted(spec["roles"])
               if _find_line(lines, rf"^\s*{rid}:\s*$", parent_idx + 1, parent_end) < 0]
    if not missing:
        return
    block: list[str] = []
    for rid in missing:
        block += render(rid, parent_indent + indent_delta)
    lines[parent_end:parent_end] = block


def _upsert_roles(lines: list[str], parent_idx: int, spec: dict, render) -> None:
    """就地替换与期望渲染不一致的既有角色块。

    只在显式开启时调用：它会覆盖管理员对这些角色块的手工修改。
    默认路径仍然只做加法，遇到漂移就放弃并保留原文件。
    """
    for rid in sorted(spec["roles"]):
        _, parent_end = _block_end(lines, parent_idx)
        start = _find_line(lines, rf"^\s*{rid}:\s*$", parent_idx + 1, parent_end)
        if start < 0:
            continue
        indent, end = _block_end(lines, start)
        want = render(rid, indent)
        if lines[start:end] != want:
            lines[start:end] = want


def sync_site_config(spec: dict, paths: dict, apply: bool,
                     rewrite_roles: bool = False) -> dict:
    import yaml

    config = paths["home"] / "config.yaml"
    if not config.is_file():
        return {"skipped": "site_config_missing"}
    text = config.read_text(encoding="utf-8")
    before = yaml.safe_load(text) or {}
    lines = text.splitlines()

    dd_idx = _find_line(lines, r"^\s*durable-dispatch:\s*$")
    if dd_idx < 0:
        return {"skipped": "durable_dispatch_entry_missing"}
    _, dd_end = _block_end(lines, dd_idx)
    st_idx = _find_line(lines, r"^\s*settings:\s*$", dd_idx + 1, dd_end)
    if st_idx < 0:
        return {"skipped": "durable_dispatch_settings_missing"}
    st_indent, st_end = _block_end(lines, st_idx)
    if _find_line(lines, r"^\s*roster_registry_path:", st_idx + 1, st_end) < 0:
        lines[st_end:st_end] = [" " * (st_indent + 2) + f"roster_registry_path: {_q(paths['registry'])}"]
    st_indent, st_end = _block_end(lines, st_idx)
    col_idx = _find_line(lines, r"^\s*colleagues:\s*$", st_idx + 1, st_end)
    if col_idx < 0:
        block = [" " * (st_indent + 2) + "colleagues:"]
        for rid in sorted(spec["roles"]):
            block += _render_colleague(spec, paths, rid, spec["roles"][rid], st_indent + 4)
        lines[st_end:st_end] = block
    else:
        _insert_missing_roles(lines, col_idx, spec, paths,
                              lambda rid, indent: _render_colleague(spec, paths, rid, spec["roles"][rid], indent), 2)
        if rewrite_roles:
            _upsert_roles(lines, col_idx, spec,
                          lambda rid, indent: _render_colleague(spec, paths, rid, spec["roles"][rid], indent))

    cat_idx = _find_line(lines, r"^\s*colleague-catalog:\s*$")
    if cat_idx >= 0:
        _, cat_end = _block_end(lines, cat_idx)
        cst_idx = _find_line(lines, r"^\s*settings:\s*$", cat_idx + 1, cat_end)
        if cst_idx >= 0:
            _, cst_end = _block_end(lines, cst_idx)
            roles_idx = _find_line(lines, r"^\s*roles:\s*$", cst_idx + 1, cst_end)
            if roles_idx >= 0:
                _insert_missing_roles(lines, roles_idx, spec, paths,
                                      lambda rid, indent: _render_catalog_role(rid, spec["roles"][rid], indent), 2)
                if rewrite_roles:
                    _upsert_roles(lines, roles_idx, spec,
                                  lambda rid, indent: _render_catalog_role(rid, spec["roles"][rid], indent))

    new_text = "\n".join(lines) + "\n"
    after = yaml.safe_load(new_text) or {}
    if after != _expected_config(before, spec, paths):
        return {"error": "site_config_verify_failed", "changed": False}
    result = {"changed": new_text != text}
    if apply and result["changed"]:
        result["backup"] = _backup(config)
        _write_text(config, new_text, mode=0o600)
        result["written"] = True
    return result
