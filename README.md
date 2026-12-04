<div align="center">

# 迷宫探险 · Maze Adventure

**用方向键独自走出迷宫，或和朋友共用一台摄像头，看看谁先抵达红旗。**

[简体中文](#中文) · [English](#english)

![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-0078D4)
![Tkinter](https://img.shields.io/badge/GUI-Tkinter-486B67)

[快速开始](#快速开始) · [操作指南](#操作指南) · [双人竞速](#双人竞速) · [运行测试](#运行测试)

</div>

---

## 中文

迷宫探险是一款 Python 和 Tkinter 桌面游戏。选择三个预设关卡之一，或生成 15×15、21×21、31×31 的随机迷宫。再次点击同一尺寸即可换一张地图。

### 快速开始

在 Windows 上安装带 Tkinter 的 Python 3.11。下载并解压项目，在包含 `main.py` 的目录打开 PowerShell，然后运行：

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### 操作指南

从「起」出发，把蓝色圆点移到红旗。键盘模式可直接游玩。使用体感时，点击「开启摄像头」和「校准」，跟随倒计时放下双臂，保持站姿。

| 移动方向 | 键盘 | 摄像头动作 |
| --- | :---: | --- |
| 向左 | ← | 抬左臂 |
| 向右 | → | 抬右臂 |
| 向上 | ↑ | 双手举过头顶 |
| 向下 | ↓ | 下蹲 |

单人模式从第一次成功移动开始计时，撞墙不计步。到达红旗后可查看总步数和用时。

### 双人竞速

1. 点击「双人体感竞速」，开启摄像头。
2. 按镜像预览分站两侧。左侧为 1 号玩家，右侧为 2 号玩家。
3. 点击「校准」。双方就绪后，等待三秒倒计时结束，用上表的动作在同一张地图上竞速。先到红旗者获胜，同一帧到达则平局。

### 运行测试

在项目目录执行以下命令。测试使用模拟姿态数据检查动作识别、校准、双人站位和竞速规则，无需连接摄像头。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -p "test_*.py"
```

---

## English

Maze Adventure is a Python and Tkinter desktop game with a Chinese interface. Play solo using the arrow keys or a webcam, or share one camera for a two-player race. Choose from three preset levels or generate a 15×15, 21×21, or 31×31 maze. Select the same size again for a new layout.

[Quick start](#quick-start) · [Controls](#controls) · [Two-player race](#two-player-race) · [Run the tests](#run-the-tests)

### Quick start

On Windows, install Python 3.11 with Tkinter. Download and extract the project, open PowerShell in the folder containing `main.py`, and run:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### Controls

Guide the blue marker from the start tile (起) to the red flag. You can play immediately with the keyboard. For webcam controls, click **开启摄像头** (Start camera), then **校准** (Calibrate). Follow the countdown and stand still with your arms lowered.

| Direction | Key | Webcam gesture |
| --- | :---: | --- |
| Left | ← | Raise your left arm |
| Right | → | Raise your right arm |
| Up | ↑ | Raise both hands above your head |
| Down | ↓ | Squat |

In solo mode, the timer starts on your first successful move. Hitting a wall adds no steps. Reach the red flag to see your time and step count.

### Two-player race

1. Click **双人体感竞速** (Two-player race) and start the camera.
2. Stand on opposite sides of the mirrored preview, with player 1 on the left and player 2 on the right.
3. Click **校准** (Calibrate). Once both players are ready, wait for the three-second countdown, then race through the same maze using the gestures above. The first player to reach the flag wins. Finishing in the same frame is a tie.

### Run the tests

Run the command below from the project folder. The tests use simulated pose data to check gestures, calibration, player assignment, and race rules without a webcam.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -p "test_*.py"
```
