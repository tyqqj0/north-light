# agent 入口

仓库是 **North Light**：一套源自一个具体房间的配色与界面语言。核心不是色值，是三条原则。

## 先读

1. `docs/origin.md` —— 出处。注意标了「承重」的段落，那些不能动。
2. `docs/principles.md` —— 三条原则，每条都带违规判断。
3. `docs/light-model.md` —— 双模式是「换主光」，不是反色。

## 改动的边界

- **不要**往 primitives 里加「离轴」的颜色。新颜色必须能回答：它是冷还是暖？属于 `plaster→sky-deep` 还是 `wood→lamp` 这条轴？
- **不要**用 `filter: invert()` 或只调亮度来做暗色模式。
- **不要**引入纯黑、中性灰、硬高光光泽条。
- 暖色不许做背景；蓝色不许做实心填充（`handle` 例外）。

改动后跑：

```sh
python3 scripts/check.py
```

## 状态

`v0.1` 骨架，色值未经 3D 校准。`scene/` 只用于测量四个数，不用于「调感觉」——原因写在 `scene/README.md` 开头，先读那段。
