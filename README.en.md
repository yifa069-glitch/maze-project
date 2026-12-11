<div align="center">

<img src="maze-icon.png" width="96" height="96" alt="Maze Adventure app icon">

# Maze Adventure

Navigate a maze with the arrow keys, or share a webcam and race a friend using arm movements and squats.

[简体中文](README.md) · English

[Quick start](#quick-start) · [Controls](#controls) · [Two-player race](#two-player-race) · [Project guide](#project-guide) · [Tests and packaging](#tests-and-packaging)

</div>

---

Maze Adventure is a Windows desktop game built with Python and Tkinter. Play three preset levels, starting with a 7×7 maze, or generate a 15×15, 21×21 or 31×31 maze using randomized backtracking. Solo play tracks your steps and time. In a two-player race, both players navigate the same maze to the red flag. The interface is in Chinese.

<p align="center">
  <img src="docs/screenshots/gameplay.png" width="620" alt="Level 1 after one right-arrow press. The blue player is one tile to the right of the green start, and the red flag is in the lower-right corner.">
</p>

**Experimental branch (work in progress).** The [Apple-inspired interface](https://github.com/yifa069-glitch/maze-project/tree/apple-ui-wip) explores light and dark themes, pill-shaped buttons and spring-based movement in Windows/Tkinter. The classroom demo and the instructions below use the main branch.

## Quick start

**Classroom demo.** If you have the packaged `迷宫探险.exe`, double-click it to open level 1. Press **→** to take your first step. Keyboard play works without a webcam.

**Run from source.** Install 64-bit Python 3.11 with Tkinter on Windows. Download and extract the repository, open PowerShell in the folder containing `main.py`, and run these commands.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Controls

Select **预设关卡** to replay a preset level or **随机关卡** to generate a maze. Select the same size again for a fresh layout. In solo play the timer starts on your first successful move. Hitting a wall makes the marker bounce back without adding a step.

| Direction | Key | Webcam gesture |
| --- | :---: | --- |
| Left | ← | Raise your left arm, or bend your elbow and bring your hand beside your left shoulder |
| Right | → | Raise your right arm, or bend your elbow and bring your hand beside your right shoulder |
| Up | ↑ | Raise both hands above your head |
| Down | ↓ | Squat |

For webcam play, click **开启摄像头** (Start camera), then **校准** (Calibrate). Follow the countdown and stand still with your arms lowered. Return to your starting pose between gestures. The pose models are included in the repository and run locally.

## Two-player race

1. Click **双人体感竞速** (Two-player race) to start the camera. Stand on opposite sides of the **mirrored preview**. Player 1 is on the left and player 2 is on the right.
2. Click **校准**. When both players are ready, a three-second countdown starts. Use the gestures above to move. Players can share a tile, with their numbers displayed side by side.
3. The first player to reach the flag wins. Finishing in the same camera frame is a tie. If either player loses ready status, the race and timer pause. A new countdown starts when both are ready again.

## Project guide

| Topic | Source |
| --- | --- |
| Preset levels and random maze generation | [Level data](data/levels/) · [Randomized backtracking](maze.py) |
| Collisions, step counts, timing and race results | [Game rules](game.py) |
| Turning camera frames into directional input | [Camera input](camera_input.py) · [Gesture recognition and calibration](gestures.py) · [Upper-body pose inference](upper_body_pose.py) |
| Following turns and bouncing off walls | [Player animation](player_motion.py) · [Tkinter interface](ui.py) |

## Tests and packaging

**Run the tests.** The 28 automated tests cover gestures, calibration, two-player races, result dialogs and player animation. They run without a webcam. UI tests need a working Tk display.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

**Build a Windows executable.** After installing the project dependencies, run the commands below. The [PyInstaller configuration](maze.spec) bundles the levels, pose models and icons into `dist\迷宫探险.exe`.

```powershell
.\.venv\Scripts\python.exe -m pip install PyInstaller==6.22.3
.\.venv\Scripts\python.exe -m PyInstaller maze.spec
```
