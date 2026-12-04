#!/usr/bin/env python3
"""校验结构化出图 brief，并渲染成可直接投喂的出图指令文本。

用法：
    brief_to_prompt.py BRIEF_JSON [--out FILE] [--strict]

字段说明见该技能的 references/prompt-template.md。
退出码：0 成功，1 校验不通过，2 输入读取失败。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

FIELD_ORDER = (
    ("subject", "主体"),
    ("style", "风格"),
    ("composition", "构图"),
    ("lighting", "光线"),
    ("palette", "配色"),
    ("aspect_ratio", "画幅"),
    ("text_overlay", "画面文字"),
    ("negatives", "不要"),
    ("notes", "补充"),
)

REQUIRED_FIELDS = ("subject", "style", "composition", "aspect_ratio")
MIN_NEGATIVES = 3
MAX_TEXT_LAYERS = 2
MAX_TEXT_CHARS = 12
COMMON_RATIOS = ("1:1", "2:3", "3:4", "3:2", "4:3", "9:16", "16:9", "2.35比1")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="校验结构化出图 brief 并渲染出图指令文本。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("brief", help="brief JSON 文件路径")
    parser.add_argument("--out", help="把渲染结果写到文件，默认打印到标准输出")
    parser.add_argument("--strict", action="store_true", help="把警告也当成失败")
    return parser.parse_args(argv)


def load_brief(path):
    text = Path(path).read_text(encoding="utf-8")
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("brief 顶层必须是对象")
    return data


def as_text(value):
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (list, tuple)):
        return "；".join(str(item).strip() for item in value if str(item).strip())
    return ""


def normalize_ratio(value):
    """把画幅写法统一成同一形式再比较。"""
    return value.replace("比", ":").replace(" ", "").lower()


def known_ratio(value):
    target = normalize_ratio(value)
    return any(normalize_ratio(item) == target for item in COMMON_RATIOS)


def validate_brief(brief):
    errors = []
    warnings = []
    for name in REQUIRED_FIELDS:
        if not as_text(brief.get(name)):
            errors.append("缺少必填字段：" + name)
    ratio = as_text(brief.get("aspect_ratio"))
    if ratio and not known_ratio(ratio):
        warnings.append("画幅比例不在常用清单里：" + ratio)
    negatives = brief.get("negatives")
    if not isinstance(negatives, list) or len(negatives) < MIN_NEGATIVES:
        errors.append("负面项至少要 " + str(MIN_NEGATIVES) + " 条")
    text_overlay = brief.get("text_overlay")
    if isinstance(text_overlay, list):
        if len(text_overlay) > MAX_TEXT_LAYERS:
            errors.append("画面文字最多 " + str(MAX_TEXT_LAYERS) + " 层")
        for item in text_overlay:
            if len(str(item).strip()) > MAX_TEXT_CHARS:
                warnings.append("画面文字偏长：" + str(item).strip())
    if as_text(brief.get("palette")) and not as_text(brief.get("text_overlay")):
        warnings.append("指定了强调色但没有画面文字，确认文字颜色怎么配")
    return errors, warnings


def render_prompt(brief):
    lines = []
    for key, label in FIELD_ORDER:
        value = as_text(brief.get(key))
        if value:
            lines.append(label + "：" + value)
    return "\n".join(lines)


def main(argv=None):
    args = parse_args(argv)
    try:
        brief = load_brief(args.brief)
    except json.JSONDecodeError as exc:
        print("brief 不是合法 JSON：" + str(exc), file=sys.stderr)
        return 2
    except OSError as exc:
        print("读不到 brief 文件：" + str(exc), file=sys.stderr)
        return 2
    except ValueError as exc:
        print("brief 内容不合法：" + str(exc), file=sys.stderr)
        return 2

    errors, warnings = validate_brief(brief)
    for item in warnings:
        print("警告：" + item, file=sys.stderr)
    for item in errors:
        print("错误：" + item, file=sys.stderr)
    if errors:
        return 1
    if warnings and args.strict:
        return 1

    prompt = render_prompt(brief)
    if args.out:
        Path(args.out).write_text(prompt + "\n", encoding="utf-8")
        print("已写出：" + args.out)
    else:
        print(prompt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
