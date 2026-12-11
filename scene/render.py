"""North Light — 渲染 hero 图

两套观感，各自再分 AgX / Standard：

  real   拟真版。严格按物理量走，不做任何额外增益。
         用来回答「这间屋子到底长什么样」。

  screen 屏幕适配版。在物理结果上做三件温和的事：
         窗外再亮一点、玻璃后面那点蓝再提一点、暖灯的光晕更聚。
         用来回答「贴在屏幕上、当风格看的时候该是什么样」。
         它不是假的——只是把真实里本来就存在、但屏幕压缩掉的那点差异推出来。

运行：
    blender -b scene/north-light.blend --python scene/render.py -- [--preview] [--samples N] [--only real|screen]

产出：
    scene/renders/<mood>/<cam>.png
    scene/renders/<mood>/<cam>-srgb.png
"""
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
RENDERS = os.path.join(HERE, "renders")

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "--preview" in ARGS
SAMPLES = 64
ONLY = None
for i, a in enumerate(ARGS):
    if a == "--samples" and i + 1 < len(ARGS):
        SAMPLES = int(ARGS[i + 1])
    if a == "--only" and i + 1 < len(ARGS):
        ONLY = ARGS[i + 1]

CAMS = ("cam_1_living_day", "cam_2_hall", "cam_3_wc_out",
        "cam_4_hall_to_living", "cam_5_wc_corner")


def setup(device="OPTIX"):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = device
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type in {"OPTIX", "CUDA"} and "RTX" in d.name
    sc.cycles.device = "GPU"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 12
    sc.cycles.transmission_bounces = 12
    sc.cycles.transparent_max_bounces = 12
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.resolution_x = 1280 if PREVIEW else 1920
    sc.render.resolution_y = 720 if PREVIEW else 1080
    sc.render.resolution_percentage = 50 if PREVIEW else 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.film_transparent = False


def set_world_strength(v):
    w = bpy.context.scene.world
    for n in w.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs["Strength"].default_value = v


def set_glass_tint(hex_color):
    """改玻璃的底色——屏幕版把那点蓝推出来一点。"""
    m = bpy.data.materials.get("frosted_glass")
    if not m:
        return
    for n in m.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Base Color"].default_value = hex_to_linear(hex_color)


def hex_to_linear(h):
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], 1.0)


# 两套观感的差别
MOODS = {
    # 拟真：物理量完全按 build_scene.py，只把曝光拉回正常区间。
    # 这屋子本来就亮（朝北大窗 + 小空间暖灯），高光会顶到 255，
    # AgX 把过曝区压成灰白、色相全丢——橙就没了。
    # exposure 往下压，让暖灯的橙落在曲线中段。
    "real": dict(world=None, glass=None, exposure=-0.85),
    # 风格：把玻璃推到 glass-blue（彩度 0.325，是全系统景观蓝的上限）。
    # 这不是"更真实"，是"更愿意被记住"。只用于封面、海报、社交图。
    # 超过这条线，玻璃就从"透光"变成"塑料"，所以它只能停在 0.325。
    "style": dict(world=12.0, glass="#8FB8D4", exposure=-0.55),
    # 屏幕：天光更足、玻璃的蓝再往前走一档、曝光略高
    "screen": dict(world=10.5, glass="#C4E0F0", exposure=-0.35),
}


def render_cam(cam_name, transform, mood):
    sc = bpy.context.scene
    out_dir = os.path.join(RENDERS, mood)
    os.makedirs(out_dir, exist_ok=True)
    sc.camera = bpy.data.objects[cam_name]
    sc.view_settings.view_transform = transform
    sc.view_settings.look = "None"
    suffix = "" if transform == "AgX" else "-srgb"
    path = os.path.join(out_dir, cam_name + suffix + ".png")
    sc.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDERED %-6s %-22s %-8s %5.1fs" % (mood, cam_name, transform, time.time() - t0))


def main():
    setup()
    bpy.data.objects["checker_target"].hide_render = True

    base_world = 7.5
    base_glass = "#DCEBF4"

    for mood, cfg in MOODS.items():
        if ONLY and mood != ONLY:
            continue
        set_world_strength(cfg["world"] or base_world)
        set_glass_tint(cfg["glass"] or base_glass)
        sc = bpy.context.scene
        sc.view_settings.exposure = cfg.get("exposure", 0.0)
        for cam in CAMS:
            for tf in ("AgX", "Standard"):
                render_cam(cam, tf, mood)
        print("--- %s done (exposure %+.2f) ---" % (mood, cfg.get("exposure", 0.0)))


main()
