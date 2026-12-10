"""North Light — 生成平面图与剖面图（SVG）

图纸不渲染，直接画。理由：
  · 渲染出来的平面图被天花板挡住，看不出墙体
  · SVG 是文本，能进 git diff，能改标注，能在任何地方打开

运行：
    blender -b --factory-startup --python scene/diagram.py
    （或任意带 python3 的环境，本文件不依赖 bpy）

产出：
    docs/img/plan.svg      平面图
    docs/img/section.svg   两张垂直剖面
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "docs", "img")

# ---------------------------------------------------------------- 尺寸
# 与 build_scene.py 保持同步。
LIV = dict(x0=-1.80, x1=1.80, y0=-3.50, y1=1.90, h=2.70)
KIT = dict(x0=-3.05, x1=-1.80, y0=-0.70, y1=1.90, h=2.40)
WC = dict(x0=-3.05, x1=-1.80, y0=-2.60, y1=-0.70, h=2.30)
HALL = dict(x0=-4.30, x1=-1.80, y0=-3.50, y1=-2.60, h=2.40)
BED = dict(x0=1.80, x1=4.30, y0=-3.50, y1=1.90, h=2.60)

DOOR_X0, DOOR_X1 = -2.74, -2.10
DOOR_H = 2.00
GL_X0, GL_X1 = -2.50, -2.36
GL_Z0, GL_Z1 = 1.00, 1.86

KIT_DOOR = (0.30, 1.10)      # 厨房门洞 y
BED_DOOR = (-1.30, -0.50)    # 卧室门洞 y
ENTRY = (-3.30, -2.80)       # 入户门洞 y（在 x = HALL.x0）

# 配色
INK = "#2E2A24"
WALL = "#FFFFFF"
FLOOR_LIV = "#EFE3C9"
FLOOR_WC = "#F8EDD4"
FLOOR_KIT = "#E9DCC4"
FLOOR_HALL = "#EFE3C9"
FLOOR_BED = "#E8DCC6"
GLASS = "#B4D2E4"
GLASS_DEEP = "#8FB6CD"
PAPER = "#FBFAF6"
GRID = "#E7E2D6"


# ---------------------------------------------------------------- 平面图

def plan_svg():
    S = 100.0                 # 1 m -> 100 px
    OX, OY = 480.0, 420.0     # 原点

    def px(x):
        return OX + x * S

    def py(y):
        return OY - y * S

    def rect(x0, x1, y0, y1, fill, stroke="none", sw=0, extra=""):
        return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" '
                'fill="%s" stroke="%s" stroke-width="%.1f" %s/>'
                % (px(x0), py(y1), (x1 - x0) * S, (y1 - y0) * S,
                   fill, stroke, sw, extra))

    def wall(x0, x1, y0, y1):
        return rect(x0, x1, y0, y1, INK)

    def label(x, y, text, size=15, fill=INK, weight="400", anchor="middle"):
        return ('<text x="%.1f" y="%.1f" font-size="%d" fill="%s" '
                'font-weight="%s" text-anchor="%s">%s</text>'
                % (px(x), py(y), size, fill, weight, anchor, text))

    def win(x0, x1, y, vertical=False):
        """窗：画在墙上的双线"""
        if vertical:
            return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" '
                    'fill="%s" opacity="0.92"/>'
                    % (px(y) - 6, py(x1), 12, (x1 - x0) * S, GLASS))
        return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" '
                'fill="%s" opacity="0.92"/>'
                % (px(x0), py(y) - 6, (x1 - x0) * S, 12, GLASS))

    T = 0.12
    p = []
    p.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 860" '
             'font-family="-apple-system,BlinkMacSystemFont,\'PingFang SC\','
             '\'Microsoft YaHei\',sans-serif">')
    p.append('<rect width="960" height="860" fill="%s"/>' % PAPER)

    # 标题
    p.append('<text x="48" y="52" font-size="26" fill="%s" font-weight="600">'
             'North Light · 平面</text>' % INK)
    p.append('<text x="48" y="78" font-size="14" fill="#8A8172">'
             '北窗光 / 那间客厅与它的厕所 · 单位 m</text>')

    # 房间地面
    p.append(rect(BED["x0"], BED["x1"], BED["y0"], BED["y1"], FLOOR_BED))
    p.append(rect(LIV["x0"], LIV["x1"], LIV["y0"], LIV["y1"], FLOOR_LIV))
    p.append(rect(KIT["x0"], KIT["x1"], KIT["y0"], KIT["y1"], FLOOR_KIT))
    p.append(rect(WC["x0"], WC["x1"], WC["y0"], WC["y1"], FLOOR_WC))
    p.append(rect(HALL["x0"], HALL["x1"], HALL["y0"], HALL["y1"], FLOOR_HALL))

    # ---- 墙体 ----
    # 北外墙（窗洞分段）
    p.append(wall(KIT["x0"] - T, -2.90, LIV["y1"], LIV["y1"] + T))
    p.append(wall(-2.00, -1.50, LIV["y1"], LIV["y1"] + T))
    p.append(wall(1.50, 2.30, LIV["y1"], LIV["y1"] + T))
    p.append(wall(3.90, BED["x1"] + T, LIV["y1"], LIV["y1"] + T))
    # 南外墙
    p.append(wall(HALL["x0"] - T, 2.30, LIV["y0"] - T, LIV["y0"]))
    p.append(wall(3.90, BED["x1"] + T, LIV["y0"] - T, LIV["y0"]))
    # 西外墙
    p.append(wall(WC["x0"] - T, WC["x0"], WC["y0"] - T, KIT["y1"] + T))
    # 玄关西墙（入户门洞）
    p.append(wall(HALL["x0"] - T, HALL["x0"], HALL["y0"] - T, ENTRY[0]))
    p.append(wall(HALL["x0"] - T, HALL["x0"], ENTRY[1], HALL["y1"]))
    # 东外墙
    p.append(wall(BED["x1"], BED["x1"] + T, BED["y0"] - T, LIV["y1"] + T))

    # 客厅西墙（厨房门洞）
    p.append(wall(LIV["x0"] - T, LIV["x0"], WC["y0"], KIT_DOOR[0]))
    p.append(wall(LIV["x0"] - T, LIV["x0"], KIT_DOOR[1], LIV["y1"]))
    # 厨房 / 厕所隔墙
    p.append(wall(KIT["x0"] - T, KIT["x1"], WC["y1"] - T, WC["y1"]))
    # 厕所南墙（门洞）
    p.append(wall(WC["x0"] - T, DOOR_X0, WC["y0"] - T, WC["y0"]))
    p.append(wall(DOOR_X1, WC["x1"], WC["y0"] - T, WC["y0"]))
    # 玄关北墙（西段）
    p.append(wall(HALL["x0"] - T, WC["x0"], WC["y0"] - T, WC["y0"]))
    # 客厅东墙（卧室门洞）
    p.append(wall(BED["x0"], BED["x0"] + T, BED["y0"], BED_DOOR[0]))
    p.append(wall(BED["x0"], BED["x0"] + T, BED_DOOR[1], BED["y1"]))
    # 卧室分隔
    p.append(wall(BED["x0"] + T, BED["x1"], -1.30, -1.18))
    p.append(wall(BED["x0"] + T, BED["x1"], -0.62, -0.50))

    # ---- 窗 ----
    p.append(win(-2.90, -2.00, LIV["y1"]))
    p.append(win(-1.50, 1.50, LIV["y1"]))
    p.append(win(2.30, 3.90, LIV["y1"]))
    p.append(win(2.30, 3.90, LIV["y0"]))
    # 客厅大窗的中梃
    p.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
             'stroke-width="3"/>' % (px(0), py(LIV["y1"]) - 6, px(0),
                                     py(LIV["y1"]) + 6, GLASS_DEEP))

    # ---- 门：画成门扇 + 开启弧 ----
    def door_arc(hx, hy, length, start_deg, end_deg, sweep=1):
        """以 (hx,hy) 为铰链，画门扇线与开启弧"""
        import math
        ex = hx + length * math.cos(math.radians(start_deg))
        ey = hy + length * math.sin(math.radians(start_deg))
        a = ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
             'stroke-width="2.4"/>' % (px(hx), py(hy), px(ex), py(ey), INK))
        r = length * S
        a += ('<path d="M %.1f %.1f A %.1f %.1f 0 0 %d %.1f %.1f" fill="none" '
              'stroke="%s" stroke-width="1.1" opacity="0.45"/>'
              % (px(ex), py(ey), r, r, sweep,
                 px(hx + length * math.cos(math.radians(end_deg))),
                 py(hy + length * math.sin(math.radians(end_deg))), INK))
        return a

    # 厕所门：朝南开（把手在东侧）
    p.append(door_arc(DOOR_X0, WC["y0"], DOOR_X1 - DOOR_X0, 0, -75, 0))
    # 厨房门：朝西开
    p.append(door_arc(LIV["x0"], KIT_DOOR[1], KIT_DOOR[1] - KIT_DOOR[0], -90, -170, 0))
    # 卧室门：朝东开
    p.append(door_arc(BED["x0"], BED_DOOR[0], BED_DOOR[1] - BED_DOOR[0], 90, 170, 0))
    # 入户门：朝东开
    p.append(door_arc(HALL["x0"], ENTRY[1], ENTRY[1] - ENTRY[0], 90, 10, 0))

    # 玻璃（厕所门上那块竖条，平面上是一个点状标注）
    p.append('<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s" stroke="%s" '
             'stroke-width="1.2"/>'
             % (px((GL_X0 + GL_X1) / 2), py(WC["y0"]), GLASS, GLASS_DEEP))

    # ---- 标注 ----
    p.append(label((LIV["x0"] + LIV["x1"]) / 2, -1.30, "客厅", 19, INK, "600"))
    p.append(label((LIV["x0"] + LIV["x1"]) / 2, -1.72, "3.6 × 5.4", 12, "#8A8172"))
    p.append(label((KIT["x0"] + KIT["x1"]) / 2, 0.55, "厨房", 15, INK, "600"))
    p.append(label((KIT["x0"] + KIT["x1"]) / 2, 0.18, "1.25 × 2.6", 11, "#8A8172"))
    p.append(label((WC["x0"] + WC["x1"]) / 2, -1.55, "厕所", 15, INK, "600"))
    p.append(label((WC["x0"] + WC["x1"]) / 2, -1.92, "1.25 × 1.9", 11, "#8A8172"))

    # 灯位
    p.append('<circle cx="%.1f" cy="%.1f" r="7" fill="#FFE0A8" stroke="#C98A2E" '
             'stroke-width="1.4"/>' % (px(-2.40), py(-1.05)))

    p.append(label((HALL["x0"] + HALL["x1"]) / 2 - 0.2, -3.05, "玄关", 13, INK, "500"))
    p.append(label((BED["x0"] + BED["x1"]) / 2, 0.70, "卧室 1", 15, INK, "500"))
    p.append(label((BED["x0"] + BED["x1"]) / 2, -1.95, "卧室 2", 15, INK, "500"))

    # 北向箭头
    p.append('<g transform="translate(880,760)">'
             '<line x1="0" y1="34" x2="0" y2="-30" stroke="%s" stroke-width="2"/>'
             '<path d="M 0 -34 L -7 -22 L 7 -22 Z" fill="%s"/>'
             '<text x="0" y="52" font-size="14" fill="%s" text-anchor="middle" '
             'font-weight="600">北</text></g>' % (INK, INK, INK))

    # 说明
    p.append('<text x="48" y="800" font-size="13" fill="#8A8172">'
             '厕所门朝南，正对玄关通道。通道往东敞开接客厅，'
             '所以透过门上那块玻璃看到的，是斜着看过去的客厅。</text>')
    p.append('<text x="48" y="822" font-size="13" fill="#8A8172">'
             '蓝条 = 采光面；橙点 = 暖灯位置；弧线 = 门扇开启方向。</text>')

    p.append('</svg>')
    return "\n".join(p)


# ---------------------------------------------------------------- 剖面

def section_svg():
    S = 110.0
    X0 = 210.0        # 南端起点 px
    Y0 = -3.62        # 南端 y 坐标

    def sx(y):
        return X0 + (y - Y0) * S

    def sy(base, z):
        return base - z * S

    def box2(y0, y1, z0, z1, base, fill, stroke="none", sw=0):
        return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" '
                'fill="%s" stroke="%s" stroke-width="%.1f"/>'
                % (sx(y0), sy(base, z1), (y1 - y0) * S, (z1 - z0) * S,
                   fill, stroke, sw))

    p = []
    p.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 1000" '
             'font-family="-apple-system,BlinkMacSystemFont,\'PingFang SC\','
             '\'Microsoft YaHei\',sans-serif">')
    p.append('<rect width="960" height="1000" fill="%s"/>' % PAPER)
    p.append('<text x="48" y="52" font-size="26" fill="%s" font-weight="600">'
             'North Light · 垂直剖面</text>' % INK)
    p.append('<text x="48" y="78" font-size="14" fill="#8A8172">'
             'A：过厕所门　B：过客厅　单位 m　南 ← → 北</text>')

    # ============ 剖面 A：过厕所门（x = -2.43）============
    BA = 400.0
    p.append('<text x="48" y="118" font-size="15" fill="%s" font-weight="600">'
             'A — 过厕所门（x = -2.43），门朝南</text>' % INK)

    p.append(box2(-3.62, 1.90, -0.12, 0, BA, FLOOR_KIT, INK, 1.2))
    p.append(box2(HALL["y0"], HALL["y1"], 0, HALL["h"], BA, FLOOR_HALL))
    p.append(box2(WC["y0"], WC["y1"], 0, WC["h"], BA, FLOOR_WC))
    p.append(box2(KIT["y0"], KIT["y1"], 0, KIT["h"], BA, FLOOR_KIT))
    p.append(box2(HALL["y0"], HALL["y1"], HALL["h"], HALL["h"] + 0.12, BA, INK))
    p.append(box2(WC["y0"], WC["y1"], WC["h"], WC["h"] + 0.12, BA, INK))
    p.append(box2(KIT["y0"], KIT["y1"], KIT["h"], KIT["h"] + 0.12, BA, INK))

    p.append(box2(HALL["y1"] - 0.12, HALL["y1"], 0, WC["h"], BA, INK))
    p.append(box2(WC["y1"] - 0.12, WC["y1"], 0, KIT["h"], BA, INK))
    p.append(box2(KIT["y1"], KIT["y1"] + 0.12, 0, KIT["h"], BA, INK))

    # 门扇 + 玻璃
    p.append(box2(WC["y0"] - 0.05, WC["y0"] - 0.01, 0.012, GL_Z0, BA, "#F7F3EC", INK, 1.2))
    p.append(box2(WC["y0"] - 0.05, WC["y0"] - 0.01, GL_Z1, DOOR_H, BA, "#F7F3EC", INK, 1.2))
    p.append(box2(WC["y0"] - 0.05, WC["y0"] - 0.01, GL_Z0, GL_Z1, BA, GLASS, GLASS_DEEP, 1.4))

    # 灯 + 光锥
    p.append('<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" fill="#FFD9A0" '
             'opacity="0.18"/>'
             % (sx(-1.05), sy(BA, 2.06), sx(-2.60), sy(BA, 0.02),
                sx(0.40), sy(BA, 0.02)))
    p.append('<circle cx="%.1f" cy="%.1f" r="9" fill="#FFE0A8" stroke="#C98A2E" '
             'stroke-width="1.6"/>' % (sx(-1.05), sy(BA, 2.06)))

    _dim(p, sx, sy, BA, -3.62, 1.75, [
        (WC["h"], "2.30 厕所净高"),
        (DOOR_H, "2.00 门高"),
        (GL_Z1, "1.86 玻璃上沿"),
        (GL_Z0, "1.00 玻璃下沿"),
    ])

    p.append('<text x="%.1f" y="%.1f" font-size="13" fill="%s" '
             'text-anchor="middle" font-weight="500">玄关</text>'
             % (sx(-3.05), sy(BA, 0.55), INK))
    p.append('<text x="%.1f" y="%.1f" font-size="13" fill="%s" '
             'text-anchor="middle" font-weight="500">厕所</text>'
             % (sx(-1.70), sy(BA, 0.55), INK))
    p.append('<text x="%.1f" y="%.1f" font-size="13" fill="%s" '
             'text-anchor="middle" font-weight="500">厨房</text>'
             % (sx(0.55), sy(BA, 0.55), INK))

    # 关键说明：玻璃后面看到什么
    p.append('<text x="%.1f" y="%.1f" font-size="12" fill="#8A8172">'
             '玻璃朝南 → 正对玄关（暗）</text>'
             % (sx(-2.62), sy(BA, 2.52)))

    # ============ 剖面 B：过客厅（x = 0）============
    BB = 900.0
    p.append('<text x="48" y="480" font-size="15" fill="%s" font-weight="600">'
             'B — 过客厅（x = 0），朝北的大窗</text>' % INK)

    p.append(box2(-3.62, 1.90, -0.12, 0, BB, FLOOR_LIV, INK, 1.2))
    p.append(box2(LIV["y0"], LIV["y1"], 0, LIV["h"], BB, FLOOR_LIV))
    p.append(box2(LIV["y0"], LIV["y1"], LIV["h"], LIV["h"] + 0.12, BB, INK))
    p.append(box2(LIV["y0"] - 0.12, LIV["y0"], 0, LIV["h"], BB, INK))
    p.append(box2(LIV["y1"], LIV["y1"] + 0.12, 0, 0.75, BB, INK))
    p.append(box2(LIV["y1"], LIV["y1"] + 0.12, 2.35, LIV["h"], BB, INK))
    p.append(box2(LIV["y1"] + 0.02, LIV["y1"] + 0.09, 0.75, 2.35, BB,
                  "#F4FBFF", GLASS_DEEP, 1.2))

    # 天光
    p.append('<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z" '
             'fill="#CFE4F0" opacity="0.26"/>'
             % (sx(LIV["y1"]), sy(BB, 2.35), sx(LIV["y1"]), sy(BB, 0.75),
                sx(LIV["y0"] + 0.45), sy(BB, 0.02), sx(LIV["y0"] + 0.45), sy(BB, 1.10)))
    # 打到南墙再反弹
    p.append('<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f Z" fill="#CFE4F0" '
             'opacity="0.16"/>'
             % (sx(LIV["y0"] + 0.12), sy(BB, 0.75), sx(LIV["y0"] + 0.12),
                sy(BB, 2.10), sx(LIV["y0"] + 1.30), sy(BB, 1.40)))

    _dim(p, sx, sy, BB, -3.62, 1.75, [
        (LIV["h"], "2.70 净高"),
        (2.35, "2.35 窗上沿"),
        (0.75, "0.75 窗台"),
    ])

    p.append('<text x="%.1f" y="%.1f" font-size="13" fill="%s" '
             'text-anchor="middle" font-weight="500">客厅</text>'
             % (sx(-0.75), sy(BB, 0.55), INK))
    p.append('<text x="%.1f" y="%.1f" font-size="12" fill="#8A8172" '
             'text-anchor="end">朝北大窗 · 无直射</text>'
             % (sx(LIV["y1"] + 0.30), sy(BB, 2.62)))
    p.append('<text x="%.1f" y="%.1f" font-size="12" fill="#8A8172">'
             '南墙 · 接天光反弹</text>'
             % (sx(LIV["y0"] - 0.10), sy(BB, 0.30)))

    p.append('</svg>')
    return "\n".join(p)


def _dim(p, sx, sy, base, x_from, x_to, items):
    """画水平尺寸线 + 文字"""
    for z, txt in items:
        p.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#B9B0A0" '
                 'stroke-width="0.9" stroke-dasharray="4 4"/>'
                 % (sx(x_from), sy(base, z), sx(x_to), sy(base, z)))
        p.append('<text x="%.1f" y="%.1f" font-size="11" fill="#8A8172">%s</text>'
                 % (sx(x_to) + 6, sy(base, z) + 4, txt))


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (("plan.svg", plan_svg), ("section.svg", section_svg)):
        path = os.path.join(OUT, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(fn())
        print("WROTE", os.path.abspath(path))


if __name__ == "__main__":
    main()
