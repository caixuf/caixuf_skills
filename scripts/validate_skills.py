#!/usr/bin/env python3
"""caixuf_skills 治理层校验器入口：参数解析、调度、汇总与退出码。

各门禁实现拆在 scripts/validators/ 子包，避免单文件膨胀：
    structure 技能结构（frontmatter / 正文骨架 / 双向引用）
    routing   路由真相源（决策树 / README 职责边界表）
    gates     引用门禁（裸行号 / 宿主绝对路径 / emoji / 仓内相对路径）
    roles     角色一致性
    evals     评测集有效性
    manifest  skill.yaml 一份源多运行时清单

用法: python3 scripts/validate_skills.py [--json] [--quiet]
退出码: 0 = 通过（warning 不影响），1 = 存在 error
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from validators.common import Issues, discover_skills  # noqa: E402
from validators.evals import check_evals  # noqa: E402
from validators.gates import check_ref_gates  # noqa: E402
from validators.manifest import check_manifest  # noqa: E402
from validators.roles import check_roles  # noqa: E402
from validators.routing import check_readme, check_router  # noqa: E402
from validators.structure import check_skill  # noqa: E402


def emit(issues: Issues, skills: dict, args) -> int:
    """打印结果并返回退出码。"""
    ok = not issues.errors
    if args.json:
        payload = {
            "ok": ok,
            "repo": str(Path(__file__).resolve().parents[1]),
            "skills": len(skills),
            "errors": [{"path": p, "message": m} for p, m in issues.errors],
            "warnings": [{"path": p, "message": m} for p, m in issues.warnings],
            "summary": {"skills": len(skills), "errors": len(issues.errors),
                        "warnings": len(issues.warnings)},
            "exit_code": 0 if ok else 1,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if ok else 1
    if not args.quiet:
        for path, message in issues.errors:
            print("FAIL %s: %s" % (path, message))
        for path, message in issues.warnings:
            print("WARN %s: %s" % (path, message))
    tag = "SKILLS_OK" if ok else "SKILLS_FAIL"
    print("[%s] skills=%d errors=%d warnings=%d"
          % (tag, len(skills), len(issues.errors), len(issues.warnings)))
    return 0 if ok else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="校验 caixuf_skills 技能仓")
    parser.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    parser.add_argument("--quiet", action="store_true", help="不打印逐条问题，只打印汇总")
    args = parser.parse_args(argv)
    issues = Issues()
    skills = discover_skills()
    if not skills:
        issues.error("skills/", "没有发现任何技能（期望 skills/<分类>/<技能>/SKILL.md）")
    for sid in sorted(skills):
        check_skill(sid, skills[sid], issues)
        check_manifest(sid, skills[sid], issues)
    check_router(skills, issues)
    check_readme(skills, issues)
    check_ref_gates(skills, issues)
    check_roles(skills, issues)
    check_evals(skills, issues)
    return emit(issues, skills, args)


if __name__ == "__main__":
    sys.exit(main())
