<div align="center">

<img src="maze-icon.png" width="96" height="96" alt="迷宫探险应用图标">

# 迷宫探险 · Maze Adventure

用方向键走迷宫，或和朋友共用一台摄像头，用身体动作竞速。

简体中文 · [English](README.en.md)

[快速开始](#快速开始) · [操作指南](#操作指南) · [双人竞速](#双人竞速) · [项目结构](#项目结构) · [测试与打包](#测试与打包)

</div>

---

迷宫探险是一款用 Python 和 Tkinter 编写的 Windows 桌面游戏。三个预设关卡从 7×7 的入门迷宫起步，也可以用随机回溯法生成 15×15、21×21 或 31×31 的新地图。单人模式记录步数和用时，双人模式让两位玩家在同一张地图上争先抵达红旗。

<p align="center">
  <img src="docs/screenshots/gameplay.png" width="620" alt="第 1 关实机画面：玩家从绿色起点向右走了一格，步数为 1，红旗位于右下角">
</p>

**实验分支（未完成）**　[Apple 风格界面](https://github.com/yifa069-glitch/maze-project/tree/apple-ui-wip)沿用 Windows/Tkinter，试验浅色与深色主题、胶囊按钮和棋子弹簧动画。课堂演示和下方运行说明使用主分支。

## 快速开始

**课堂演示**　如果手头有打包好的 `迷宫探险.exe`，双击即可进入第 1 关，按 **→** 迈出第一步。键盘游玩无需摄像头。

**从源码运行**　在 Windows 上安装带 Tkinter 的 64 位 Python 3.11。下载并解压仓库，在含有 `main.py` 的目录打开 PowerShell，依次运行以下命令。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## 操作指南

选择「预设关卡」可重复挑战同一地图。选择「随机关卡」后，再点一次当前尺寸即可换图。单人计时从第一次成功移动开始。撞墙时棋子会回弹，步数保持原值。

| 方向 | 键盘 | 摄像头动作 |
| --- | :---: | --- |
| 向左 | ← | 抬左臂，也可屈肘把左手举到左肩旁 |
| 向右 | → | 抬右臂，也可屈肘把右手举到右肩旁 |
| 向上 | ↑ | 双手举过头顶 |
| 向下 | ↓ | 下蹲 |

使用体感时，先点「开启摄像头」，再点「校准」。按倒计时提示放下双臂、保持站姿。每次动作后回到起始姿势，再做下一个动作。姿态模型随仓库提供，在本机运行。

## 双人竞速

1. 点击「双人体感竞速」，摄像头会自动开启。按**镜像预览**分站两侧，画面左边是 1 号，右边是 2 号。
2. 点击「校准」。双方就绪后，等待三秒倒计时，用上表的动作控制各自的棋子。两人可以经过同一格，编号会错开显示。
3. 先到红旗者获胜，同一帧到达算平局。任一玩家失去就绪状态时，比赛和计时一起暂停。双方再次就绪后，重新倒计时开赛。

## 项目结构

| 想了解什么 | 从哪里读起 |
| --- | --- |
| 三个预设关卡如何存储，随机迷宫如何生成 | [关卡数据](data/levels/) · [随机回溯算法](maze.py) |
| 如何判定撞墙、计步、暂停和双人胜负 | [游戏规则](game.py) |
| 摄像头画面如何变成方向输入 | [摄像头输入](camera_input.py) · [手势识别与校准](gestures.py) · [上半身姿态模型接口](upper_body_pose.py) |
| 为什么连续转弯能逐格显示，撞墙后能回弹 | [棋子动画](player_motion.py) · [Tkinter 界面](ui.py) |

## 测试与打包

**运行测试。** 28 项自动化测试覆盖手势、校准、双人竞速、结算弹窗和棋子动画。测试无需摄像头，界面用例需要可用的 Tk 图形环境。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

**制作 Windows 单文件版。** 在已装好项目依赖的环境中运行以下命令。[打包配置](maze.spec) 会将关卡、姿态模型和图标一并写入 `dist\迷宫探险.exe`。

```powershell
.\.venv\Scripts\python.exe -m pip install PyInstaller==6.22.3
.\.venv\Scripts\python.exe -m PyInstaller maze.spec
```
