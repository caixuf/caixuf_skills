"""skill.yaml 门禁：一份源多运行时清单与 SKILL.md frontmatter 互查。"""
from __future__ import annotations

from .common import read_text, rel_path
from .yamlio import load_frontmatter, parse_yaml

MANIFEST_KEYS = ("name", "version", "category", "entry", "runtimes")
RUNTIMES = ("hermes", "claude-code", "codex", "opencode")


def check_manifest(sid: str, skill_dir, issues) -> None:
    """每个技能必须有 skill.yaml，且与 frontmatter、目录结构一致。"""
    path = skill_dir / "skill.yaml"
    rel = rel_path(path)
    if not path.is_file():
        issues.error(rel, "缺少 skill.yaml（一份源多运行时清单）")
        return
    try:
        data = parse_yaml(read_text(path))
    except ValueError as exc:
        issues.error(rel, "skill.yaml 解析失败: %s" % exc)
        return
    if not isinstance(data, dict):
        issues.error(rel, "skill.yaml 根节点必须是键值映射")
        return
    keys = set(data)
    missing = [k for k in MANIFEST_KEYS if k not in keys]
    extra = sorted(keys - set(MANIFEST_KEYS))
    if missing:
        issues.error(rel, "skill.yaml 缺少键: " + ", ".join(missing))
    if extra:
        issues.error(rel, "skill.yaml 多余键: " + ", ".join(extra))
    if data.get("name") != sid:
        issues.error(rel, "skill.yaml.name(%s) 与技能目录名(%s) 不一致"
                     % (data.get("name"), sid))
    if data.get("category") != skill_dir.parent.name:
        issues.error(rel, "skill.yaml.category(%s) 与分类目录名(%s) 不一致"
                     % (data.get("category"), skill_dir.parent.name))
    if data.get("entry") != "SKILL.md":
        issues.error(rel, "skill.yaml.entry 必须是 SKILL.md")
    fm, _, _ = load_frontmatter(skill_dir / "SKILL.md")
    if fm is not None:
        if str(data.get("version")) != str(fm.get("version")):
            issues.error(rel, "skill.yaml.version(%s) 与 frontmatter.version(%s) 不一致"
                         % (data.get("version"), fm.get("version")))
    runtimes = data.get("runtimes")
    if not isinstance(runtimes, dict):
        issues.error(rel, "skill.yaml.runtimes 必须是映射")
        return
    r_missing = [r for r in RUNTIMES if r not in runtimes]
    r_extra = sorted(set(runtimes) - set(RUNTIMES))
    if r_missing:
        issues.error(rel, "skill.yaml.runtimes 缺少运行时: " + ", ".join(r_missing))
    if r_extra:
        issues.error(rel, "skill.yaml.runtimes 多余运行时: " + ", ".join(r_extra))
    enabled_any = False
    for rname in RUNTIMES:
        cfg = runtimes.get(rname)
        if cfg is None:
            continue
        if not isinstance(cfg, dict) or not isinstance(cfg.get("enabled"), bool):
            issues.error(rel, "runtimes.%s 必须含布尔值 enabled" % rname)
            continue
        enabled_any = enabled_any or cfg["enabled"]
    if not enabled_any:
        issues.error(rel, "skill.yaml.runtimes 至少一个运行时 enabled 为 true")
    hermes = runtimes.get("hermes") or {}
    if fm is not None:
        fm_tags = ((fm.get("metadata") or {}).get("hermes") or {}).get("tags")
        if hermes.get("tags") != fm_tags:
            issues.error(rel, "runtimes.hermes.tags 与 frontmatter tags 不一致")
    claude = runtimes.get("claude-code") or {}
    if claude.get("user_invocable") is True:
        if claude.get("slash_command") != "/" + sid:
            issues.error(rel, "runtimes.claude-code.slash_command 必须是 /" + sid)
    elif "slash_command" in claude:
        issues.error(rel, "user_invocable 非 true 时不许写 slash_command")
