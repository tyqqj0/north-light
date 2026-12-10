#!/usr/bin/env python3
"""North Light 原则检查。

用法：python3 scripts/check.py
退出码 1 表示有违规。可挂 pre-commit。

三条原则里能自动查的部分：
  1. 冷光是空间，暖光是焦点 —— 暖色不许做背景
  2. 蓝不是颜料，是透光     —— 蓝色允许的用途是半透明 / 渐变 / handle
  3. 阴影是蓝的，黑色不存在 —— 禁止纯黑与中性灰
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCAN = [p for p in ROOT.rglob("*") if p.suffix in {".css", ".html", ".ts", ".tsx"}]
SKIP = {"node_modules", "render"}

# 暖色：只许出现在前景，不许做背景
WARM = {"#ff7442", "#ffc29b", "#c4471e", "#c19b6c", "#8e6b45"}
# 冷色中允许实心填充的（把手：现实里就是一块实心塑料）
SOLID_OK = {"#24548b"}

BLUE_DOMINANT = re.compile(r"^#([0-9a-f]{6})$")


def is_blue(hexv: str) -> bool:
    h = hexv.lstrip("#")
    r, b = int(h[0:2], 16), int(h[4:6], 16)
    return b - r >= 8


def main() -> int:
    problems = []

    for path in SCAN:
        if any(s in path.parts for s in SKIP):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for lineno, line in enumerate(text.splitlines(), 1):
            low = line.lower()
            loc = f"{path.relative_to(ROOT)}:{lineno}"

            # 原则 3a：纯黑
            if re.search(r"#000(?![0-9a-f])|#000000\b", low):
                problems.append(f"{loc}  纯黑 #000 —— 原则 3")
            if re.search(r"rgba?\(\s*0\s*,\s*0\s*,\s*0", low):
                problems.append(f"{loc}  rgba(0,0,0) —— 原则 3")

            # 原则 1：暖色做背景
            bg = re.search(r"(background|background-color)\s*:\s*([^;]+)", low)
            if bg:
                val = bg.group(2)
                for w in WARM:
                    if w in val and "gradient" not in val:
                        problems.append(f"{loc}  暖色 {w} 做背景 —— 原则 1")

            # 原则 2：蓝色实心填充
            if bg and "gradient" not in bg.group(2):
                val = bg.group(2)
                for h in re.findall(r"#[0-9a-f]{6}", val):
                    if is_blue(h) and h not in SOLID_OK and "rgba" not in val:
                        problems.append(f"{loc}  蓝色 {h} 做实心填充 —— 原则 2")

    if problems:
        print(f"✗ {len(problems)} 处违规\n")
        for p in problems:
            print("  " + p)
        print("\n规则见 docs/principles.md")
        return 1

    print("✓ 三条原则全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
