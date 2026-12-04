#!/usr/bin/env python3
"""扫描工作区里的残留文件、产物目录、临时文件与空目录，只报告不删除。

用法：
    scan_residue.py [ROOT] [--max-size-mb 5] [--include-ignored] [--git] [--json]

退出码：0 扫描完成，1 输入错误。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

RESIDUE_DIRS = {
    "编译缓存": ("__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
                 ".ipynb_checkpoints", ".tox", ".nox"),
    "打包产物": ("dist", "build", "target", ".next"),
    "依赖目录": ("node_modules", "vendor"),
}

RESIDUE_SUFFIXES = {
    "编译缓存": (".pyc", ".pyo"),
    "临时文件": (".tmp", ".temp", ".swp", ".swo", ".bak", ".orig", ".rej"),
    "日志": (".log",),
    "覆盖率": (".coverage",),
}

RESIDUE_NAMES = {
    "系统垃圾": (".DS_Store", "Thumbs.db"),
}

SENSITIVE_SUFFIXES = (".pem", ".key", ".p12", ".pfx")
SENSITIVE_NAMES = (".env", "id_rsa", "credentials", "secrets")
SKIP_DIRS = (".git",)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="扫描工作区残留并分类输出，只读不删。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("root", nargs="?", default=".", help="要扫描的目录，默认当前目录")
    parser.add_argument("--max-size-mb", type=float, default=5.0, help="大文件阈值，单位兆，默认 5")
    parser.add_argument("--include-ignored", action="store_true", help="连被忽略的目录一起扫")
    parser.add_argument("--git", action="store_true", help="额外列出 git 未跟踪文件")
    parser.add_argument("--json", action="store_true", help="输出机器可读格式")
    return parser.parse_args(argv)


def temp_root():
    try:
        candidate = Path(tempfile.gettempdir()).resolve()
    except (OSError, RuntimeError):
        return None
    if candidate == Path(candidate.anchor):
        return None
    return candidate


def under(path, parent):
    if parent is None:
        return False
    try:
        path.resolve().relative_to(parent)
        return True
    except (ValueError, OSError):
        return False


def dir_category(name):
    for category, names in RESIDUE_DIRS.items():
        if name in names:
            return category
    return None


def file_category(path):
    name = path.name
    if name in RESIDUE_NAMES["系统垃圾"]:
        return "系统垃圾"
    for category, suffixes in RESIDUE_SUFFIXES.items():
        if name.endswith(suffixes):
            return category
    if name.startswith(".env"):
        return "敏感文件"
    if name.endswith(SENSITIVE_SUFFIXES) or name.startswith(SENSITIVE_NAMES):
        return "敏感文件"
    return None


def dir_size(path):
    total = 0
    for current, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            try:
                total += (Path(current) / name).stat().st_size
            except OSError:
                continue
    return total


def scan(root, max_bytes, include_ignored):
    report = {}
    empty_dirs = []
    large = []
    temp_dir = temp_root()
    for current, dirs, files in os.walk(root, topdown=True, followlinks=False):
        here = Path(current)
        keep = []
        for name in dirs:
            child = here / name
            category = dir_category(name)
            if category is None and not include_ignored and name in SKIP_DIRS:
                continue
            if category is None and under(child, temp_dir):
                category = "系统临时目录"
            if category is not None:
                size = dir_size(child)
                report.setdefault(category, []).append(
                    {"path": str(child), "kind": "dir", "size": size}
                )
                continue
            keep.append(name)
        dirs[:] = keep
        if not dirs and not files:
            empty_dirs.append(str(here))
        for name in files:
            path = here / name
            if path.is_symlink():
                continue
            category = file_category(path)
            try:
                size = path.stat().st_size
            except OSError:
                size = 0
            if category is not None:
                report.setdefault(category, []).append(
                    {"path": str(path), "kind": "file", "size": size}
                )
            elif size > max_bytes:
                large.append({"path": str(path), "kind": "file", "size": size})
    if large:
        report["大文件"] = large
    if empty_dirs:
        report["空目录"] = [{"path": item, "kind": "dir", "size": 0} for item in empty_dirs]
    return report


def git_untracked(root):
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain", "--untracked-files=all"],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if result.returncode != 0:
        return []
    items = []
    for raw in result.stdout.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("?? "):
            items.append({"path": line[3:].strip(), "kind": "file", "size": 0})
        else:
            items.append({"path": line, "kind": "change", "size": 0})
    return items


def render(root, report, untracked):
    lines = ["盘点范围：" + str(root)]
    total_items = 0
    total_size = 0
    for category in sorted(report):
        entries = report[category]
        size = sum(item["size"] for item in entries)
        total_items += len(entries)
        total_size += size
        lines.append("")
        lines.append(category + "（" + str(len(entries)) + " 条，合计 " + str(size) + " 字节）")
        for item in sorted(entries, key=lambda entry: entry["path"]):
            lines.append("  " + item["path"] + "  " + str(item["size"]) + " 字节")
    if untracked:
        lines.append("")
        lines.append("git 未跟踪与改动（" + str(len(untracked)) + " 条）")
        for item in untracked:
            lines.append("  " + item["path"])
    lines.append("")
    lines.append("总体：" + str(total_items) + " 条，合计 " + str(total_size) + " 字节")
    lines.append("本脚本只读不删；删除动作需按报告逐条确认后由用户执行。")
    return "\n".join(lines)


def main(argv=None):
    args = parse_args(argv)
    root = Path(args.root).expanduser()
    if not root.is_dir():
        print("要扫描的目录不存在或不是目录：" + str(root), file=sys.stderr)
        return 1
    max_bytes = int(args.max_size_mb * 1024 * 1024)
    report = scan(root, max_bytes, args.include_ignored)
    untracked = git_untracked(root) if args.git else []
    if args.json:
        print(json.dumps(
            {"root": str(root), "report": report, "git": untracked},
            ensure_ascii=False,
            indent=2,
        ))
        return 0
    print(render(root, report, untracked))
    return 0


if __name__ == "__main__":
    sys.exit(main())
