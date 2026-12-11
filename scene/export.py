"""把两套观感的 hero 图导出成仓库用的 JPEG。"""
import os

import bpy

BASE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(BASE, "..", "docs", "img")

JOBS = [
    ("real/cam_5_wc_corner-srgb.png", "toilet-out.jpg", 1600),
    ("real/cam_3_wc_out-srgb.png", "door-facing.jpg", 1600),
    ("real/cam_1_living_day-srgb.png", "living-day.jpg", 1600),
    ("real/cam_4_hall_to_living-srgb.png", "hall-to-living.jpg", 1600),
    ("screen/cam_5_wc_corner-srgb.png", "toilet-out-screen.jpg", 1600),
    ("screen/cam_3_wc_out-srgb.png", "door-facing-screen.jpg", 1600),
    ("style/cam_3_wc_out-srgb.png", "style-door.jpg", 1600),
    ("style/cam_5_wc_corner-srgb.png", "style-corner.jpg", 1600),
]

sc = bpy.context.scene
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 90

for src, out, width in JOBS:
    p = os.path.join(BASE, "renders", src)
    if not os.path.exists(p):
        print("MISSING", src)
        continue
    img = bpy.data.images.load(p)
    w, h = img.size
    img.scale(width, round(h * width / w))
    img.file_format = "JPEG"
    dst = os.path.join(DOCS, out)
    img.save_render(dst, scene=sc)
    print("SAVED %-26s %d KB" % (out, os.path.getsize(dst) // 1024))
    bpy.data.images.remove(img)
