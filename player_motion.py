"""棋子动画使用格子坐标，游戏规则仍使用整数行、列。"""

from collections import deque
from dataclasses import dataclass
from math import exp, pi, sin, tau


STEP_SECONDS = 0.100
DIRECTIONS = {"Up": (-1, 0), "Down": (1, 0), "Left": (0, -1), "Right": (0, 1)}


@dataclass
class Pose:
    row: float
    col: float
    direction: str | None = None
    stretch: float = 1.0


class PlayerMotion:
    def __init__(self, start):
        self.pose = Pose(*start)
        self.pending = deque()
        self.progress = 0.0

    def add(self, source, target, direction):
        self.pending.append((source, target, direction))

    def advance(self, seconds):
        # 连按时加快追赶，逐段经过拐角，避免沿对角线穿过墙块。
        while self.pending:
            source, target, direction = self.pending[0]
            duration = STEP_SECONDS / len(self.pending)
            remaining = (1 - self.progress) * duration
            if seconds + 1e-12 >= remaining:
                self.pose = Pose(*target, direction)
                self.pending.popleft()
                self.progress = 0.0
                seconds = max(0.0, seconds - remaining)
                continue
            self.progress += seconds / duration
            t = self.progress
            dr, dc = DIRECTIONS[direction]
            if source == target:
                pulse = sin(pi * t) ** 2
                distance = 0.15 * pulse
                stretch = 1 - 0.18 * pulse
            else:
                # 临界阻尼阶跃响应，按一个周期归一化，落点精确对齐格心。
                phase = tau * t
                distance = (1 - (1 + phase) * exp(-phase)) / (1 - (1 + tau) * exp(-tau))
                stretch = 1 + 0.12 * sin(pi * distance)
            self.pose = Pose(source[0] + dr * distance, source[1] + dc * distance,
                             direction, stretch)
            break
        return self.pose
