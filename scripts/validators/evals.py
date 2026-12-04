"""评测集有效性门禁：evals/trigger-queries.json 结构与覆盖。"""
from __future__ import annotations

import json

from .common import EVALS_FILE, EVAL_SCHEMA, ROUTER_ID, rel_path


def check_evals(skills: dict, issues) -> None:
    """校验评测集结构、split 分布、正例与反例覆盖。"""
    rel = rel_path(EVALS_FILE)
    if not EVALS_FILE.is_file():
        issues.error(rel, "缺少评测集 evals/trigger-queries.json")
        return
    try:
        data = json.loads(EVALS_FILE.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        issues.error(rel, "evals/trigger-queries.json 解析失败: %s" % exc)
        return
    if not isinstance(data, dict):
        issues.error(rel, "评测集根节点必须是对象")
        return
    if data.get("schema") != EVAL_SCHEMA:
        issues.error(rel, "schema 必须是 %s" % EVAL_SCHEMA)
    queries = data.get("queries")
    if not isinstance(queries, list) or not queries:
        issues.error(rel, "queries 必须是非空列表")
        return
    if len(queries) < 24:
        issues.error(rel, "queries 总数 %d，少于 24 条" % len(queries))
    seen = set()
    splits = set()
    positive = {}
    negative = {}
    for index, query in enumerate(queries):
        label = "queries[%d]" % index
        if not isinstance(query, dict):
            issues.error(rel, label + " 必须是对象")
            continue
        check_query_id(query, label, seen, rel, issues)
        targets = check_query_skill(query, label, skills, rel, issues)
        split = query.get("split")
        if split not in ("train", "validation"):
            issues.error(rel, label + " split 只能是 train 或 validation")
        else:
            splits.add(split)
        trigger = query.get("should_trigger")
        if not isinstance(trigger, bool):
            issues.error(rel, label + " should_trigger 必须是布尔值")
            continue
        for sid in targets:
            bucket = positive if trigger else negative
            bucket[sid] = bucket.get(sid, 0) + 1
    for split in ("train", "validation"):
        if split not in splits:
            issues.error(rel, "split %s 为空" % split)
    for sid in sorted(set(skills) - {ROUTER_ID}):
        if positive.get(sid, 0) < 1:
            issues.error(rel, "技能 %s 缺少正例" % sid)
        if negative.get(sid, 0) < 1:
            issues.error(rel, "技能 %s 缺少反例（near-miss 护栏）" % sid)


def check_query_id(query, label: str, seen: set, rel: str, issues) -> None:
    qid = query.get("id")
    if not isinstance(qid, str) or not qid.strip():
        issues.error(rel, label + " 缺少字符串 id")
    elif qid in seen:
        issues.error(rel, label + " id 重复: " + qid)
    else:
        seen.add(qid)


def check_query_skill(query, label: str, skills: dict, rel: str, issues):
    targets = query.get("skill")
    if not isinstance(targets, list) or not targets:
        issues.error(rel, label + " skill 必须是非空列表")
        return []
    for sid in targets:
        if sid not in skills:
            issues.error(rel, label + " 引用了不存在的技能: %s" % sid)
    return targets
