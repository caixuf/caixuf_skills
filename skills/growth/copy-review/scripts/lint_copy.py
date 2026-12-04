#!/usr/bin/env python3
"""按渠道限制与用词清单检查文案长度、标签数、符号密度与夸大用词。

用法：
    lint_copy.py --platform xhs draft.txt
    lint_copy.py --platform wechat --title "标题草稿" draft.txt
    cat draft.txt | lint_copy.py --platform generic

退出码：0 检查完成，1 严格模式下发现问题，2 输入错误。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PLATFORMS = {
    "xhs": {"label": "小红书", "title": 20, "body": 1000, "tags": 10},
    "wechat": {"label": "公众号", "title": 30, "body": 2000, "tags": 5},
    "weibo": {"label": "微博", "title": None, "body": 2000, "tags": 5},
    "video": {"label": "短视频口播", "title": 30, "body": 300, "tags": 3},
    "generic": {"label": "通用", "title": 40, "body": 2000, "tags": 10},
}

BANNED_WORDS = (
    "最好", "第一", "唯一", "绝对", "永久", "百分百", "稳赚", "零风险",
    "包治", "根治", "无副作用", "国家级", "顶级", "必然", "最后机会",
)

EMOJI_RANGES = (
    (0x1F000, 0x1FAFF),
    (0x2600, 0x27BF),
    (0x2B00, 0x2BFF),
    (0xFE00, 0xFE0F),
    (0x1F1E6, 0x1F1FF),
)

TAG_PATTERN = re.compile(r"#([^\s#]+)")
URL_PATTERN = re.compile(r"https?://")
LATIN_PATTERN = re.compile(r"[A-Za-z]")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="按渠道限制与用词清单检查文案。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("files", nargs="*", help="文案文件；不给则从标准输入读")
    parser.add_argument(
        "--platform",
        choices=sorted(PLATFORMS),
        default="generic",
        help="渠道，默认 generic",
    )
    parser.add_argument("--title", help="标题文本，给了就一起检查")
    parser.add_argument("--max-exclaim", type=int, default=3, help="感叹号数量上限，默认 3")
    parser.add_argument("--strict", action="store_true", help="发现问题就返回非零退出码")
    return parser.parse_args(argv)


def char_count(text):
    return len("".join(text.split()))


def count_emoji(text):
    total = 0
    for char in text:
        code = ord(char)
        for low, high in EMOJI_RANGES:
            if low <= code <= high:
                total += 1
                break
    return total


def caps_ratio(text):
    latin = LATIN_PATTERN.findall(text)
    if not latin:
        return 0.0
    upper = sum(1 for char in latin if char.isupper())
    return upper / len(latin)


def read_inputs(files):
    if not files:
        return [("<标准输入>", sys.stdin.read())]
    items = []
    for name in files:
        try:
            items.append((name, Path(name).read_text(encoding="utf-8")))
        except OSError as exc:
            raise ValueError("读不到文案文件：" + str(exc)) from None
    return items


def check_one(name, text, title, rules, max_exclaim):
    issues = []
    notes = []
    body = char_count(text)
    if body > rules["body"]:
        issues.append("正文 " + str(body) + " 字，超过上限 " + str(rules["body"]) + " 字")
    else:
        notes.append("正文 " + str(body) + " 字，在上限内")
    if title is not None and rules["title"] is not None:
        title_len = char_count(title)
        if title_len > rules["title"]:
            issues.append("标题 " + str(title_len) + " 字，超过上限 " + str(rules["title"]) + " 字")
        else:
            notes.append("标题 " + str(title_len) + " 字，在上限内")
    tags = TAG_PATTERN.findall(text)
    if len(tags) > rules["tags"]:
        issues.append("话题标签 " + str(len(tags)) + " 个，超过上限 " + str(rules["tags"]) + " 个")
    else:
        notes.append("话题标签 " + str(len(tags)) + " 个")
    emoji = count_emoji(text)
    if emoji:
        issues.append("出现 " + str(emoji) + " 个表情或装饰符号，建议全部去掉")
    exclaim = text.count("!") + text.count("！")
    if exclaim > max_exclaim:
        issues.append("感叹号 " + str(exclaim) + " 个，超过上限 " + str(max_exclaim) + " 个")
    ratio = caps_ratio(text)
    if ratio > 0.6:
        issues.append("拉丁字母中大写占比 " + format(ratio * 100, ".0f") + " 百分比，全大写会显得用力")
    hits = [word for word in BANNED_WORDS if word in text]
    if hits:
        issues.append("出现夸大或风险用词：" + "、".join(hits))
    if URL_PATTERN.search(text):
        notes.append("含链接，放在末尾并确保关键信息不只出现在链接里")
    return issues, notes


def main(argv=None):
    args = parse_args(argv)
    rules = PLATFORMS[args.platform]
    try:
        inputs = read_inputs(args.files)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    problem_count = 0
    for name, text in inputs:
        issues, notes = check_one(name, text, args.title, rules, args.max_exclaim)
        print("[" + name + "] 渠道 " + rules["label"])
        for note in notes:
            print("  提示：" + note)
        for issue in issues:
            print("  问题：" + issue)
        if not issues:
            print("  机械检查未发现问题。")
        problem_count += len(issues)
        print("")
    print("共检查 " + str(len(inputs)) + " 段文案，问题 " + str(problem_count) + " 项。")
    print("提示：机械检查看不出事实错误、承诺与来源问题，语义自检要另做。")
    if args.strict and problem_count:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
