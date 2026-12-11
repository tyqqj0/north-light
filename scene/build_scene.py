"""North Light — 场景构建 v0.5（测量用，不是建模工程）

按用户的平面图重建。坐标：米，Z 向上，+Y 向北，+X 向东。

                        北（上）
   ┌──────┬────────────────────────┬──────────┐
   │      ▓                        ▓          │
   │ 厨房  │                        │  卧室 1  │
   │      │        大客厅           │          │
   │      │                        ├──────────┤
   │      │                        │  走廊/   │
   ├──────┤                        │  卧室 2  │
   │ 厕所 ⊙│                        │          │
   │      │                        ▓          │
   └──┬───┴────────────────────────┴──────────┘
   玄关 ↗  入口在西南角

关键事实（来自手绘平面图）：
  1. 厨房在厕所正北，共用西墙。西侧是一条 1.25m 宽的窄带。
  2. 厕所 1.25 x 1.90 m，比客厅窄得多。
  3. 玄关是南边一条窄通道，入口在西南角。
  4. 厕所门朝南，正对的是一条暗通道——但通道往东敞开接客厅，
     所以透过玻璃看到的那点亮，是「斜着看到的客厅」，不是正前方的墙。
     这是整套配色最要紧的一条几何事实。
"""
import os

import bpy

HERE = os.path.dirname(os.path.abspath(bpy.data.filepath or __file__))
OUT = os.path.join(HERE, "north-light.blend")


# ---------------------------------------------------------------- 工具

def s2l(hexstr):
    h = hexstr.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], 1.0)


def mat(name, color, rough=0.9, spec=0.35, transmission=0.0, ior=1.45,
        emission=None, emission_strength=0.0, metallic=0.0, coat=0.0):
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
    if "Coat Weight" in b.inputs and coat:
        b.inputs["Coat Weight"].default_value = coat
    if transmission and "Transmission Weight" in b.inputs:
        b.inputs["Transmission Weight"].default_value = transmission
    if emission is not None:
        b.inputs["Emission Color"].default_value = emission
        b.inputs["Emission Strength"].default_value = emission_strength
    return m


def wood_floor_mat(name, base_hex, dark_hex):
    """浅色实木：低频顺纹。高频条纹会立刻变成塑料。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.34
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.38
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.30
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.30

    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 4.0, 1.0)

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = 0.55
    wave.inputs["Distortion"].default_value = 1.2
    wave.inputs["Detail"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.34
    ramp.color_ramp.elements[0].color = s2l(dark_hex)
    ramp.color_ramp.elements[1].position = 0.66
    ramp.color_ramp.elements[1].color = s2l(base_hex)

    nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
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


# ---------------------------------------------------------------- 尺寸（来自平面图）

T = 0.12

LIV = dict(x0=-1.80, x1=1.80, y0=-3.50, y1=1.90, h=2.70)    # 大客厅 3.6 x 5.4
KIT = dict(x0=-3.05, x1=-1.80, y0=-0.70, y1=1.90, h=2.40)   # 厨房 1.25 x 2.6
WC = dict(x0=-3.05, x1=-1.80, y0=-2.60, y1=-0.70, h=2.30)   # 厕所 1.25 x 1.9
HALL = dict(x0=-4.30, x1=-1.80, y0=-3.50, y1=-2.60, h=2.40)  # 玄关通道 2.5 x 0.9
BED = dict(x0=1.80, x1=4.30, y0=-3.50, y1=1.90, h=2.60)     # 卧室区

# 厕所门：南墙，朝南开向玄关
DOOR_X0, DOOR_X1 = -2.62, -1.98      # 0.64 宽
DOOR_H = 2.00
# 玻璃：竖长条，中部偏上
GL_X0, GL_X1 = -2.38, -2.24          # 0.14 宽（跟着门一起东移）
GL_Z0, GL_Z1 = 1.00, 1.86            # 0.86 高 -> 约 1 : 6.1


# ---------------------------------------------------------------- 构建

def build():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights,
                 bpy.data.cameras, bpy.data.worlds):
        for item in list(coll):
            coll.remove(item)

    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"

    # ---- 材质 ----
    M_WHITE = mat("white_wall", s2l("#F2F5F6"), rough=0.93, spec=0.30)
    M_CREAM = mat("cream_wall", s2l("#F8EDD4"), rough=0.93, spec=0.30)  # v0.5 更黄
    M_CEIL = mat("ceiling", s2l("#FAFBFC"), rough=0.95, spec=0.25)
    M_FLOOR = wood_floor_mat("floor_oak", "#E2D0AE", "#CBB38A")
    M_TILE = mat("floor_tile_wc", s2l("#EDE6D9"), rough=0.45, spec=0.40)

    # 门是白色漆木门
    M_DOOR = mat("door_white", s2l("#F7F3EC"), rough=0.52, spec=0.40, coat=0.25)
    M_FRAME = mat("door_frame", s2l("#F0EBE1"), rough=0.70, spec=0.35)
    M_HANDLE = mat("acrylic_handle", s2l("#2F6480"), rough=0.20, spec=0.65,
                   transmission=0.30, ior=1.49)

    # 磨砂玻璃：透射为主 + 一点点自发光。
    # 纯透射在暖光包围下会被染成暖灰——蓝相被冲掉，玻璃看起来像块灰板。
    # 真实磨砂玻璃是把"背后的光"糊开再现出来，所以它比周围更亮、而不是更暗。
    # 少量 emission 就是在补这一层"糊开的透射光"。
    M_GLASS = mat("frosted_glass", s2l("#D6E9F5"), rough=0.62, spec=0.35,
                  transmission=0.92, ior=1.46,
                  emission=s2l("#C2DDF0"), emission_strength=0.55)

    # ---- 地面 / 天花 ----
    box("floor_all", HALL["x0"] - T, BED["x1"] + T, LIV["y0"] - T, LIV["y1"] + T,
        -0.10, 0.0, M_FLOOR)
    box("floor_wc", WC["x0"] - 0.01, WC["x1"], WC["y0"], WC["y1"] + 0.06,
        0.001, 0.012, M_TILE)

    box("ceil_living", LIV["x0"], LIV["x1"], LIV["y0"], LIV["y1"],
        LIV["h"], LIV["h"] + 0.12, M_CEIL)
    box("ceil_wc", WC["x0"] - T, WC["x1"], WC["y0"] - T, WC["y1"],
        WC["h"], WC["h"] + 0.12, M_CEIL)
    box("ceil_kit", KIT["x0"] - T, KIT["x1"], KIT["y0"], KIT["y1"] + T,
        KIT["h"], KIT["h"] + 0.12, M_CEIL)
    box("ceil_hall", HALL["x0"] - T, HALL["x1"], HALL["y0"] - T, HALL["y1"],
        HALL["h"], HALL["h"] + 0.12, M_CEIL)
    box("ceil_bed", BED["x0"], BED["x1"] + T, BED["y0"] - T, BED["y1"] + T,
        BED["h"], BED["h"] + 0.12, M_CEIL)

    # ---- 北外墙（三个窗洞：厨房 / 客厅 / 卧室）----
    NY0, NY1 = LIV["y1"], LIV["y1"] + T
    # 厨房窗 x -2.90..-2.00, z 1.00..2.00
    # 客厅窗 x -1.50..1.50, z 0.75..2.35
    # 卧室窗 x  2.30..3.90, z 1.00..2.00
    for name, xa, xb, za, zb in (
        ("kit_win", -2.90, -2.00, 1.00, 2.00),
        ("liv_win", -1.50, 1.50, 0.75, 2.35),
        ("bed_win", 2.30, 3.90, 1.00, 2.00),
    ):
        pass  # 窗洞在下面的分段里留出来

    box("nw_kit_left", KIT["x0"] - T, -2.90, NY0, NY1, 0, LIV["h"], M_WHITE)
    box("nw_kit_sill", -2.90, -2.00, NY0, NY1, 0, 1.00, M_WHITE)
    box("nw_kit_head", -2.90, -2.00, NY0, NY1, 2.00, LIV["h"], M_WHITE)
    box("nw_between1", -2.00, -1.50, NY0, NY1, 0, LIV["h"], M_WHITE)
    box("nw_liv_sill", -1.50, 1.50, NY0, NY1, 0, 0.75, M_WHITE)
    box("nw_liv_head", -1.50, 1.50, NY0, NY1, 2.35, LIV["h"], M_WHITE)
    box("nw_between2", 1.50, 2.30, NY0, NY1, 0, LIV["h"], M_WHITE)
    box("nw_bed_sill", 2.30, 3.90, NY0, NY1, 0, 1.00, M_WHITE)
    box("nw_bed_head", 2.30, 3.90, NY0, NY1, 2.00, LIV["h"], M_WHITE)
    box("nw_bed_right", 3.90, BED["x1"] + T, NY0, NY1, 0, LIV["h"], M_WHITE)

    # 窗棂
    box("mullion", -0.03, 0.03, NY0 + 0.02, NY0 + 0.06, 0.75, 2.35, M_FRAME)
    box("transom", -1.50, 1.50, NY0 + 0.02, NY0 + 0.06, 1.72, 1.78, M_FRAME)

    # ---- 南外墙（南卧室有窗）----
    SY0, SY1 = LIV["y0"] - T, LIV["y0"]
    box("sw_left", HALL["x0"] - T, 2.30, SY0, SY1, 0, LIV["h"], M_WHITE)
    box("sw_sill", 2.30, 3.90, SY0, SY1, 0, 1.00, M_WHITE)
    box("sw_head", 2.30, 3.90, SY0, SY1, 2.00, LIV["h"], M_WHITE)
    box("sw_right", 3.90, BED["x1"] + T, SY0, SY1, 0, LIV["h"], M_WHITE)

    # ---- 西外墙（厨房 + 厕所这一侧）----
    box("ww", WC["x0"] - T, WC["x0"], WC["y0"] - T, KIT["y1"] + T, 0, LIV["h"], M_WHITE)
    # ---- 玄关西墙（入口门在这面）----
    box("hall_w_left", HALL["x0"] - T, HALL["x0"], HALL["y0"] - T, -3.30, 0, HALL["h"], M_WHITE)
    box("hall_w_right", HALL["x0"] - T, HALL["x0"], -2.80, HALL["y1"], 0, HALL["h"], M_WHITE)
    box("hall_w_head", HALL["x0"] - T, HALL["x0"], -3.30, -2.80, 2.10, HALL["h"], M_WHITE)

    # ---- 东外墙 ----
    box("wall_e", BED["x1"], BED["x1"] + T, BED["y0"] - T, LIV["y1"] + T, 0, LIV["h"], M_WHITE)

    # ---- 客厅西墙：把厨房和厕所隔开 ----
    # 厨房门洞 y 0.30..1.10
    box("liv_w_s", LIV["x0"] - T, LIV["x0"], WC["y0"], 0.30, 0, LIV["h"], M_WHITE)
    box("liv_w_n", LIV["x0"] - T, LIV["x0"], 1.10, LIV["y1"], 0, LIV["h"], M_WHITE)
    box("liv_w_head", LIV["x0"] - T, LIV["x0"], 0.30, 1.10, 2.00, LIV["h"], M_WHITE)

    # ---- 厨房 / 厕所之间的隔墙 ----
    box("kit_wc_wall", WC["x0"] - 0.02, WC["x1"], WC["y1"] - T, WC["y1"], 0, KIT["h"], M_CREAM)

    # ---- 厕所南墙（带门洞）----
    box("wc_s_a", WC["x0"] - 0.02, DOOR_X0, WC["y0"] - T, WC["y0"], 0, WC["h"], M_CREAM)
    box("wc_s_b", DOOR_X1, WC["x1"], WC["y0"] - T, WC["y0"], 0, WC["h"], M_CREAM)
    box("wc_s_head", DOOR_X0, DOOR_X1, WC["y0"] - T, WC["y0"], DOOR_H, WC["h"], M_CREAM)
    # 厕所内墙刷米黄（西侧已由 ww 承担，东侧贴一层薄皮）
    box("wc_skin_e", WC["x1"] - 0.02, WC["x1"], WC["y0"], WC["y1"], 0, WC["h"], M_CREAM)

    # ---- 玄关北墙（厕所以西那段）----
    box("hall_n", HALL["x0"] - T, WC["x0"], WC["y0"] - T, WC["y0"], 0, HALL["h"], M_WHITE)

    # ---- 客厅东墙（卧室区），带门洞 y -1.30..-0.50 ----
    box("liv_e_s", BED["x0"], BED["x0"] + T, BED["y0"], -1.30, 0, LIV["h"], M_WHITE)
    box("liv_e_n", BED["x0"], BED["x0"] + T, -0.50, BED["y1"], 0, LIV["h"], M_WHITE)
    box("liv_e_head", BED["x0"], BED["x0"] + T, -1.30, -0.50, 2.00, LIV["h"], M_WHITE)

    # ---- 卧室分隔 ----
    box("bed_div_s", BED["x0"] + T, BED["x1"], -1.30, -1.18, 0, BED["h"], M_WHITE)
    box("bed_div_n", BED["x0"] + T, BED["x1"], -0.62, -0.50, 0, BED["h"], M_WHITE)

    # ---- 门（白色漆木门）----
    DY0, DY1 = WC["y0"] - 0.05, WC["y0"] - 0.01
    box("door_low", DOOR_X0, DOOR_X1, DY0, DY1, 0.012, GL_Z0, M_DOOR)
    box("door_high", DOOR_X0, DOOR_X1, DY0, DY1, GL_Z1, DOOR_H, M_DOOR)
    box("door_side_l", DOOR_X0, GL_X0, DY0, DY1, GL_Z0, GL_Z1, M_DOOR)
    box("door_side_r", GL_X1, DOOR_X1, DY0, DY1, GL_Z0, GL_Z1, M_DOOR)
    box("door_glass", GL_X0 + 0.003, GL_X1 - 0.003,
        DY0 + 0.010, DY1 - 0.010, GL_Z0, GL_Z1, M_GLASS)

    # 门套
    box("frame_l", DOOR_X0 - 0.045, DOOR_X0, DY0 - 0.012, DY1, 0, DOOR_H + 0.05, M_FRAME)
    box("frame_r", DOOR_X1, DOOR_X1 + 0.045, DY0 - 0.012, DY1, 0, DOOR_H + 0.05, M_FRAME)
    box("frame_head", DOOR_X0 - 0.045, DOOR_X1 + 0.045, DY0 - 0.012, DY1,
        DOOR_H, DOOR_H + 0.05, M_FRAME)

    # ---- 把手：横向长条按压式（lever），不是旋转球形 ----
    hz = 0.98
    hy = DY0 - 0.002                     # 朝向玄关那一面
    hx = DOOR_X1 - 0.085                 # 靠门边

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(hx, hy - 0.010, hz))
    plate = bpy.context.object
    plate.name = "handle_plate"
    plate.scale = (0.020, 0.018, 0.075)
    plate.data.materials.append(M_HANDLE)

    # 横杆：沿 -Y 伸出
    bpy.ops.mesh.primitive_cylinder_add(
        radius=0.0125, depth=0.135,
        location=(hx, hy - 0.075, hz), rotation=(1.5708, 0, 0),
    )
    lever = bpy.context.object
    lever.name = "handle_lever"
    lever.data.materials.append(M_HANDLE)

    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=0.0125, location=(hx, hy - 0.142, hz), segments=24, ring_count=12)
    tip = bpy.context.object
    tip.name = "handle_tip"
    tip.data.materials.append(M_HANDLE)

    for ob in (lever, tip):
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.shade_smooth()

    # ---- 测量靶：厕所里的黑白棋盘（hero 图隐藏）----
    tgt = box("checker_target", WC["x0"] + 0.35, WC["x1"] - 0.30,
              WC["y0"] + 0.30, WC["y0"] + 0.36, 0.95, 1.95, checker_mat("checker"))
    tgt.hide_render = True

    # ---- 测量靶：同材质白面（Q1 光比必须用同一块白）----
    M_REF = mat("ref_white", s2l("#FFFFFF"), rough=0.92, spec=0.28)
    rw = box("ref_warm", WC["x0"] + 0.005, WC["x0"] + 0.02,
             -1.55, -1.35, 1.30, 1.50, M_REF)
    rc = box("ref_cool", 0.50, 0.51, LIV["y0"] + 0.005, LIV["y0"] + 0.02,
             1.30, 1.50, M_REF)
    for r in (rw, rc):
        r.hide_render = True

    # ---- 暖灯：2200K 白炽取暖灯 ----
    # 功率密度才是重要的量。28W 点光在 1.25×1.9×2.3 的小空间里
    # 只够把墙染一点暖，不够主导——而记忆里的厕所是被它填满的。
    # 40W + 更饱和的橙，才让墙面真的"橙起来"。
    ld = bpy.data.lights.new("heat_lamp", type="POINT")
    ld.energy = 26.0
    ld.color = (1.0, 0.72, 0.38)      # v0.6：2200K，橙而不是黄
    ld.shadow_soft_size = 0.10
    lamp = bpy.data.objects.new("heat_lamp", ld)
    lamp.location = (-2.42, -1.62, 2.04)
    sc.collection.objects.link(lamp)

    # 灯丝本体：要能看见它在发光
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.048, location=lamp.location)
    bulb = bpy.context.object
    bulb.name = "lamp_bulb"
    bulb.data.materials.append(
        mat("bulb_emit", s2l("#FFC46B"), rough=1.0,
            emission=s2l("#FFB24D"), emission_strength=14.0))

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

    ramp.color_ramp.elements[0].position = 0.02
    ramp.color_ramp.elements[0].color = s2l("#DDE8EF")
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = s2l("#2A6699")

    bg.inputs["Strength"].default_value = 7.5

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
    # 1) 客厅，从南往北看大窗
    add_cam("cam_1_living_day", (0.00, -3.05, 1.62), (0.00, 1.90, 1.25), lens=17.0)

    # 2) 玄关通道，站在东端往西看入口
    add_cam("cam_2_hall", (-1.95, -3.05, 1.52), (-4.30, -3.05, 1.20), lens=15.0)

    # 3) 厕所里，朝南透过玻璃往外看（这套配色的原点）
    # 站得比门低、退到北端：这样灯在画面上部、门在中间，接近记忆里的视角
    add_cam("cam_3_wc_out", (-2.42, -0.80, 1.44), (-2.42, -3.50, 1.34), lens=14.0)

    # 4) 玄关往东回望客厅
    add_cam("cam_4_hall_to_living", (-4.05, -3.02, 1.50), (1.30, -2.70, 1.22), lens=15.0)

    # 5) 厕所内部，斜看门 + 灯
    add_cam("cam_5_wc_corner", (-2.94, -0.78, 1.55), (-2.10, -2.62, 1.42), lens=16.0)

    # ---- 测量机位：正对目标，画面中心即被测面 ----
    add_cam("m_ref_cool", (0.505, LIV["y0"] + 0.42, 1.40),
            (0.505, LIV["y0"] + 0.02, 1.40), lens=85.0)
    add_cam("m_ref_warm", (WC["x0"] + 0.22, -1.45, 1.40),
            (WC["x0"] + 0.02, -1.45, 1.40), lens=85.0)
    add_cam("m_cream_wall", (-2.25, -1.45, 1.32), (WC["x0"], -1.10, 1.32), lens=26.0)
    add_cam("m_glass_direct", (-2.43, WC["y0"] + 1.15, 1.45),
            (-2.43, WC["y0"], 1.45), lens=58.0)
    add_cam("m_door_direct", (-2.43, WC["y0"] + 1.15, 0.50),
            (-2.43, WC["y0"], 0.50), lens=58.0)

    # ---- 平面图/剖面图用的正交机位 ----
    add_cam("ortho_plan", (0.00, -0.80, 12.0), (0.00, -0.80, 0.0), ortho=13.5)
    add_cam("ortho_section", (-1.20, -9.0, 1.40), (-1.20, -0.80, 1.40), ortho=6.2)


if __name__ == "__main__":
    build()
