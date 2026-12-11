"""快速探针：量几个关键面的亮度，判断几何是不是合理。"""
import os
import sys

import bpy
import numpy as np

RENDERS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "renders", "probe")
os.makedirs(RENDERS, exist_ok=True)

sc = bpy.context.scene
sc.render.engine = "CYCLES"
p = bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type = "OPTIX"
p.refresh_devices()
for d in p.devices:
    d.use = d.type == "OPTIX" and "RTX" in d.name
sc.cycles.device = "GPU"
sc.cycles.samples = 128
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 8
sc.render.resolution_x = 480
sc.render.resolution_y = 270
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
sc.render.image_settings.file_format = "PNG"

PROBES = [
    # (相机, 位置, 看向, 镜头, 说明)
    ("p_hall_south", (-2.50, -2.90, 1.45), (-2.50, -3.50, 1.45), 55, "通道南墙（门正对面）"),
    ("p_hall_floor", (-2.50, -2.90, 1.45), (-2.50, -3.30, 0.05), 55, "通道地面"),
    ("p_living_north", (0.0, 0.0, 1.45), (0.0, 3.50, 1.45), 45, "客厅北窗方向"),
    ("p_living_south_wall", (0.0, -1.2, 1.45), (0.0, -3.50, 1.45), 45, "客厅南墙"),
    ("p_living_east", (0.0, -2.8, 1.45), (1.80, -2.80, 1.45), 45, "客厅东墙（南段）"),
    # 厕所 y 范围 -2.60..-0.70，探针必须落在里面
    ("p_wc_w", (-2.50, -1.60, 1.45), (-3.40, -1.60, 1.45), 45, "厕所西墙（受暖灯）"),
    ("p_wc_n", (-2.42, -1.60, 1.45), (-2.42, -0.75, 1.45), 45, "厕所北墙"),
    ("p_wc_door", (-2.42, -1.30, 1.45), (-2.42, -2.60, 1.45), 45, "厕所门内侧"),
    ("p_hall_opening", (-2.00, -2.75, 1.45), (-1.80, -2.75, 1.45), 55, "通道东端开口"),
]


def add_cam(name, loc, target, lens):
    import mathutils
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cam = bpy.data.objects.new(name, cd)
    cam.location = loc
    d = mathutils.Vector(target) - mathutils.Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    return cam


def hexof(rgb):
    return "#%02X%02X%02X" % tuple(int(round(max(0, min(255, v)))) for v in rgb)


print("=" * 62)
print("几何探针")
print("=" * 62)
for name, loc, tgt, lens, label in PROBES:
    cam = add_cam(name, loc, tgt, lens)
    sc.camera = cam
    path = os.path.join(RENDERS, name + ".png")
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    # 取中心 50%
    c = px[int(h * 0.25):int(h * 0.75), int(w * 0.25):int(w * 0.75)].reshape(-1, 3)
    med = (np.median(c, axis=0) * 255).round().astype(int)
    lum = float(0.2126 * med[0] + 0.7152 * med[1] + 0.0722 * med[2])
    print("  %-22s %s  B-R %+4d  亮度 %5.1f   %s" % (
        name, hexof(med), med[2] - med[0], lum, label))
    bpy.data.images.remove(img)

print("=" * 62)
