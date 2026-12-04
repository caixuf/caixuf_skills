#!/usr/bin/env python3
"""从排期 JSON 生成 Markdown 排期表，并检查字段、日期顺序、状态取值与依赖引用。

用法：
    calendar_gen.py CALENDAR_JSON [--out FILE] [--lead-days 2] [--strict]

退出码：0 生成成功，1 校验不通过，2 输入读取失败。
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

REQUIRED_FIELDS = ("id", "date", "channel", "topic", "owner", "status")
STATUSES = ("idea", "drafting", "ready", "scheduled", "published", "held")
COLUMNS = ("日期", "渠道", "主题", "目标人群", "负责人", "状态", "依赖", "素材截止")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="生成 Markdown 排期表并做字段与顺序校验。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("calendar", help="排期 JSON 文件路径")
    parser.add_argument("--out", help="把排期表写到文件，默认打印到标准输出")
    parser.add_argument("--lead-days", type=int, default=2, help="素材截止日的默认提前天数，默认 2")
    parser.add_argument("--strict", action="store_true", help="把警告也当成失败")
    return parser.parse_args(argv)


def load_items(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    items = data.get("items") if isinstance(data, dict) else data
    if not isinstance(items, list):
        raise ValueError("排期文件需要是列表，或含有 items 列表的对象")
    return items


def parse_date(value):
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError:
        raise ValueError("日期要写成 YYYY-MM-DD：" + str(value)) from None


def check_items(items, lead_days):
    errors = []
    warnings = []
    seen = set()
    known_ids = set()
    for item in items:
        if not isinstance(item, dict):
            errors.append("条目必须是对象")
            continue
        known_ids.add(str(item.get("id", "")))
    for item in items:
        if not isinstance(item, dict):
            continue
        ident = str(item.get("id", ""))
        if not ident:
            errors.append("条目缺少 id")
        elif ident in seen:
            errors.append("id 重复：" + ident)
        seen.add(ident)
        for field in REQUIRED_FIELDS:
            if not str(item.get(field, "")).strip():
                errors.append("条目 " + (ident or "无 id") + " 缺少字段：" + field)
        raw_date = str(item.get("date", "")).strip()
        if raw_date:
            try:
                parse_date(raw_date)
            except ValueError as exc:
                errors.append("条目 " + (ident or "无 id") + " " + str(exc))
        status = str(item.get("status", "")).strip()
        if status and status not in STATUSES:
            errors.append("条目 " + (ident or "无 id") + " 状态取值非法：" + status)
        dependency = str(item.get("dependency", "")).strip()
        if dependency and dependency not in known_ids:
            warnings.append("条目 " + (ident or "无 id") + " 依赖的 id 不存在：" + dependency)
        if not str(item.get("audience", "")).strip():
            warnings.append("条目 " + (ident or "无 id") + " 缺目标人群，待确认")
    ordered = [item for item in items if isinstance(item, dict) and str(item.get("date", "")).strip()]
    try:
        dates = [parse_date(item["date"]) for item in ordered]
    except ValueError:
        dates = []
    for index in range(1, len(dates)):
        if dates[index] < dates[index - 1]:
            warnings.append("日期不是递增排列，生成时会按日期排序")
            break
    seen_channels = {}
    for item in ordered:
        try:
            key = (str(item.get("channel", "")).strip(), parse_date(item["date"]))
        except ValueError:
            continue
        if key in seen_channels:
            warnings.append("同一渠道同一天排了多条：" + str(key[0]) + " " + str(key[1]))
        seen_channels[key] = True
    return errors, warnings


def asset_due(item, lead_days):
    raw = str(item.get("asset_due", "")).strip()
    if raw:
        try:
            return parse_date(raw).isoformat(), ""
        except ValueError:
            pass
    try:
        day = parse_date(item["date"]) - timedelta(days=lead_days)
    except (KeyError, ValueError):
        return "", ""
    return day.isoformat(), "（推算）"


def render_table(items, lead_days):
    rows = []
    for item in items:
        if not isinstance(item, dict):
            continue
        due, mark = asset_due(item, lead_days)
        rows.append((
            str(item.get("date", "")),
            str(item.get("channel", "")),
            str(item.get("topic", "")),
            str(item.get("audience", "")) or "未定义",
            str(item.get("owner", "")),
            str(item.get("status", "")),
            str(item.get("dependency", "")),
            (due + mark) if due else "未定义",
        ))
    rows.sort(key=lambda row: (row[0], row[1]))
    lines = ["| " + " | ".join(COLUMNS) + " |",
             "|" + "|".join(["---"] * len(COLUMNS)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def main(argv=None):
    args = parse_args(argv)
    try:
        items = load_items(args.calendar)
    except json.JSONDecodeError as exc:
        print("排期文件不是合法 JSON：" + str(exc), file=sys.stderr)
        return 2
    except OSError as exc:
        print("读不到排期文件：" + str(exc), file=sys.stderr)
        return 2
    except ValueError as exc:
        print("排期内容不合法：" + str(exc), file=sys.stderr)
        return 2

    errors, warnings = check_items(items, args.lead_days)
    for item in warnings:
        print("警告：" + item, file=sys.stderr)
    for item in errors:
        print("错误：" + item, file=sys.stderr)
    if errors:
        return 1
    if warnings and args.strict:
        return 1

    table = render_table(items, args.lead_days)
    if args.out:
        Path(args.out).write_text(table + "\n", encoding="utf-8")
        print("已写出：" + args.out)
    else:
        print(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
