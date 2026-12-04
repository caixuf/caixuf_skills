#!/usr/bin/env python3
"""探测 lark-cli 入口、版本与授权状态，只报告不修改。

用法:
    python3 scripts/lark_cli_probe.py [--json] [--timeout SECONDS]

退出码:
    0 = CLI 可用且已授权
    1 = 找不到可执行入口或无法执行
    2 = CLI 可用但未配置或未授权
    3 = 其他错误（版本命令或授权查询异常）
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ENV_KEY = "LARK_CLI"
NOTIFIER_ENV = {
    "LARKSUITE_CLI_NO_UPDATE_NOTIFIER": "1",
    "LARKSUITE_CLI_NO_SKILLS_NOTIFIER": "1",
}
SAFE_TOP_KEYS = ("ok", "identity")
SAFE_ERROR_KEYS = ("type", "subtype", "message", "hint")
SAFE_IDENTITY_KEYS = ("status", "userName", "openId", "tokenStatus")
NOT_AUTHORIZED_TYPES = {"config", "authorization", "auth"}
NOT_AUTHORIZED_SUBTYPES = {"not_configured", "not_logged_in", "missing_scope", "unauthorized"}


def candidate_paths():
    """按优先级列出可能的 lark-cli 入口。"""
    home = Path.home()
    out = []
    env = os.environ.get(ENV_KEY)
    if env:
        out.append(Path(env).expanduser())
    which = shutil.which("lark-cli")
    if which:
        out.append(Path(which))
    for base in (".npm-global/bin", ".minimax/bin", ".local/bin"):
        out.append(home / base / "lark-cli")
    seen = set()
    uniq = []
    for path in out:
        key = str(path)
        if key in seen:
            continue
        seen.add(key)
        uniq.append(path)
    return uniq


def resolve_entry():
    for path in candidate_paths():
        if path.is_file() and os.access(path, os.X_OK):
            return path
    return None


def run(argv, timeout):
    env = dict(os.environ)
    env.update(NOTIFIER_ENV)
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=timeout,
                              env=env, check=False)
    except FileNotFoundError:
        return 127, "", "not found"
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except OSError as exc:
        return 126, "", str(exc)
    return proc.returncode, proc.stdout, proc.stderr


def parse_json(text):
    text = (text or "").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def summarize_auth(payload):
    """只保留白名单字段，避免把 token 之类的东西打印出来。"""
    if not isinstance(payload, dict):
        return {"parsed": False}
    out = {key: payload.get(key) for key in SAFE_TOP_KEYS if key in payload}
    error = payload.get("error")
    if isinstance(error, dict):
        out["error"] = {key: error.get(key) for key in SAFE_ERROR_KEYS if key in error}
    identities = payload.get("identities")
    if isinstance(identities, dict):
        picked = {}
        for kind, value in identities.items():
            if isinstance(value, dict):
                picked[kind] = {key: value.get(key) for key in SAFE_IDENTITY_KEYS if key in value}
        if picked:
            out["identities"] = picked
    return out


def classify_auth(payload, code):
    if payload.get("ok") is True:
        return 0, "ready"
    error = payload.get("error") if isinstance(payload.get("error"), dict) else {}
    etype = str(error.get("type") or "")
    subtype = str(error.get("subtype") or "")
    if etype in NOT_AUTHORIZED_TYPES or subtype in NOT_AUTHORIZED_SUBTYPES:
        return 2, subtype or etype or "not_authorized"
    return 3, subtype or etype or "auth_failed"


def probe(timeout):
    entry = resolve_entry()
    if entry is None:
        return 1, {"entry": None, "reason": "lark-cli_not_found",
                   "candidates": [str(p) for p in candidate_paths()]}
    report = {"entry": str(entry)}
    code, out, err = run([str(entry), "--version"], timeout)
    lines = (out or err).strip().splitlines()
    report["version_exit"] = code
    report["version"] = lines[0] if lines else ""
    if code != 0:
        return 1, dict(report, reason="version_failed", stderr=err.strip()[:400])
    code, out, err = run([str(entry), "auth", "status", "--json", "--verify"], timeout)
    report["auth_exit"] = code
    payload = parse_json(out) or parse_json(err)
    report["auth"] = summarize_auth(payload)
    if payload is None:
        return 3, dict(report, reason="auth_unparsed", stderr=err.strip()[:400])
    status, reason = classify_auth(payload, code)
    return status, dict(report, reason=reason)


def main(argv=None):
    parser = argparse.ArgumentParser(description="探测 lark-cli 入口、版本与授权状态（只读）")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--timeout", type=int, default=30, help="单条命令超时秒数，默认 30")
    args = parser.parse_args(argv)
    code, report = probe(max(1, args.timeout))
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return code
    print("entry   =", report.get("entry"))
    print("version =", report.get("version"))
    print("auth    =", json.dumps(report.get("auth"), ensure_ascii=False))
    print("reason  =", report.get("reason"))
    if report.get("candidates"):
        print("candidates =", report["candidates"])
    if report.get("stderr"):
        print("stderr  =", report["stderr"])
    return code


if __name__ == "__main__":
    sys.exit(main())
