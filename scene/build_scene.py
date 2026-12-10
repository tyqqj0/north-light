"""North Light — 场景构建（测量用，不是建模工程）

用 Blender 从零搭出那间客厅 + 厕所，只保留与光有关的几何：
墙、地面、门、门玻璃、把手。没有踢脚线、没有瓷砖纹理、没有灯具造型。

运行：
    blender -b --factory-startup --python scene/build_scene.py

产出：
    scene/north-light.blend

坐标约定（米，Z 向上，+Y 向北）：
    客厅   x [-1.8, 1.8]   y [-3.5, 3.5]   z [0, 2.7]
    厕所   x [-2.9, -1.8]  y [-2.6, -1.0]  z [0, 2.4]
    门     在 x = -1.8 这道墙上，y [-2.35, -1.55]，高 2.0
    玻璃   0.15 宽 x 0.975 高（比例 1 : 6.5），中部偏上
"""
import math
import os

import bpy

HERE = os.path.dirname(os.path.abspath(bpy.data.filepath or __file__))
OUT = os.path.join(HERE, "north-light.blend")


# ---------------------------------------------------------------- 工具

def s2l(hexstr):
    """sRGB hex -> linear RGBA"""
    h = hexstr.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], 1.0)


def srgb(*rgb):
    """三个 sRGB 0-255 值 -> linear RGBA"""
    return s2l("#%02X%02X%02X" % rgb)


def mat(name, color, rough=0.9, spec=0.35, transmission=0.0, ior=1.45,
        emission=None, emission_strength=0.0, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = spec
    if "IOR" in b.inputs:
        b.inputs["IOR"].default_value = ior
    if transmission and "Transmission Weight" in b.inputs:
        b.inputs["Transmission Weight"].default_value = transmission
    if emission is not None:
        b.inputs["Emission Color"].default_value = emission
        b.inputs["Emission Strength"].default_value = emission_strength
    return m


def box(name, x0, x1, y0, y1, z0, z1, material):
    bpy.ops.mesh.primitive_cube_add(
        size=1.0,
        location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
    )
    ob = bpy.context.object
    ob.name = name
    ob.scale = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    ob.data.materials.append(material)
    return ob


def checker_mat(name):
    """黑白棋盘：只用于测磨砂玻璃的雾度，hero 图里会隐藏。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1)
    tex = nt.nodes.new("ShaderNodeTexChecker")
    tex.inputs["Scale"].default_value = 3.5
    tex.inputs["Color1"].default_value = (0.65, 0.65, 0.65, 1)
    tex.inputs["Color2"].default_value = (0.012, 0.012, 0.012, 1)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(coord.outputs["Generated"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


# ---------------------------------------------------------------- 构建

def build():
    # 清空
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
        for item in list(coll):
            coll.remove(item)

    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"

    # ---- 材质（色值来自 tokens/primitives.json，v0.2）----
    # 关键区分：客厅是白墙（冷），厕所是米色墙（暖）。这是两种模式各自的物理来源。
    M_WHITE = mat("white_wall", s2l("#F2F5F6"), rough=0.93, spec=0.30)
    M_WALL = mat("cream_wall", s2l("#F4EADA"), rough=0.93, spec=0.30)
    M_CEIL = mat("ceiling", s2l("#FAFBFC"), rough=0.95, spec=0.25)
    M_TILE = mat("floor_tile", s2l("#C6C4C0"), rough=0.38, spec=0.45)      # 屋里唯一的冷面
    M_WOOD = mat("door_wood", s2l("#C09A6E"), rough=0.74, spec=0.35)
    M_FRAME = mat("door_frame", s2l("#E8DBC8"), rough=0.85, spec=0.30)
    M_HANDLE = mat("acrylic_handle", s2l("#2A6089"), rough=0.22, spec=0.60,
                   transmission=0.25, ior=1.49)

    # 磨砂玻璃：近白、带一点蓝，雾度由 roughness 控制（measure.py 会扫这个值）
    M_GLASS = mat("frosted_glass", s2l("#E4EFF4"), rough=0.35, spec=0.5,
                  transmission=1.0, ior=1.52)

    # ---- 地面 / 天花 ----
    box("floor", -3.02, 1.92, -3.62, 3.62, -0.10, 0.0, M_TILE)
    box("ceiling_living", -1.92, 1.92, -3.62, 3.62, 2.70, 2.82, M_CEIL)
    box("ceiling_toilet", -3.02, -1.80, -2.72, -0.88, 2.40, 2.52, M_CEIL)

    # ---- 北墙（带窗洞）----
    T = 0.12
    box("wall_n_left", -1.80, -1.50, 3.50, 3.50 + T, 0, 2.70, M_WHITE)
    box("wall_n_right", 1.50, 1.80, 3.50, 3.50 + T, 0, 2.70, M_WHITE)
    box("wall_n_sill", -1.50, 1.50, 3.50, 3.50 + T, 0, 0.75, M_WHITE)
    box("wall_n_head", -1.50, 1.50, 3.50, 3.50 + T, 2.35, 2.70, M_WHITE)
    # 窗棂
    box("mullion", -0.03, 0.03, 3.52, 3.56, 0.75, 2.35, M_FRAME)
    box("transom", -1.50, 1.50, 3.52, 3.56, 1.72, 1.78, M_FRAME)

    # ---- 南墙（那面接光的墙）/ 东墙 ----
    box("wall_s", -1.92, 1.92, -3.62, -3.50, 0, 2.70, M_WHITE)
    box("wall_e", 1.80, 1.92, -3.62, 3.62, 0, 2.70, M_WHITE)

    # ---- 西墙（带门洞）----
    box("wall_w_s", -1.92, -1.80, -3.62, -2.35, 0, 2.70, M_WHITE)
    box("wall_w_n", -1.92, -1.80, -1.55, 3.62, 0, 2.70, M_WHITE)
    box("wall_w_head", -1.92, -1.80, -2.35, -1.55, 2.00, 2.70, M_WHITE)

    # ---- 厕所墙 ----
    box("toilet_n", -3.02, -1.80, -1.00, -0.88, 0, 2.40, M_WALL)
    box("toilet_s", -3.02, -1.80, -2.72, -2.60, 0, 2.40, M_WALL)
    box("toilet_w", -3.02, -2.90, -2.72, -0.88, 0, 2.40, M_WALL)

    # ---- 门（四块围出玻璃洞；下方留 1.2cm 门缝）----
    DX0, DX1 = -1.87, -1.83
    GY0, GY1 = -2.025, -1.875      # 玻璃 0.15 宽
    GZ0, GZ1 = 1.00, 1.975         # 玻璃 0.975 高 -> 1 : 6.5
    box("door_low", DX0, DX1, -2.35, -1.55, 0.012, GZ0, M_WOOD)
    box("door_high", DX0, DX1, -2.35, -1.55, GZ1, 2.00, M_WOOD)
    box("door_side_a", DX0, DX1, -2.35, GY0, GZ0, GZ1, M_WOOD)
    box("door_side_b", DX0, DX1, GY1, -1.55, GZ0, GZ1, M_WOOD)

    glass = box("door_glass", DX0 + 0.005, DX1 - 0.005, GY0, GY1, GZ0, GZ1, M_GLASS)
    glass.data.materials.clear()
    glass.data.materials.append(M_GLASS)

    # ---- 把手：水滴形蓝亚克力 ----
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(-1.815, -1.68, 0.95))
    h = bpy.context.object
    h.name = "handle"
    h.scale = (0.020, 0.016, 0.055)
    h.data.materials.append(M_HANDLE)

    # ---- 测量靶：客厅里的黑白棋盘（hero 图里隐藏）----
    target = box("checker_target", -0.02, 0.02, -2.32, -1.60, 0.70, 1.60, checker_mat("checker"))
    target.hide_render = True

    # ---- 测量靶：同材质白面。Q1 要比较「同一块白在高下有多亮」，
    #      不能用米色墙去比白墙，那样量到的是反照率差，不是光比。----
    M_REF = mat("ref_white", s2l("#FFFFFF"), rough=0.92, spec=0.28)
    ref_warm = box("ref_warm", -2.89, -2.88, -2.00, -1.80, 1.30, 1.50, M_REF)
    ref_cool = box("ref_cool", 0.50, 0.51, -3.49, -3.29, 1.30, 1.50, M_REF)
    for r in (ref_warm, ref_cool):
        r.hide_render = True

    # ---- 暖灯（厕所内，唯一的直接光源）----
    lamp_data = bpy.data.lights.new("heat_lamp", type="POINT")
    lamp_data.energy = 15.0
    lamp_data.color = (1.0, 0.76, 0.50)      # 偏黄不偏橙（v0.2 实测后回调）
    lamp_data.shadow_soft_size = 0.10
    lamp = bpy.data.objects.new("heat_lamp", lamp_data)
    lamp.location = (-2.62, -1.90, 2.16)
    sc.collection.objects.link(lamp)

    # 灯芯（可见的发光小球）
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=lamp.location)
    bulb = bpy.context.object
    bulb.name = "lamp_bulb"
    bulb.data.materials.append(
        mat("bulb_emit", s2l("#FFCE86"), rough=1.0,
            emission=s2l("#FFD9A0"), emission_strength=3.0)
    )

    build_world()
    build_cameras()

    os.makedirs(HERE, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("SAVED", OUT)


# ---------------------------------------------------------------- 世界：只有天光，没有太阳

def build_world():
    w = bpy.data.worlds.new("north_sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    geo = nt.nodes.new("ShaderNodeNewGeometry")

    # 天穹的方向：Z 高 -> 深蓝；Z 低 -> 近地浅蓝
    ramp.color_ramp.elements[0].position = 0.02
    ramp.color_ramp.elements[0].color = s2l("#DDE8EF")   # 近地，亮
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = s2l("#2A6699")   # 天顶，深蓝

    bg.inputs["Strength"].default_value = 12.0

    nt.links.new(geo.outputs["Incoming"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# ---------------------------------------------------------------- 相机

def add_cam(name, loc, target, lens=50.0, ortho=None):
    import mathutils
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    if ortho:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho
    cam = bpy.data.objects.new(name, cd)
    cam.location = loc
    d = mathutils.Vector(target) - mathutils.Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(cam)
    return cam


def build_cameras():
    # 三个 hero 机位
    add_cam("cam_1_living_day", (0.30, -3.00, 1.60), (0.00, 3.50, 1.30), lens=22.0)
    add_cam("cam_2_door_from_living", (1.10, 0.55, 1.50), (-1.85, -1.95, 1.05), lens=30.0)
    add_cam("cam_3_toilet_out", (-2.86, -2.52, 1.55), (-1.92, -1.95, 1.15), lens=13.0)

    # ---- 测量机位（v4）：正对目标，画面中心即被测面 ----
    # 白靶（天光）：靶贴在客厅南墙 y=-3.50，法线朝 +Y
    add_cam("m_ref_cool", (0.505, -3.10, 1.40), (0.505, -3.39, 1.40), lens=85.0)
    # 白靶（暖灯）：靶贴在厕所西墙 x=-2.90，法线朝 +X
    add_cam("m_ref_warm", (-2.70, -1.90, 1.40), (-2.88, -1.90, 1.40), lens=85.0)
    # 米色墙（暖灯）：正对厕所西墙，覆盖受光面到暗角
    add_cam("m_cream_wall", (-2.55, -1.90, 1.35), (-2.90, -1.90, 1.35), lens=32.0)
    # 门玻璃：正对门心，画面中心就是玻璃
    add_cam("m_glass_direct", (-2.80, -1.95, 1.49), (-1.85, -1.95, 1.49), lens=50.0)
    # 木门（玻璃旁边的实木部分）：抬高镜头避开玻璃
    add_cam("m_wood_direct", (-2.55, -1.95, 0.55), (-1.85, -1.95, 0.55), lens=50.0)


if __name__ == "__main__":
    build()






