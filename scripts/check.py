#!/usr/bin/env python3
"""North Light 原则检查（v0.2）。

用法：python3 scripts/check.py

v0.2 修订：
  v0.1 的「暖色不许做背景」和「阴影必须是蓝的」两条被撤回 —— 它们把
  这套配色的主角（米色墙面）禁掉了，后者也只在客厅成立。现在检查的是
  更抽象、更站得住的两条：

  原则 1  暖是环境，蓝是透光
          · 蓝不许做实心填充（handle 例外）
          · 任何用蓝的地方附近必须有玻璃配方（.nl-glass / backdrop-filter）
  原则 2  阴影继承环境色，从不中性、从不黑
          · 禁止纯黑
          · 禁止色值恰好中性的灰（|B−R| <= 7）
"""
import re
import sys
from pathlib import Path

# Windows 控制台默认 GBK，输出 ✓ / ✗ 会 UnicodeEncodeError。
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parent.parent
SCAN = [p for p in ROOT.rglob("*") if p.suffix in {".css", ".html", ".ts", ".tsx"}]
SKIP = {"node_modules", "render", ".git"}

# 唯一允许的实心蓝：亚克力把手，以及墨水蓝做的小面积 UI（按钮、选中）。
# 面积判断交给 review——脚本只拦「拿蓝色刷墙」。
SOLID_BLUE_OK = {"#24566f", "#356b87", "#2f6480", "#31648b"}

# 色卡（class="sw"）本身就是把颜色实心展示出来，那是它的用途，不是刷面积。
SWATCH_HINT = 'class="sw"'


def hexrgb(h):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def is_blue(h):
    r, g, b = hexrgb(h)
    return b - r >= 25


def is_neutral_gray(h):
    r, g, b = hexrgb(h)
    return abs(b - r) <= 7


def main() -> int:
    problems = []
    warnings = []

    for path in SCAN:
        if any(s in path.parts for s in SKIP):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        has_glass = "backdrop-filter" in text or ".nl-glass" in text
        lines = text.splitlines()

        for i, line in enumerate(lines, 1):
            low = line.lower()
            loc = f"{path.relative_to(ROOT)}:{i}"

            # 原则 2 · 纯黑
            if re.search(r"#000(?![0-9a-f])|#000000\b", low):
                problems.append(f"{loc}  纯黑 —— 原则 2（阴影继承环境色）")
            if re.search(r"rgba?\(\s*0\s*,\s*0\s*,\s*0", low):
                problems.append(f"{loc}  rgba(0,0,0) —— 原则 2")

            # 原则 1 · 蓝色实心填充
            bg = re.search(r"background(?:-color)?\s*:\s*([^;]+)", low)
            if bg and SWATCH_HINT not in low:
                val = bg.group(1)
                solid = "gradient" not in val and "rgba" not in val and "rgb(" not in val
                if solid:
                    for h in re.findall(r"#[0-9a-f]{6}", val):
                        if is_blue(h) and h not in SOLID_BLUE_OK:
                            problems.append(f"{loc}  蓝色 {h} 做实心填充 —— 原则 1")

        # 原则 2 · 中性灰（只查十六进制色值定义）
        for i, line in enumerate(lines, 1):
            for h in re.findall(r"#[0-9a-f]{6}\b", line.lower()):
                if is_neutral_gray(h) and h not in {"#ffffff", "#fafafa", "#fafcfd"}:
                    warnings.append(
                        f"{path.relative_to(ROOT)}:{i}  {h} 接近中性灰（B−R={hexrgb(h)[2]-hexrgb(h)[0]:+d}）"
                    )

        # 原则 1 · 用了蓝却没有玻璃配方
        if re.search(r"var\(--nl-sky", text) and not has_glass:
            warnings.append(f"{path.relative_to(ROOT)}  用了 sky 系列但没有玻璃配方 —— 原则 1")

    if problems:
        print(f"✗ {len(problems)} 处违规\n")
        for p in problems:
            print("  " + p)
        print("\n规则见 docs/principles.md")
        return 1

    print("✓ 两条原则全部通过")
    if warnings:
        print(f"\n注意 {len(warnings)} 处（不阻断）：")
        for w in warnings:
            print("  " + w)
        print("\n中性灰若是有意的（例如纯白受光面），忽略即可。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
