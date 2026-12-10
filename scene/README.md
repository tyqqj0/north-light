# 3D 场景

## 这个场景是测量工具，不是情绪板

它的作用只有一个：**给出四个数字**，回填进 tokens。原因是这些数量靠眼睛判断不出来——你已经看到了，v0.2 的蓝色饱和度高了 4 倍，肉眼只觉得「有点高」，量出来才知道差多少。

所以这个场景不做踢脚线、不做瓷砖纹理、不做灯具造型。几何只保留与光的分布有关的：墙、地面、门、门玻璃、把手。

详细的量与结论见 `scene/measurements.md`。

## 跑之前要知道的一件事

**渲染器和浏览器是两套合成模型。** Cycles 有物理光传输、GI 反弹、体积散射、AgX 色调映射；浏览器是 sRGB + alpha 叠加 + `backdrop-filter`，没有前者的任何一项。

所以别指望「在 3D 里调好看，照抄色值到 CSS」。正确用法是：

> **把实测值当成彩度与明度的约束，不是当成要复制的目标色。**

`scene/measurements.md` 末尾写清了这条边界。

## 环境

- Blender 5.1.2，Cycles，OptiX
- RTX 5080，一张 1920×1080 / 384 spp 约 16 秒
- 显示变换：每次渲两版，AgX 和 Standard。**Standard 那版才是 CSS 能逼近的目标**

## 文件

| 文件 | 作用 |
|---|---|
| `build_scene.py` | 从零搭出客厅 + 厕所，产出 `north-light.blend`。可重复执行 |
| `measure.py` | 四个数量的测量，产出 `measurements.json` |
| `render.py` | 三个机位的 hero 图，每张 AgX + Standard 两版 |
| `measurements.md` | 结果与结论 |
| `renders/` | 输出（`.gitignore` 掉，需要时重跑） |

## 复现

```sh
blender -b --factory-startup --python scene/build_scene.py
blender -b scene/north-light.blend --python scene/measure.py
blender -b scene/north-light.blend --python scene/render.py -- --samples 512
```

Windows 上 `blender.exe` 不在 PATH 时用完整路径，例如：

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" -b scene/north-light.blend --python scene/measure.py
```

## 几何约定

米，Z 向上，+Y 向北。

```
客厅   x [-1.8, 1.8]   y [-3.5, 3.5]   z [0, 2.7]    白墙
厕所   x [-2.9, -1.8]  y [-2.6, -1.0]  z [0, 2.4]    米色墙
门     x = -1.8 这道墙上，y [-2.35, -1.55]，高 2.0
玻璃   0.15 宽 × 0.975 高（1 : 6.5），中部偏上
```

**墙面颜色的区分是承重的**：客厅是白墙（`#F2F5F6`），厕所是米色墙（`#F4EADA`）。这不是审美选择，是两个模式各自的物理来源。

## 四个光源约定

| 光源 | 设置 | 为什么 |
|---|---|---|
| 天空 | World 用 Z 方向的渐变，无 Sun | **朝北 = 没有直射**，这是整套系统的前提。加了 Sun 就全错 |
| 暖灯 | 厕所内单点光，2200 K 偏黄 | 实测色 (1.00, 0.76, 0.50)。别信记忆，记忆会夸大饱和度 |
| 白墙 | 反照率 0.9，中性 | |
| 木门 | 反照率 0.21，暖棕 | |

## 一个反直觉的实测结论

**玻璃从客厅看是暖的，从厕所看才是蓝的。**

因为透过来的光是厕所里那盏暖灯。蓝只存在于「站在里面往外看」这个方向——那一刻你看到的是外面冷白的客厅。

所以三个机位里，`cam_3_toilet_out` 才是这套配色的原点是。`cam_2` 是最好看的构图，但它展示的是「暖透玻璃」，不是「蓝」。
