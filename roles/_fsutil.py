"""角色同步共用的小工具：备份、原子写、指纹。"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import time
from pathlib import Path

STAMP = time.strftime("%Y%m%d-%H%M%S")


def sha12(*parts) -> str:
    blob = json.dumps(parts, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:12]


def backup(path: Path) -> str:
    if not path.is_file():
        return ""
    target = path.with_name(path.name + ".bak-sync-" + STAMP)
    shutil.copy2(path, target)
    return str(target)


def write_text(path: Path, text: str, *, mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.chmod(tmp, mode)
    os.replace(tmp, path)
