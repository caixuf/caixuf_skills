#!/usr/bin/env python3
"""计算前景与背景的 WCAG 对比度，并给出达标判断。

用法：
    contrast_check.py --pairs "ffffff,000000" --pairs "000000,ffffff"
    contrast_check.py --file pairs.txt
    contrast_check.py --std aaa --min-ratio 5.0

pairs.txt 每行写 前景,背景，可选第三列写标签。不给任何参数时从标准输入读。
退出码：0 全部达标，1 存在不达标，2 输入错误。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

THRESHOLDS = {
    "aa-large": 3.0,
    "aa": 4.5,
    "aaa": 7.0,
}


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="计算前景与背景的 WCAG 对比度并判断是否达标。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--pairs",
        action="append",
        metavar="FG,BG",
        help="一组颜色，前景与背景各一个十六进制值，可重复使用",
    )
    parser.add_argument("--file", help="颜色对文件，每行 前景,背景[,标签]")
    parser.add_argument(
        "--std",
        choices=sorted(THRESHOLDS),
        default="aa",
        help="达标线口径，默认 aa（正文 4.5 比 1）",
    )
    parser.add_argument("--min-ratio", type=float, help="自定义阈值，覆盖 --std")
    return parser.parse_args(argv)


def parse_color(value):
    text = value.strip().lstrip("#")
    if len(text) == 3:
        text = "".join(char * 2 for char in text)
    if len(text) != 6:
        raise ValueError("颜色要写成三位或六位十六进制：" + value)
    try:
        return tuple(int(text[index:index + 2], 16) for index in (0, 2, 4))
    except ValueError:
        raise ValueError("颜色含非法字符：" + value) from None


def channel_luminance(value):
    ratio = value / 255
    if ratio <= 0.03928:
        return ratio / 12.92
    return ((ratio + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb):
    red, green, blue = (channel_luminance(item) for item in rgb)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast_ratio(foreground, background):
    light = relative_luminance(parse_color(foreground))
    dark = relative_luminance(parse_color(background))
    if light < dark:
        light, dark = dark, light
    return (light + 0.05) / (dark + 0.05)


def collect_pairs(args):
    pairs = []
    for item in args.pairs or []:
        parts = [part.strip() for part in item.split(",")]
        if len(parts) != 2:
            raise ValueError("每组颜色要写成 前景,背景：" + item)
        pairs.append((parts[0], parts[1], ""))
    if args.file:
        content = Path(args.file).read_text(encoding="utf-8")
        for raw in content.splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = [part.strip() for part in line.split(",")]
            if len(parts) < 2:
                raise ValueError("颜色对要写成 前景,背景[,标签]：" + line)
            label = parts[2] if len(parts) > 2 else ""
            pairs.append((parts[0], parts[1], label))
    if not pairs:
        content = sys.stdin.read()
        for raw in content.splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = [part.strip() for part in line.split(",")]
            if len(parts) < 2:
                raise ValueError("颜色对要写成 前景,背景[,标签]：" + line)
            label = parts[2] if len(parts) > 2 else ""
            pairs.append((parts[0], parts[1], label))
    return pairs


def main(argv=None):
    args = parse_args(argv)
    threshold = args.min_ratio if args.min_ratio is not None else THRESHOLDS[args.std]
    try:
        pairs = collect_pairs(args)
    except OSError as exc:
        print("读不到颜色对文件：" + str(exc), file=sys.stderr)
        return 2
    except ValueError as exc:
        print("输入不合法：" + str(exc), file=sys.stderr)
        return 2

    if not pairs:
        print("没有可检查的颜色对。用 --pairs 或 --file 指定。")
        return 0

    failed = 0
    for foreground, background, label in pairs:
        try:
            ratio = contrast_ratio(foreground, background)
        except ValueError as exc:
            print("输入不合法：" + str(exc), file=sys.stderr)
            return 2
        ok = ratio >= threshold
        if not ok:
            failed += 1
        prefix = (label + "：") if label else ""
        print(
            prefix
            + "前景 #"
            + foreground.strip().lstrip("#")
            + " 背景 #"
            + background.strip().lstrip("#")
            + " -> 对比度 "
            + format(ratio, ".2f")
            + ":1  "
            + ("达标" if ok else "不达标")
            + "（阈值 "
            + format(threshold, ".2f")
            + ":1）"
        )
    print("共检查 " + str(len(pairs)) + " 组，不达标 " + str(failed) + " 组。")
    print("提示：对比度只反映明暗差，不保证色相可辨。")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
