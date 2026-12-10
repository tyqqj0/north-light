"""North Light — 四个数量的测量（v4，最终版）

v3 之前所有取样错误都源于「算位置」。v4 改用最笨也最可靠的办法：
每个测量目标单独一个相机，正对着它，画面正中就是它；光源也分开开。
不做任何投影换算。

运行：
    blender -b scene/north-light.blend --python scene/measure.py

四个问题：
  Q1  暖灯照度 : 天光照度      -> amber-halo 与 cream 的明度差
  Q2  暖光下暗部有多暖（B−R）  -> cream-shade / sand / shadow
  Q3  磨砂玻璃 roughness 阈值  -> backdrop-filter blur 半径
  Q4  透过玻璃看到的蓝         -> sky 的色值
"""
import json
import os

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "renders", "measure")
OUT_JSON = os.path.join(HERE, "measurements.json")
os.makedirs(OUT_DIR, exist_ok=True)

RES_W, RES_H = 512, 512
SAMPLES = 512


def setup():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX" and "RTX" in d.name
    sc.cycles.device = "GPU"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 20
    sc.cycles.transmission_bounces = 20
    sc.render.resolution_x = RES_W
    sc.render.resolution_y = RES_H
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0


def shoot(cam, tag):
    sc = bpy.context.scene
    sc.camera = bpy.data.objects[cam]
    path = os.path.join(OUT_DIR, tag + ".png")
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    bpy.data.images.remove(img)
    return px[::-1]


def center(px, frac=0.18):
    """画面正中 frac 见方，取中位色（0-255）"""
    h, w, _ = px.shape
    dy, dx = int(h * frac / 2), int(w * frac / 2)
    core = px[h // 2 - dy:h // 2 + dy, w // 2 - dx:w // 2 + dx, :].reshape(-1, 3)
    med = np.median(core, axis=0)
    return (med * 255).round().astype(int), med


def corner(px, frac=0.10):
    """左下角：暗部"""
    h, w, _ = px.shape
    dy, dx = int(h * frac), int(w * frac)
    core = px[h - dy:h, 0:dx, :].reshape(-1, 3)
    med = np.median(core, axis=0)
    return (med * 255).round().astype(int), med


def hexof(c):
    return "#%02X%02X%02X" % tuple(int(v) for v in c)


def luma256(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def chroma(c):
    mx, mn = float(max(c)), float(min(c))
    return (mx - mn) / mx if mx else 0.0


def main():
    setup()
    sc = bpy.context.scene
    lamp = bpy.data.objects["heat_lamp"]
    bulb = bpy.data.objects["lamp_bulb"]
    world = sc.world
    wbg = world.node_tree.nodes["Background"]
    wstrength = wbg.inputs["Strength"].default_value

    res = {"_meta": {"res": [RES_W, RES_H], "samples": SAMPLES,
                     "view_transform": "Standard", "engine": "Cycles/OPTIX",
                     "method": "single light source per shot, camera aimed at target"}}

    # ============ Q1：同材质白靶，分别只开一个光源 ============
    # A. 只有天光，暖灯关
    lamp.hide_render = True
    bulb.hide_render = True
    px = shoot("m_ref_cool", "q1a_ref_cool_daylight")
    cool, _ = center(px)
    res["Q1_cool_ref"] = {"hex": hexof(cool), "rgb": list(map(int, cool))}

    # B. 只有暖灯，世界光关掉
    lamp.hide_render = False
    bulb.hide_render = False
    wbg.inputs["Strength"].default_value = 0.0
    px = shoot("m_ref_warm", "q1b_ref_warm_lamplight")
    warm, _ = center(px)
    res["Q1_warm_ref"] = {"hex": hexof(warm), "rgb": list(map(int, warm))}
    wbg.inputs["Strength"].default_value = wstrength

    ratio = luma256(warm) / max(luma256(cool), 1e-6)
    res["Q1_ratio_warm_over_cool"] = round(float(ratio), 3)

    # ============ Q2：暖灯下米色墙的受光面与暗部 ============
    wbg.inputs["Strength"].default_value = 0.0
    px = shoot("m_cream_wall", "q2_cream_wall")
    lit, _ = center(px)
    shade, _ = corner(px)
    wbg.inputs["Strength"].default_value = wstrength
    res["Q2"] = {
        "lit": {"hex": hexof(lit), "b_minus_r": int(lit[2]) - int(lit[0])},
        "shade": {"hex": hexof(shade), "b_minus_r": int(shade[2]) - int(shade[0])},
        "lit_luma": round(luma256(lit), 1),
        "shade_luma": round(luma256(shade), 1),
        "contrast_ratio": round(luma256(lit) / max(luma256(shade), 1e-6), 2),
    }

    # ============ Q4：透过门玻璃看到的色 ============
    # 相机正对玻璃，画面中心就是玻璃。
    tgt = bpy.data.objects["checker_target"]
    tgt.hide_render = True
    px = shoot("m_glass_direct", "q4_through_glass")
    thru, thru_lin = center(px, frac=0.22)
    res["Q4"] = {
        "through_glass": {"hex": hexof(thru), "rgb": list(map(int, thru)),
                          "b_minus_r": int(thru[2]) - int(thru[0]),
                          "chroma": round(chroma(thru), 3),
                          "luma": round(luma256(thru), 1)},
        "linear_rgb": [round(float(v), 4) for v in thru_lin],
    }
    # 旁边的木门，作温度对照
    doorpx = shoot("m_wood_direct", "q4b_wood")
    wood, _ = center(doorpx, frac=0.22)
    res["Q4"]["wood_door"] = {"hex": hexof(wood), "b_minus_r": int(wood[2]) - int(wood[0]),
                              "chroma": round(chroma(wood), 3)}

    # ============ Q3：雾度扫描 ============
    glass = bpy.data.objects["door_glass"]
    bsdf = glass.data.materials["frosted_glass"].node_tree.nodes["Principled BSDF"]
    tgt.hide_render = False      # 棋盘在门后
    sweep = {}
    for r in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.65, 0.80):
        bsdf.inputs["Roughness"].default_value = r
        p = shoot("m_glass_direct", "q3_glass_r%02d" % int(r * 100))
        core = p[int(RES_H * 0.35):int(RES_H * 0.65),
                 int(RES_W * 0.38):int(RES_W * 0.62), :]
        lum = core.mean(axis=2)
        sweep[str(r)] = {"std": round(float(lum.std()), 5),
                         "range": round(float(lum.max() - lum.min()), 5),
                         "mean": round(float(lum.mean()), 4)}
    tgt.hide_render = True
    bsdf.inputs["Roughness"].default_value = 0.30
    res["Q3_glass_haze"] = sweep

    # 从 range 序列里找「开始饱和」的拐点
    rs = [(float(k), v["range"]) for k, v in sweep.items()]
    rs.sort()
    base = rs[0][1]
    knee = next((r for r, v in rs if v < base * 0.5), None)
    res["Q3_knee"] = knee

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)

    bar = "=" * 66
    print("\n" + bar)
    print("NORTH LIGHT 测量结果 v4")
    print(bar)
    print("Q1  光比 暖灯 : 天光 = %.2f : 1" % res["Q1_ratio_warm_over_cool"])
    print("    白靶 暖灯下 %s   天光下 %s" % (res["Q1_warm_ref"]["hex"], res["Q1_cool_ref"]["hex"]))
    q2 = res["Q2"]
    print("Q2  米墙 受光 %s (B-R %+d)  暗部 %s (B-R %+d)  明暗比 %.1f:1" % (
        q2["lit"]["hex"], q2["lit"]["b_minus_r"],
        q2["shade"]["hex"], q2["shade"]["b_minus_r"], q2["contrast_ratio"]))
    q4 = res["Q4"]
    print("Q4  透过玻璃 %s  B-R %+d  彩度 %.3f  亮度 %.0f" % (
        q4["through_glass"]["hex"], q4["through_glass"]["b_minus_r"],
        q4["through_glass"]["chroma"], q4["through_glass"]["luma"]))
    print("    木门     %s  B-R %+d  彩度 %.3f" % (
        q4["wood_door"]["hex"], q4["wood_door"]["b_minus_r"], q4["wood_door"]["chroma"]))
    print("Q3  雾度扫描（range 越小越糊）")
    for k, v in sweep.items():
        mark = "  <<< 拐点" if knee is not None and float(k) == knee else ""
        print("      roughness %-5s  range %.5f  std %.5f%s" % (k, v["range"], v["std"], mark))
    print(bar + "\n")


main()
