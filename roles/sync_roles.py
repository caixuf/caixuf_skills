#!/usr/bin/env python3
"""caixuf_skills 角色同步：SOUL + 角色 profile + 名册 + 队列 + worker 单元 + 技能 + 站点派工接线。

默认只打印计划；--apply 才落盘（先备份）；--doctor-roles 自愈补齐后校验；--verify-config 只校验。
站点 config.yaml 的改动在 site_config.py 里做（文本插入 + 结构比对），这里只负责编排与校验。

机器相关字段（路径、team_id 等）不在 roles_spec.json 里写死：spec 只留 ${HOME} / ${PROFILE}
可移植模板，真值来自本机 override（roles/local.json，不进版本库）、环境变量
SUPERAGENT_ROLES_<FIELD> 或命令行参数，优先级依次升高。同一份 overlay 仓因此能驱动多台机器。
"""
from __future__ import annotations

import argparse
import filecmp
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fsutil import backup as _backup, sha12 as _sha12, write_text as _write_text  # noqa: E402
from site_config import sync_site_config  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
SPEC_SCHEMA = "caixuf_skills/roles_spec/v1"
ROLE_ID_RE = re.compile(r"[a-z][a-z0-9_]{0,31}\Z")
BASE_TYPES = ("frontdesk", "director", "executor")
TIERS = ("pro", "main", "flash")
CATEGORIES = ("business_lead", "business_only")
CATALOG_FIELDS = ("display_name", "duty", "can_do", "boundaries")

#: 机器相关字段：spec 里只留可移植模板，真值来自本机 override / 环境变量 / 命令行。
MACHINE_FIELDS = ("hermes_home", "engine_root", "state_root", "workspace_root",
                   "registry_path", "team_id", "primary_id", "python_bin", "allowed_roots")
ENV_PREFIX = "SUPERAGENT_ROLES_"
LOCAL_SPEC_NAME = "local.json"


def load_spec(path: Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema") != SPEC_SCHEMA:
        raise SystemExit("spec_schema_mismatch")
    return data


def _expand_template(value: str, profile: str) -> str:
    return value.replace("${HOME}", str(Path.home())).replace("${PROFILE}", profile)


def _local_overrides(path: Path) -> dict:
    """本机 override：只认机器字段，其余键（含说明）忽略。"""
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001 - 报出确切文件与原因
        raise SystemExit(f"local_override_unreadable: {path}: {exc}")
    if not isinstance(data, dict):
        raise SystemExit(f"local_override_not_object: {path}")
    return {key: value for key, value in data.items() if key in MACHINE_FIELDS}


def resolve_spec(spec: dict, *, profile: str = "", local: Path | None = None,
                 env: dict | None = None, overrides: dict | None = None) -> dict:
    """把 spec 里的可移植模板解析成本机绝对值。

    优先级：命令行 > 环境变量 > 本机 override 文件 > spec 模板。

    roles_spec.json 只声明可移植模板（``${HOME}`` / ``${PROFILE}``），机器身份
    （``team_id``）与偏离默认布局的路径放在本机 override 里 —— 同一份 overlay 仓
    因此能在多台机器上驱动同一套角色，不必每台机器改一份 spec。
    """
    env = os.environ if env is None else env
    resolved = dict(spec)
    profile = profile or str(spec.get("profile") or "")
    local_data = _local_overrides(local) if local is not None else {}
    cli = overrides or {}
    for field in MACHINE_FIELDS:
        value = spec.get(field)
        for candidate in (local_data.get(field), env.get(ENV_PREFIX + field.upper()), cli.get(field)):
            if candidate not in (None, "", []):
                value = candidate
        if field == "allowed_roots" and isinstance(value, str):
            value = [item for item in value.split(os.pathsep) if item]
        if isinstance(value, str):
            value = _expand_template(value, profile)
        elif isinstance(value, list):
            value = [_expand_template(str(item), profile) for item in value]
        resolved[field] = value
    missing = [field for field in ("team_id", "engine_root", "state_root", "registry_path")
               if not resolved.get(field)]
    if missing:
        raise SystemExit(
            "machine_fields_unresolved: %s —— 在本机 override（%s）、环境变量 %s<FIELD> "
            "或命令行参数里补齐"
            % (", ".join(missing), local or (REPO / "roles" / LOCAL_SPEC_NAME), ENV_PREFIX))
    return resolved


def spec_paths(spec: dict, hermes_dir: str = "", profile: str = "") -> dict:
    return {
        "home": Path(hermes_dir or spec["hermes_home"]).expanduser(),
        "profile": profile or spec["profile"],
        "engine": Path(spec["engine_root"]).expanduser(),
        "state": Path(spec["state_root"]).expanduser(),
        "workspace_root": Path(spec["workspace_root"]).expanduser(),
        "registry": Path(spec["registry_path"]).expanduser(),
        "units": Path.home() / ".config" / "systemd" / "user",
    }


def role_dir(paths: dict, rid: str) -> Path:
    return paths["home"] / "profiles" / rid


def queue_dir(paths: dict, rid: str) -> Path:
    return paths["state"] / "colleague-queues" / rid


def workspace_dir(paths: dict, rid: str) -> Path:
    # 沙箱 workdir 不能落在受保护主机路径下（$HOME/super_agent、.hermes、.config 等），
    # 否则 is_forbidden_host_path 会 hard_deny 并拒绝裸跑。
    return paths["workspace_root"] / rid


def _skill_source(name: str) -> Path | None:
    for path in sorted((REPO / "skills").glob(f"*/{name}")):
        if (path / "SKILL.md").is_file():
            return path
    return None


def _agentcore(engine_root: Path):
    if str(engine_root) not in sys.path:
        sys.path.insert(0, str(engine_root))
    import agentcore  # noqa: F401
    return agentcore


def validate_spec(spec: dict) -> list[str]:
    problems: list[str] = []
    roles = spec.get("roles") or {}
    if not roles:
        return ["roles_empty"]
    for rid, role in sorted(roles.items()):
        if not ROLE_ID_RE.fullmatch(rid):
            problems.append(f"{rid}: invalid_role_id")
        for key in CATALOG_FIELDS:
            if key not in role:
                problems.append(f"{rid}: missing_{key}")
        if role.get("base") not in BASE_TYPES:
            problems.append(f"{rid}: invalid_base")
        if role.get("category") not in CATEGORIES:
            problems.append(f"{rid}: invalid_category")
        if role.get("model_tier") not in TIERS:
            problems.append(f"{rid}: invalid_model_tier")
        if not (REPO / str(role.get("soul_path") or "")).is_file():
            problems.append(f"{rid}: soul_path_missing")
        for skill in role.get("skills") or []:
            if not _skill_source(skill):
                problems.append(f"{rid}: skill_missing:{skill}")
    for skill in spec.get("shared_skills") or []:
        if not _skill_source(skill):
            problems.append(f"shared: skill_missing:{skill}")
    return problems


def validate_catalog(spec: dict, engine: Path) -> list[str]:
    _agentcore(engine)
    from agentcore.colleague_catalog import normalize_catalog
    roles = {rid: {k: role[k] for k in CATALOG_FIELDS} for rid, role in spec["roles"].items()}
    try:
        normalize_catalog(roles)
    except Exception as exc:  # noqa: BLE001 - surface the exact catalog rule
        return [f"catalog_invalid: {exc}"]
    return []


def build_pack(spec: dict, engine: Path) -> str:
    _agentcore(engine)
    from agentcore.colleague_pack import dump_pack_json, export_redacted, validate_pack
    roles = {rid: {k: role[k] for k in CATALOG_FIELDS} for rid, role in spec["roles"].items()}
    skills = {rid: list(role.get("skills") or []) for rid, role in spec["roles"].items()}
    text = dump_pack_json(export_redacted(roles, skills=skills))
    validate_pack(text)
    # 框架的 export_redacted 用集合遍历字段名（colleague_pack.py 的 FIELDS），
    # 导出的键序随进程变化。不规范化的话，sync_pack 写进去的顺序与 verify 重算的
    # 顺序会对不上，把 --verify-config 误报成「roster.json 与 roles_spec 不一致」。
    # JSON 对象键序无语义，排序后仍是合法包。
    return json.dumps(json.loads(text), ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def sync_pack(spec: dict, paths: dict, apply: bool) -> dict:
    text = build_pack(spec, paths["engine"])
    target = REPO / "roles" / "roster.json"
    current = target.read_text(encoding="utf-8") if target.is_file() else ""
    result = {"target": str(target), "changed": current != text}
    if apply and result["changed"]:
        _write_text(target, text, mode=0o644)
        result["written"] = True
    return result


def sync_soul(spec: dict, paths: dict, rid: str, role: dict, apply: bool) -> dict:
    _agentcore(paths["engine"])
    from agentcore.role_base import compose_role_soul, validate_role_profile
    overlay = (REPO / role["soul_path"]).read_text(encoding="utf-8")
    composed = compose_role_soul(role["base"], overlay)
    profile = role_dir(paths, rid)
    target = profile / "SOUL.md"
    current = target.read_text(encoding="utf-8") if target.is_file() else ""
    result = {"role": rid, "target": str(target), "changed": current != composed}
    if apply and result["changed"]:
        result["backup"] = _backup(target)
        _write_text(target, composed, mode=0o600)
        result["written"] = True
    if target.is_file():
        result["advisory"] = validate_role_profile(role["base"], profile)
    return result


def _prune_enabled_lines(text: str, forbidden: list[str]) -> str:
    lines = text.splitlines()
    out: list[str] = []
    in_enabled = False
    enabled_indent = -1
    item = re.compile(r"^-\s+(\S+)\s*$")
    for line in lines:
        stripped = line.strip()
        indent = len(line) - len(line.lstrip())
        if in_enabled:
            if stripped and indent <= enabled_indent:
                in_enabled = False
            else:
                match = item.match(stripped)
                if match and match.group(1).strip("'\"") in forbidden:
                    continue
        if not in_enabled and re.fullmatch(r"enabled:", stripped):
            in_enabled = True
            enabled_indent = indent
        out.append(line)
    return "\n".join(out) + "\n"


def _disable_platform_enabled(text: str, platform: str = "feishu") -> tuple[str, bool]:
    """把 platforms.<platform>.enabled 置 false，其余字节不动。

    角色 profile 不持有前台平台凭据；仍声明 enabled: true 会让网关启动时报
    config validation failed 并 MULTIPLEX skip 这个 profile。用 compose 取标量所在行，
    只替换那一行的值，缩进与行尾注释保持原样；改完重新解析确认，不成立就原样返回。
    """
    import yaml

    try:
        root = yaml.compose(text)
    except yaml.YAMLError:
        return text, False
    if not isinstance(root, yaml.MappingNode):
        return text, False

    def child(node, key):
        if not isinstance(node, yaml.MappingNode):
            return None
        for name, value in node.value:
            if isinstance(name, yaml.ScalarNode) and name.value == key:
                return value
        return None

    enabled = child(child(root, "platforms"), platform)
    enabled = child(enabled, "enabled")
    if not isinstance(enabled, yaml.ScalarNode):
        return text, False
    if enabled.value.strip().lower() in ("false", "no", "off", "0"):
        return text, False
    lines = text.splitlines()
    index = enabled.start_mark.line
    if not 0 <= index < len(lines) or "enabled" not in lines[index]:
        return text, False
    line = lines[index]
    indent = len(line) - len(line.lstrip())
    comment = "  #" + line.split("#", 1)[1].strip() if "#" in line else ""
    lines[index] = " " * indent + "enabled: false" + comment
    updated = "\n".join(lines) + ("\n" if text.endswith("\n") else "")
    try:
        data = yaml.safe_load(updated) or {}
    except yaml.YAMLError:
        return text, False
    block = (data.get("platforms") or {}).get(platform) or {}
    if block.get("enabled") is not False:
        return text, False
    return updated, True


# 角色 profile 绝不能持有前台 bot 的平台凭据：一个平台 token 只能服务一个网关，
# 网关启动时的 profile reconcile 会把共用凭据判成 MULTIPLEX 冲突，bot 归先声明它的 profile。
ENV_DENY_PREFIXES = ("FEISHU_", "HERMES_FEISHU_CARD_")


def _filter_env(text: str) -> tuple[str, list[str]]:
    """Return env text without platform-credential keys, plus the dropped key names."""
    kept: list[str] = []
    dropped: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        key = stripped.split("=", 1)[0].strip() if "=" in stripped and not stripped.startswith("#") else ""
        if key and key.startswith(ENV_DENY_PREFIXES):
            dropped.append(key)
            continue
        kept.append(line)
    out = "\n".join(kept)
    if text.endswith("\n"):
        out += "\n"
    return out, sorted(set(dropped))


def sync_role_config(spec: dict, paths: dict, rid: str, role: dict, apply: bool) -> dict:
    import yaml
    _agentcore(paths["engine"])
    from agentcore.role_base import load_base_profiles
    source = paths["home"] / "config.yaml"
    if not source.is_file():
        return {"role": rid, "skipped": "main_config_missing"}
    forbidden = list(load_base_profiles().get(role["base"], {}).get("forbidden_plugins") or [])
    text = _prune_enabled_lines(source.read_text(encoding="utf-8"), forbidden)
    text, platform_off = _disable_platform_enabled(text, "feishu")
    parsed = yaml.safe_load(text) or {}
    still = sorted(set((parsed.get("plugins") or {}).get("enabled") or []) & set(forbidden))
    if still:
        return {"role": rid, "error": f"forbidden_plugins_still_enabled:{still}"}
    profile = role_dir(paths, rid)
    target = profile / "config.yaml"
    current = target.read_text(encoding="utf-8") if target.is_file() else ""
    result = {"role": rid, "target": str(target), "changed": current != text, "pruned": forbidden,
              "platform_feishu_off": platform_off}
    if apply and result["changed"]:
        result["backup"] = _backup(target)
        _write_text(target, text, mode=0o600)
        result["written"] = True
    env_src, env_dst = paths["home"] / ".env", profile / ".env"
    if env_src.is_file() and not env_dst.is_file():
        wanted, dropped_src = _filter_env(env_src.read_text(encoding="utf-8"))
        result["env_would_create"] = True
        result["env_dropped_keys"] = dropped_src
        if apply:
            profile.mkdir(parents=True, exist_ok=True)
            _write_text(env_dst, wanted, mode=0o600)
            result["env_copied"] = True
    elif env_dst.is_file():
        current_env = env_dst.read_text(encoding="utf-8")
        pruned, dropped_dst = _filter_env(current_env)
        result["env_dropped_keys"] = dropped_dst
        if pruned != current_env:
            result["env_would_prune"] = True
            if apply:
                result["env_backup"] = _backup(env_dst)
                _write_text(env_dst, pruned, mode=0o600)
                result["env_pruned"] = True
    return result


def sync_registry(spec: dict, paths: dict, apply: bool) -> dict:
    _agentcore(paths["engine"])
    from agentcore.colleague_registry import Actor, Registry
    reg_dir = paths["registry"].parent
    loose = bool(reg_dir.is_dir() and (reg_dir.stat().st_mode & 0o077))
    if not apply:
        return {"mode": "plan", "registry_dir_needs_tightening": loose}
    tightened = False
    if loose:
        os.chmod(reg_dir, 0o700)
        tightened = True
    registry = Registry(paths["registry"], profile_id=spec["team_id"], primary_id=spec["primary_id"])
    actor = Actor(spec["team_id"], spec["primary_id"])
    results = []
    for rid, role in sorted(spec["roles"].items()):
        define_req = f"caixuf-skills:define_role:{rid}:{_sha12(role['display_name'], role['duty'], role['boundaries'])}"
        results.append(registry.define_role(
            actor=actor, role_id=rid, label=role["display_name"], duty=role["duty"],
            boundaries=list(role["boundaries"]), request_id=define_req))
        hire_req = f"caixuf-skills:hire:{rid}:{_sha12(rid, rid, role['display_name'])}"
        results.append(registry.hire(
            actor=actor, member_id=rid, role_id=rid, display_name=role["display_name"],
            request_id=hire_req))
    return {"tightened_registry_dir": tightened, "results": results}


def sync_dirs(spec: dict, paths: dict, apply: bool) -> dict:
    made = []
    for rid in sorted(spec["roles"]):
        for path in (queue_dir(paths, rid), workspace_dir(paths, rid)):
            if apply:
                path.mkdir(parents=True, exist_ok=True)
                os.chmod(path, 0o700)
            made.append(str(path))
    return {"paths": made, "applied": apply}


def _systemd_env(key: str, value: str) -> str:
    clean = str(value).replace("\\", "").replace('"', "").replace("\n", " ").strip()
    return f'Environment="{key}={clean}"'


def render_unit(spec: dict, paths: dict, rid: str, role: dict) -> str:
    runner = paths["home"] / "worker" / f"{rid}-runner.json"
    env = [
        _systemd_env("DEV_MODEL_ROLE", rid),
        _systemd_env("DEV_MODEL_TIER", role["model_tier"]),
        _systemd_env("DEV_BUDGET", role.get("run_budget", 3600)),
        _systemd_env("DEV_MAX_TURNS", role.get("max_turns", 1000)),
        _systemd_env("DEV_WORKDIR", workspace_dir(paths, rid)),
        _systemd_env("DEV_EXTRA_WRITABLE_PATHS", os.pathsep.join(str(p) for p in spec["allowed_roots"])),
        _systemd_env("DEV_PROFILE_HOME", paths["home"]),
        _systemd_env("DEV_ENGINE_ROOT", paths["engine"]),
        _systemd_env("PYTHONPATH", paths["engine"]),
        _systemd_env("HERMES_HOME", paths["home"]),
        _systemd_env("DEV_EXPERT_DUTY", role["duty"]),
    ]
    exec_start = (
        f"{spec['python_bin']} -m agentcore.pool --root {queue_dir(paths, rid)} worker "
        f"--runner-config {runner} --workers {role.get('concurrency', 1)} "
        f"--timeout {role.get('timeout', 900)} --max-file {role.get('max_file', 2147483648)} "
        f"--backend stdlib"
    )
    return (
        "[Unit]\n"
        f"Description=Super Agent worker [{rid}] for {paths['profile']}\n"
        "After=network.target\n\n"
        "[Service]\nType=simple\nUMask=0077\n"
        + "\n".join(env) + "\n"
        f"ExecStart={exec_start}\n"
        "Restart=on-failure\nRestartSec=5\nKillMode=control-group\nTimeoutStopSec=30\n\n"
        "[Install]\nWantedBy=default.target\n"
    )


def sync_units(spec: dict, paths: dict, apply: bool, activate: bool) -> dict:
    entries = []
    for rid, role in sorted(spec["roles"].items()):
        runner = paths["home"] / "worker" / f"{rid}-runner.json"
        runner_text = json.dumps(
            [spec["python_bin"], str(paths["engine"] / "install" / "worker" / "dev_exec_runner.py")],
            ensure_ascii=False, indent=2) + "\n"
        unit = paths["units"] / f"superagent-worker-{paths['profile']}-{rid}.service"
        unit_text = render_unit(spec, paths, rid, role)
        entry = {"role": rid, "unit": str(unit), "runner": str(runner),
                 "unit_changed": (unit.read_text(encoding="utf-8") if unit.is_file() else "") != unit_text,
                 "runner_changed": (runner.read_text(encoding="utf-8") if runner.is_file() else "") != runner_text}
        if apply:
            if entry["runner_changed"]:
                _write_text(runner, runner_text, mode=0o600)
            if entry["unit_changed"]:
                entry["backup"] = _backup(unit)
                _write_text(unit, unit_text, mode=0o644)
        entries.append(entry)
    if apply and activate:
        subprocess.run(["systemctl", "--user", "daemon-reload"], check=False, capture_output=True, text=True)
        for entry in entries:
            name = Path(entry["unit"]).name
            proc = subprocess.run(["systemctl", "--user", "enable", "--now", name],
                                  check=False, capture_output=True, text=True)
            entry["activate"] = {"rc": proc.returncode, "stderr": proc.stderr.strip()[:200]}
    return {"units": entries, "applied": apply, "activated": bool(apply and activate)}


def _same_tree(left: Path, right: Path) -> bool:
    cmp = filecmp.dircmp(left, right, ignore=["__pycache__"])
    if cmp.left_only or cmp.right_only or cmp.diff_files or cmp.funny_files:
        return False
    return all(_same_tree(left / sub, right / sub) for sub in cmp.common_dirs)


def _install_tree(src: Path, dst: Path, apply: bool) -> str:
    if dst.exists():
        return "UNCHANGED" if _same_tree(src, dst) else "CONFLICT"
    if apply:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return "INSTALL"


def sync_skills(spec: dict, paths: dict, apply: bool) -> dict:
    rows = []
    shared = list(spec.get("shared_skills") or [])
    every = sorted(set(shared) | {s for role in spec["roles"].values() for s in (role.get("skills") or [])})
    for name in every:
        src = _skill_source(name)
        if src is None:
            rows.append({"skill": name, "where": "home", "status": "MISSING"})
            continue
        rows.append({"skill": name, "where": "home",
                     "status": _install_tree(src, paths["home"] / "skills" / name, apply)})
    for rid, role in sorted(spec["roles"].items()):
        for name in role.get("skills") or []:
            src = _skill_source(name)
            if src is None:
                continue
            rows.append({"skill": name, "where": rid,
                         "status": _install_tree(src, role_dir(paths, rid) / "skills" / name, apply)})
    return {"rows": rows, "applied": apply}


def verify(spec: dict, paths: dict, require_active: bool = False) -> dict:
    import yaml
    _agentcore(paths["engine"])
    from agentcore.role_base import load_base_profiles, validate_role_profile
    problems: list[str] = []
    checks: dict[str, object] = {}
    try:
        expected = build_pack(spec, paths["engine"])
        pack_path = REPO / "roles" / "roster.json"
        actual = pack_path.read_text(encoding="utf-8") if pack_path.is_file() else ""
        checks["roster_pack"] = actual == expected
        if not checks["roster_pack"]:
            problems.append("roster.json 与 roles_spec 不一致（跑 --apply）")
    except Exception as exc:  # noqa: BLE001
        checks["roster_pack"] = False
        problems.append(f"roster_pack_error: {exc}")
    roles_db: set[str] = set()
    members_db: set[str] = set()
    if paths["registry"].is_file():
        con = sqlite3.connect(f"file:{paths['registry']}?mode=ro", uri=True)
        try:
            roles_db = {row[0] for row in con.execute("SELECT role_id FROM colleague_roles")}
            members_db = {row[0] for row in con.execute("SELECT member_id FROM colleague_members WHERE status='active'")}
        finally:
            con.close()
    else:
        problems.append("registry_missing")
    profiles = load_base_profiles()
    for rid, role in sorted(spec["roles"].items()):
        profile = role_dir(paths, rid)
        soul = profile / "SOUL.md"
        advisory = validate_role_profile(role["base"], profile) if soul.is_file() else ["SOUL.md 缺失"]
        checks[f"{rid}.soul"] = not advisory
        problems += [f"{rid}: {item}" for item in advisory]
        cfg = profile / "config.yaml"
        if not cfg.is_file():
            checks[f"{rid}.config"] = False
            problems.append(f"{rid}: 角色 config.yaml 缺失")
        else:
            data = yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}
            enabled = set((data.get("plugins") or {}).get("enabled") or [])
            forbidden = set(profiles.get(role["base"], {}).get("forbidden_plugins") or [])
            bad = sorted(enabled & forbidden)
            checks[f"{rid}.config"] = not bad
            if bad:
                problems.append(f"{rid}: 角色启用了基类禁用插件 {bad}")
            feishu_on = (((data.get("platforms") or {}).get("feishu") or {}).get("enabled") is True)
            checks[f"{rid}.platform_feishu_off"] = not feishu_on
            if feishu_on:
                problems.append(f"{rid}: 角色 config 仍启用 platforms.feishu（跑 --apply）")
        checks[f"{rid}.registry"] = rid in roles_db and rid in members_db
        if not checks[f"{rid}.registry"]:
            problems.append(f"{rid}: 名册缺角色或成员")
        for label, path in (("queue", queue_dir(paths, rid)), ("workspace", workspace_dir(paths, rid))):
            checks[f"{rid}.{label}"] = path.is_dir()
            if not path.is_dir():
                problems.append(f"{rid}: {label} 目录缺失 {path}")
        unit = paths["units"] / f"superagent-worker-{paths['profile']}-{rid}.service"
        runner = paths["home"] / "worker" / f"{rid}-runner.json"
        checks[f"{rid}.unit"] = unit.is_file() and runner.is_file()
        if not checks[f"{rid}.unit"]:
            problems.append(f"{rid}: worker 单元或 runner 配置缺失")
        if unit.is_file():
            proc = subprocess.run(["systemctl", "--user", "is-active", unit.name],
                                  check=False, capture_output=True, text=True)
            state = proc.stdout.strip()
            checks[f"{rid}.active"] = state
            if require_active and state != "active":
                problems.append(f"{rid}: worker 未运行（{state}）")
        for skill in role.get("skills") or []:
            for where in (paths["home"] / "skills" / skill, profile / "skills" / skill):
                ok = (where / "SKILL.md").is_file()
                checks[f"{rid}.skill.{skill}.{where.parent.parent.name}"] = ok
                if not ok:
                    problems.append(f"{rid}: 技能未安装 {where}")
    for skill in spec.get("shared_skills") or []:
        ok = (paths["home"] / "skills" / skill / "SKILL.md").is_file()
        checks[f"shared.skill.{skill}"] = ok
        if not ok:
            problems.append(f"shared: 技能未安装 {skill}")
    config = paths["home"] / "config.yaml"
    if config.is_file():
        data = yaml.safe_load(config.read_text(encoding="utf-8")) or {}
        entries = (data.get("plugins") or {}).get("entries") or {}
        settings = (entries.get("durable-dispatch") or {}).get("settings") or {}
        colleagues = settings.get("colleagues") or {}
        ok = settings.get("roster_registry_path") == str(paths["registry"]) and all(
            rid in colleagues for rid in spec["roles"])
        checks["site.dispatch"] = ok
        if not ok:
            problems.append("站点 config.yaml 缺 roster_registry_path 或 colleagues 条目")
        catalog = ((entries.get("colleague-catalog") or {}).get("settings") or {}).get("roles") or {}
        checks["site.catalog"] = all(rid in catalog for rid in spec["roles"])
        if not checks["site.catalog"]:
            problems.append("站点 colleague-catalog 缺角色条目")
    else:
        problems.append("site_config_missing")
    return {"ok": not problems, "problems": problems, "checks": checks}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="caixuf_skills 角色同步与自愈")
    ap.add_argument("--spec", default=str(REPO / "roles" / "roles_spec.json"))
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--hermes-dir", default="")
    ap.add_argument("--frontdesk-profile", default="")
    ap.add_argument("--local", default=str(REPO / "roles" / LOCAL_SPEC_NAME),
                    help="本机 override 文件（默认 roles/local.json，不进版本库）")
    ap.add_argument("--engine-root", default="")
    ap.add_argument("--state-root", default="")
    ap.add_argument("--workspace-root", default="")
    ap.add_argument("--registry-path", default="")
    ap.add_argument("--team-id", default="")
    ap.add_argument("--primary-id", default="")
    ap.add_argument("--python-bin", default="")
    ap.add_argument("--allowed-root", action="append", default=[],
                    help="可重复；覆盖 spec 的 allowed_roots")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--doctor-roles", action="store_true")
    ap.add_argument("--verify-config", action="store_true")
    ap.add_argument("--no-activate", action="store_true")
    ap.add_argument("--require-active", action="store_true")
    ap.add_argument("--rewrite-site-roles", action="store_true",
                    help="就地重写站点 config.yaml 里已存在的角色块（会覆盖对它们的手工修改）")
    args = ap.parse_args(argv)
    spec = load_spec(Path(args.spec))
    profile = args.frontdesk_profile or str(spec.get("profile") or "")
    spec = resolve_spec(
        spec,
        profile=profile,
        local=Path(args.local),
        overrides={
            "engine_root": args.engine_root,
            "state_root": args.state_root,
            "workspace_root": args.workspace_root,
            "registry_path": args.registry_path,
            "team_id": args.team_id,
            "primary_id": args.primary_id,
            "python_bin": args.python_bin,
            "allowed_roots": args.allowed_root,
        },
    )
    paths = spec_paths(spec, args.hermes_dir, profile)
    problems = validate_spec(spec) + validate_catalog(spec, paths["engine"])
    if problems:
        print(json.dumps({"ok": False, "problems": problems}, ensure_ascii=False, indent=2))
        return 1
    if args.verify_config and not (args.apply or args.doctor_roles):
        report = verify(spec, paths, require_active=args.require_active)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1
    apply = args.apply or args.doctor_roles
    report: dict[str, object] = {"mode": "apply" if apply else "plan", "host": args.host,
                                "home": str(paths["home"]), "roles": sorted(spec["roles"])}
    report["pack"] = sync_pack(spec, paths, apply)
    report["souls"] = [sync_soul(spec, paths, rid, role, apply) for rid, role in sorted(spec["roles"].items())]
    report["configs"] = [sync_role_config(spec, paths, rid, role, apply) for rid, role in sorted(spec["roles"].items())]
    report["registry"] = sync_registry(spec, paths, apply)
    report["dirs"] = sync_dirs(spec, paths, apply)
    report["skills"] = sync_skills(spec, paths, apply)
    report["site_config"] = sync_site_config(spec, paths, apply,
                                               rewrite_roles=args.rewrite_site_roles)
    report["units"] = sync_units(spec, paths, apply, activate=not args.no_activate)
    if apply:
        report["verify"] = verify(spec, paths, require_active=args.require_active)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if apply:
        return 0 if report["verify"]["ok"] else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
