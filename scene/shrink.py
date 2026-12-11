"""把 hero 图压到适合进仓库的尺寸（用 Blender 的图像 API，无需 PIL）。"""
import pathlib

import bpy

SRC = pathlib.Path(__file__).parent / "renders"
DST = pathlib.Path(__file__).parent.parent / "docs" / "img"
DST.mkdir(parents=True, exist_ok=True)

JOBS = [
    ("cam_3_toilet_out.png", "toilet-out.jpg", 1600),
    ("cam_2_door_from_living.png", "door-from-living.jpg", 1600),
    ("cam_1_living_day.png", "living-day.jpg", 1600),
]

sc = bpy.context.scene
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 88
# save_render 会套用场景的显示变换（默认 AgX），会把成品图压灰。见 export.py 的说明。
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
sc.view_settings.exposure = 0.0
sc.view_settings.gamma = 1.0

for src, out, width in JOBS:
    p = SRC / src
    if not p.exists():
        print("MISSING", p)
        continue
    img = bpy.data.images.load(str(p))
    w, h = img.size
    scale = width / w
    img.scale(width, round(h * scale))
    img.file_format = "JPEG"
    img.save_render(str(DST / out), scene=sc)
    size = (DST / out).stat().st_size // 1024
    print("SAVED %-22s %d x %d  %d KB" % (out, width, round(h * scale), size))
    bpy.data.images.remove(img)
