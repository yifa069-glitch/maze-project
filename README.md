# 迷宫探险 · Maze Adventure

[中文](#中文) · [English](#english)

## 中文

**未完成的界面实验分支。** 本分支在 Windows 的 Tkinter 界面中试验 Apple 风格的浅色与深色主题、胶囊按钮和棋子弹簧动画。在 Windows 上已通过 30 项自动化测试，其中 6 项覆盖主题、动效与校准提示。双人摄像头实操仍待本分支验证。课堂演示使用[主版本](https://github.com/yifa069-glitch/maze-project/tree/main)。

这是一个用 Python 和 Tkinter 编写的桌面迷宫游戏（Apple 中国官网视觉与物理动效重设计版）。支持浅色/深色模式一键切换、`28px`/`18px` 柔和阴影卡片、胶囊按钮、物理弹簧棋盘移动与撞墙回弹动画。用方向键把蓝色圆点从「起」移到红旗，或打开摄像头，用抬臂和下蹲控制角色。两名玩家也可以共用一台摄像头，在同一张地图上竞速。

### 安装与启动

在 Windows 上安装带有 Tkinter 的 Python 3.11，下载项目后，在包含 `main.py` 的目录打开 PowerShell，依次运行以下命令。键盘模式可以直接游玩，体感模式需要摄像头。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### 怎么玩

- **选地图**。从三个预设关卡中选一关，或选择 15×15、21×21、31×31 三种随机地图。再次点击同一尺寸可生成新地图。
- **键盘单人**。按 ↑、↓、←、→ 在通道中移动。第一次成功移动时开始计时，撞墙不会增加步数。到达红旗后可查看步数和用时。
- **体感单人**。点击「开启摄像头」和「校准」，跟随倒计时放下双臂并保持站姿。抬左臂向左，抬右臂向右，双手举过头顶向上，下蹲向下。
- **双人竞速**。点击「双人体感竞速」，开启摄像头。按镜像预览分站两侧，左侧为 1 号，右侧为 2 号。点击「校准」，双方就绪后倒计时三秒开赛。先到红旗者获胜，同一帧到达则平局。

### 运行测试

在项目目录运行 `.\.venv\Scripts\python.exe -m unittest discover -p "test_*.py"`。测试使用模拟的姿态数据检查动作识别、校准、双人站位和竞速规则，无需连接摄像头。

## English

**Work in progress.** This Windows/Tkinter branch explores an Apple-inspired interface with light and dark themes, pill-shaped buttons and spring-based movement. All 30 automated tests passed on Windows, including six for the theme, animation and calibration overlay. A live two-player webcam session still needs verification on this branch. The [main version](https://github.com/yifa069-glitch/maze-project/tree/main) is used for the classroom demo.

Maze Adventure is a Python and Tkinter desktop game. Guide the blue marker from the start tile (起) to the red flag with the arrow keys, or use arm movements and squats with a webcam. Two players can share one camera and race through the same maze. The game interface is in Chinese.

### Install and run

On Windows, install Python 3.11 with Tkinter. Download the project, open PowerShell in the folder containing `main.py`, and run the following commands. A webcam is optional for keyboard play.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### How to play

- **Choose a map.** Pick one of three preset levels or generate a 15×15, 21×21, or 31×31 maze. Click the same size again to generate a fresh layout.
- **Keyboard solo.** Use the arrow keys to move along the passages. The timer starts on your first successful move. Bumping into a wall leaves the step count unchanged. Reach the flag to see your time and steps.
- **Webcam solo.** Click **开启摄像头** (Start camera), then **校准** (Calibrate). Follow the countdown and stand still with your arms lowered. Raise your left or right arm to move in that direction, raise both hands above your head to move up, and squat to move down.
- **Two-player race.** Click **双人体感竞速** (Two-player race) and start the camera. In the mirrored preview, player 1 stands on the left and player 2 on the right. Click **校准**. Once both players are ready, a three-second countdown starts the race. The first player to reach the flag wins. Finishing in the same frame is a tie.

### Run the tests

From the project folder, run `.\.venv\Scripts\python.exe -m unittest discover -p "test_*.py"`. The tests use simulated pose data to check gestures, calibration, player assignment, and race rules without a webcam.
