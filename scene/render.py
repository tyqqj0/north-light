"""North Light — 渲染 hero 图

每张图渲两版：
  - agx      AgX 色调映射（Blender 默认，观感最好）
  - srgb     Standard（sRGB）—— 这一版才是 CSS 能逼近的目标

运行：
    blender -b scene/north-light.blend --python scene/render.py -- [--preview] [--samples N]

产出：
    scene/renders/<cam>.png  和  scene/renders/<cam>-srgb.png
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
for i, a in enumerate(ARGS):
    if a == "--samples" and i + 1 < len(ARGS):
        SAMPLES = int(ARGS[i + 1])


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


def render_cam(cam_name, transform):
    sc = bpy.context.scene
    sc.camera = bpy.data.objects[cam_name]
    sc.view_settings.view_transform = transform
    sc.view_settings.look = "None"
    suffix = "" if transform == "AgX" else "-srgb"
    path = os.path.join(RENDERS, cam_name + suffix + ".png")
    sc.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDERED %-26s %-8s %5.1fs  %s" % (cam_name, transform, time.time() - t0, path))


def main():
    os.makedirs(RENDERS, exist_ok=True)
    setup()
    # 棋盘靶在 hero 图里隐藏
    bpy.data.objects["checker_target"].hide_render = True
    for cam in ("cam_1_living_day", "cam_2_hall", "cam_3_wc_out",
                "cam_4_hall_to_living"):
        for tf in ("AgX", "Standard"):
            render_cam(cam, tf)


main()
