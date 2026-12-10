"""诊断：玻璃为什么是橘色的

假设：暖灯离门太近（0.77m），平方反比让它在磨砂玻璃表面打出的散射
盖过了透过来的天光。若成立，关掉暖灯后玻璃应该立刻变蓝。

同时诊断 Q3：棋盘靶在画面里的实际位置（之前取的矩形可能没覆盖到它）。

运行：
    blender -b scene/north-light.blend --python scene/diagnose.py
"""
import os

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "renders", "diag")
os.makedirs(OUT, exist_ok=True)


def setup(denoise=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.refresh_devices()
    for d in p.devices:
        d.use = d.type == "OPTIX" and "RTX" in d.name
    sc.cycles.device = "GPU"
    sc.cycles.samples = 128
    sc.cycles.use_denoising = denoise
    sc.render.resolution_x = 480
    sc.render.resolution_y = 270
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"


def shoot(tag):
    sc = bpy.context.scene
    path = os.path.join(OUT, tag + ".png")
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    bpy.data.images.remove(img)
    return px


def report(px, tag):
    h, w, _ = px.shape
    # 玻璃所在列：画面中央附近。逐列扫描找「与两侧差异最大」的那一段
    mid = px[int(h * 0.2):int(h * 0.8), :, :].mean(axis=(0, 2))
    cx = int(w / 2)
    band = slice(max(0, cx - 30), min(w, cx + 30))
    pane = px[int(h * 0.2):int(h * 0.8), band, :].reshape(-1, 3)
    med = np.median(pane, axis=0)
    v = (med * 255).round().astype(int)
    print("  %-22s 玻璃区中位 #%02X%02X%02X  B-R %+d" %
          (tag, v[0], v[1], v[2], int(v[2]) - int(v[0])))
    return v


def main():
    setup()
    sc = bpy.context.scene
    lamp = bpy.data.objects["heat_lamp"]
    bulb = bpy.data.objects["lamp_bulb"]
    tgt = bpy.data.objects["checker_target"]
    sc.camera = bpy.data.objects["cam_3_toilet_out"]

    print("\n=== 诊断 1：玻璃的颜色来源 ===")
    tgt.hide_render = True

    lamp.hide_render = False
    bulb.hide_render = False
    report(shoot("a_lamp_on"), "暖灯开")

    lamp.hide_render = True
    bulb.hide_render = True
    report(shoot("b_lamp_off"), "暖灯关")

    lamp.hide_render = False
    bulb.hide_render = False

    print("\n=== 诊断 2：棋盘靶在画面里的位置 ===")
    tgt.hide_render = False
    px = shoot("c_checker")
    h, w, _ = px.shape
    # 逐行逐列找高频（棋盘格）区域
    lum = px.mean(axis=2)
    grad = np.abs(np.diff(lum, axis=1))
    col_energy = grad.mean(axis=0)
    row_energy = grad.mean(axis=1)
    cs = np.where(col_energy > col_energy.mean() + col_energy.std())[0]
    rs = np.where(row_energy > row_energy.mean() + row_energy.std())[0]
    if len(cs) and len(rs):
        print("  棋盘大致占 列 %d-%d / %d   行 %d-%d / %d" %
              (cs.min(), cs.max(), w, rs.min(), rs.max(), h))
        print("  -> 归一化 x [%.2f, %.2f]  y [%.2f, %.2f]" %
              (cs.min() / w, cs.max() / w, rs.min() / h, rs.max() / h))
    else:
        print("  画面里没找到棋盘纹理（靶不在视野内或被门挡死）")
    tgt.hide_render = True

    print("\n=== 诊断 3：灯到玻璃的距离与照度 ===")
    import mathutils
    gp = mathutils.Vector((-1.85, -1.95, 1.45))
    lp = lamp.location
    d = (gp - lp).length
    print("  灯位 %s  玻璃中心 %s  距离 %.2f m" % (tuple(round(v, 2) for v in lp),
                                              tuple(round(v, 2) for v in gp), d))
    print("  平方反比：距离翻倍，照度降到 1/4。当前距离下灯对玻璃的贡献是墙面的 %.1f 倍" %
          ((2.4 / d) ** 2))
    print()


main()
