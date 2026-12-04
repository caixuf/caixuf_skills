#!/usr/bin/env python3
"""清洗表格数据：归一列名、单位标签与日期格式，标注空值，输出差异摘要。

用法：
    clean_table.py INPUT.csv --out OUTPUT.csv
    clean_table.py INPUT.csv --out OUTPUT.csv --field-map map.json --date-col 日期 --unit-col 重量
    clean_table.py INPUT.csv --out OUTPUT.csv --report report.md

输入不被修改，输出必须是新文件。退出码：0 完成，1 参数或数据错误，2 输入读取失败。
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import date
from pathlib import Path

HEADER_SYNONYMS = {
    "名字": "姓名",
    "客户姓名": "姓名",
    "手机": "手机号",
    "电话": "手机号",
    "联系电话": "手机号",
    "邮件": "邮箱",
    "E-mail": "邮箱",
    "时间": "日期",
    "下单日期": "日期",
    "成交时间": "日期",
    "总额": "金额",
    "合计": "金额",
    "实付": "金额",
    "订单状态": "状态",
    "当前状态": "状态",
    "说明": "备注",
    "remark": "备注",
}

UNIT_SYNONYMS = {
    "克": "g",
    "g": "g",
    "G": "g",
    "千克": "kg",
    "公斤": "kg",
    "kg": "kg",
    "KG": "kg",
    "厘米": "cm",
    "cm": "cm",
    "毫米": "mm",
    "mm": "mm",
    "米": "m",
    "m": "m",
    "元": "元",
    "块": "元",
    "万元": "万元",
    "％": "%",
}

DATE_PATTERNS = (
    re.compile(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$"),
    re.compile(r"^(\d{4})年(\d{1,2})月(\d{1,2})日$"),
    re.compile(r"^(\d{4})(\d{2})(\d{2})$"),
)

VALUE_WITH_UNIT = re.compile(r"^\s*(-?[0-9]+(?:\.[0-9]+)?)\s*([^\d\s]*)\s*$")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="清洗表格数据并输出差异摘要，不修改输入文件。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("input", help="输入表格文件，分隔符为逗号或制表符")
    parser.add_argument("--out", help="输出文件路径，默认在输入旁边生成清洗后的副本")
    parser.add_argument("--delimiter", help="指定分隔符，默认自动识别")
    parser.add_argument("--field-map", help="列名映射 JSON 文件，形如 原始列名 到 标准列名")
    parser.add_argument("--date-col", action="append", default=[], help="日期列名，可重复")
    parser.add_argument("--unit-col", action="append", default=[], help="带单位的数值列名，可重复")
    parser.add_argument("--unit-map", help="单位标签映射 JSON 文件，覆盖内置映射")
    parser.add_argument("--empty-marker", default="未填", help="空值标记，默认 未填")
    parser.add_argument("--report", help="把差异摘要写到文件，默认打印到标准输出")
    return parser.parse_args(argv)


def load_json(path):
    if not path:
        return {}
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("映射文件必须是对象")
    return {str(key): str(value) for key, value in data.items()}


def detect_delimiter(sample):
    try:
        return csv.Sniffer().sniff(sample, delimiters=",	;").delimiter
    except csv.Error:
        return ","


def normalize_header(name, field_map):
    text = " ".join(str(name).split())
    if text in field_map:
        return field_map[text]
    return HEADER_SYNONYMS.get(text, text.replace(" ", "_"))


def normalize_date(value):
    text = value.strip()
    for pattern in DATE_PATTERNS:
        matched = pattern.match(text)
        if matched:
            year, month, day = (int(part) for part in matched.groups())
            try:
                return date(year, month, day).isoformat(), True
            except ValueError:
                return value, False
    return value, False


def normalize_unit_value(value, unit_map):
    matched = VALUE_WITH_UNIT.match(value)
    if not matched:
        return value, False
    number, unit = matched.group(1), matched.group(2)
    if not unit:
        return value, False
    if unit in unit_map:
        return number + unit_map[unit], True
    return value, False


def same_path(left, right):
    try:
        return Path(left).resolve() == Path(right).resolve()
    except OSError:
        return False


def clean_table(rows, header, field_map, unit_map, date_cols, unit_cols, empty_marker):
    cleaned_header = [normalize_header(name, field_map) for name in header]
    changes = {name: 0 for name in cleaned_header}
    anomalies = {name: 0 for name in cleaned_header}
    empty_added = {name: 0 for name in cleaned_header}
    unit_changes = {name: 0 for name in cleaned_header}
    date_changes = {name: 0 for name in cleaned_header}
    out_rows = []
    for row in rows:
        values = []
        for index, name in enumerate(cleaned_header):
            raw = row[index] if index < len(row) else ""
            value = " ".join(str(raw).split())
            if not value:
                values.append(empty_marker)
                empty_added[name] += 1
                continue
            if name in date_cols:
                new_value, ok = normalize_date(value)
                if ok:
                    if new_value != value:
                        date_changes[name] += 1
                        changes[name] += 1
                    values.append(new_value)
                else:
                    anomalies[name] += 1
                    values.append(value)
                continue
            if name in unit_cols:
                new_value, ok = normalize_unit_value(value, unit_map)
                if ok:
                    if new_value != value:
                        unit_changes[name] += 1
                        changes[name] += 1
                    values.append(new_value)
                else:
                    anomalies[name] += 1
                    values.append(value)
                continue
            if value != str(raw):
                changes[name] += 1
            values.append(value)
        out_rows.append(values)
    return cleaned_header, out_rows, changes, anomalies, empty_added, unit_changes, date_changes


def render_summary(input_path, output_path, header, original_header, rows, stats):
    changes, anomalies, empty_added, unit_changes, date_changes = stats
    lines = ["清洗对象：" + str(input_path), "输出文件：" + str(output_path)]
    lines.append("范围：" + str(len(rows)) + " 行，" + str(len(header)) + " 列")
    lines.append("")
    lines.append("一、列名变更")
    renamed = 0
    for before, after in zip(original_header, header):
        if before != after:
            renamed += 1
            lines.append("  " + before + " -> " + after)
    if not renamed:
        lines.append("  无")
    lines.append("")
    lines.append("二、按列统计改动")
    for name in header:
        lines.append(
            "  " + name + "：改动 " + str(changes[name]) + " 个单元格，异常 " + str(anomalies[name]) + " 个"
        )
    lines.append("")
    lines.append("三、空值标注")
    total_empty = sum(empty_added.values())
    lines.append("  新增空值标记 " + str(total_empty) + " 处")
    for name in header:
        if empty_added[name]:
            lines.append("    " + name + "：" + str(empty_added[name]) + " 处")
    lines.append("")
    lines.append("四、单位归一")
    for name in header:
        if unit_changes[name]:
            lines.append("  " + name + "：标签改动 " + str(unit_changes[name]) + " 处，数值未变")
    lines.append("")
    lines.append("五、日期归一")
    for name in header:
        if date_changes[name]:
            lines.append("  " + name + "：改动 " + str(date_changes[name]) + " 处")
    total_anomaly = sum(anomalies.values())
    lines.append("")
    lines.append("六、异常与未处理")
    lines.append("  异常单元格 " + str(total_anomaly) + " 处，原样保留")
    lines.append("  未做数量级换算，未删除任何行")
    lines.append("")
    lines.append("七、待确认清单")
    if total_anomaly:
        for name in header:
            if anomalies[name]:
                lines.append(
                    "  " + name + " 有 " + str(anomalies[name]) + " 个异常值，原样保留，请确认处理方式"
                )
    else:
        lines.append("  无")
    return "\n".join(lines)


def main(argv=None):
    args = parse_args(argv)
    source = Path(args.input)
    if not source.is_file():
        print("输入文件不存在：" + str(source), file=sys.stderr)
        return 2
    output = Path(args.out) if args.out else source.with_name(source.stem + ".clean.csv")
    if same_path(source, output):
        print("输出不能覆盖输入文件，请换一个输出路径。", file=sys.stderr)
        return 1
    try:
        field_map = load_json(args.field_map)
        unit_map = dict(UNIT_SYNONYMS)
        unit_map.update(load_json(args.unit_map))
    except json.JSONDecodeError as exc:
        print("映射文件不是合法 JSON：" + str(exc), file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print("映射文件有问题：" + str(exc), file=sys.stderr)
        return 2

    try:
        content = source.read_text(encoding="utf-8-sig")
    except OSError as exc:
        print("读不到输入文件：" + str(exc), file=sys.stderr)
        return 2

    delimiter = args.delimiter or detect_delimiter(content[:4096])
    reader = csv.reader(content.splitlines(), delimiter=delimiter)
    try:
        original_header = next(reader)
    except StopIteration:
        print("输入文件没有表头行。", file=sys.stderr)
        return 1
    rows = [row for row in reader if any(cell.strip() for cell in row)]

    header, out_rows, changes, anomalies, empty_added, unit_changes, date_changes = clean_table(
        rows,
        original_header,
        field_map,
        unit_map,
        set(args.date_col),
        set(args.unit_col),
        args.empty_marker,
    )
    duplicates = sorted({name for name in header if header.count(name) > 1})
    if duplicates:
        print("归一后出现重名列，请先确认以哪一列为准：" + "、".join(duplicates), file=sys.stderr)
        return 1

    try:
        with output.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(header)
            writer.writerows(out_rows)
    except OSError as exc:
        print("写不出文件：" + str(exc), file=sys.stderr)
        return 2

    summary = render_summary(
        source, output, header, original_header, rows,
        (changes, anomalies, empty_added, unit_changes, date_changes),
    )
    if args.report:
        Path(args.report).write_text(summary + "\n", encoding="utf-8")
        print("已写出：" + str(output))
        print("差异摘要已写出：" + str(args.report))
    else:
        print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
