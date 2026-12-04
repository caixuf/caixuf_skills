"""角色一致性门禁：roles_spec.json 与技能目录互查。"""
from __future__ import annotations

import json

from .common import ROLES_SPEC, ROUTER_ID, rel_path


def check_roles(skills: dict, issues) -> None:
    """角色引用的技能必须存在，且每个叶子技能都有人用。"""
    rel = rel_path(ROLES_SPEC)
    if not ROLES_SPEC.is_file():
        issues.error(rel, "缺少角色真相源 roles/roles_spec.json")
        return
    try:
        spec = json.loads(ROLES_SPEC.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        issues.error(rel, "roles/roles_spec.json 解析失败: %s" % exc)
        return
    referenced = set()
    for rid, role in sorted((spec.get("roles") or {}).items()):
        for sid in role.get("skills") or []:
            referenced.add(sid)
            if sid not in skills:
                issues.error(rel, "角色 %s 引用了不存在的技能: %s" % (rid, sid))
    shared = spec.get("shared_skills") or []
    for sid in shared:
        referenced.add(sid)
        if sid not in skills:
            issues.error(rel, "shared_skills 引用了不存在的技能: %s" % sid)
    if ROUTER_ID not in shared:
        issues.error(rel, "shared_skills 必须包含 " + ROUTER_ID)
    for sid in sorted(set(skills) - {ROUTER_ID}):
        if sid not in referenced:
            issues.error(rel, "技能无人使用（未被任何角色或 shared_skills 引用）: %s" % sid)
