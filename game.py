import math
import time

def move_player(player, direction, maze):
    # 先算出角色想去的格子，player 仍然保存原位置
    row, col = player

    if direction == "Up":
        row -= 1
    elif direction == "Down":
        row += 1
    elif direction == "Left":
        col -= 1
    elif direction == "Right":
        col += 1

    # 检查目标格是否超出地图
    rows = len(maze)
    cols = len(maze[0])
    if row < 0 or row >= rows or col < 0 or col >= cols:
        return player

    # 地图中 1 表示墙，撞墙时留在原位置
    if maze[row][col] == 1:
        return player

    # 目标格在地图内，而且是通道，可以移动
    return row, col

def move_and_count(player, direction, maze, steps):
    new_player = move_player(player, direction, maze)

    if new_player != player:
        steps += 1

    return new_player, steps


def start_timer():
    return time.monotonic()     #   看一眼电脑里的秒表，读出此刻的秒数。


def get_elapsed_seconds(start_time):
    if start_time is None:
        return 0

    return int(time.monotonic() - start_time)


class GameRound:
    """保存一次挑战的移动、计时和通关状态。"""

    def __init__(self, start):
        self.player = start
        self.steps = 0
        self.start_time = None
        self.finish_seconds = None

    def elapsed_seconds(self):
        if self.finish_seconds is not None:
            return self.finish_seconds
        return get_elapsed_seconds(self.start_time)

    def move(self, direction, maze, end):
        """成功移动时返回 True，撞墙或已经通关时返回 False。"""
        if self.finish_seconds is not None:
            return False

        previous = self.player
        self.player, self.steps = move_and_count(previous, direction, maze, self.steps)
        if self.player == previous:
            return False

        if self.start_time is None:
            self.start_time = start_timer()
        if self.player == end:
            self.finish_seconds = self.elapsed_seconds()
        return True


class DuelRound:
    """按同一摄像帧处理两名玩家，共享一只只在比赛中走动的秒表。"""

    def __init__(self, start):
        self.players = [start, start]
        self.steps = [0, 0]
        self.phase = "waiting"
        self.winners = ()
        self._countdown_end = None
        self._running_since = None
        self._played_seconds = 0.0

    def elapsed_seconds(self, now=None):
        elapsed = self._played_seconds
        if self._running_since is not None:
            if now is None:
                now = time.monotonic()
            elapsed += max(0.0, now - self._running_since)
        return int(elapsed)

    def countdown_remaining(self, now):
        if self._countdown_end is None:
            return 0
        return max(0, math.ceil(self._countdown_end - now))

    def _stop_clock(self, now):
        if self._running_since is not None:
            self._played_seconds += now - self._running_since
            self._running_since = None

    def update(self, now, ready_pair, direction_pair, maze, end):
        """有一方未就绪时冻结整局，双方移动完成后统一结算。"""
        if self.phase == "finished":
            return
        if not all(ready_pair):
            self._stop_clock(now)
            self._countdown_end = None
            self.phase = "waiting"
            return
        if self.phase == "waiting":
            self._countdown_end = now + 3
            self.phase = "countdown"
        if self.phase == "countdown":
            if now < self._countdown_end:
                return
            self._running_since = self._countdown_end
            self._countdown_end = None
            self.phase = "running"

        for i, direction in enumerate(direction_pair):
            if direction is not None:
                self.players[i], self.steps[i] = move_and_count(
                    self.players[i], direction, maze, self.steps[i]
                )
        self.winners = tuple(i + 1 for i, player in enumerate(self.players) if player == end)
        if self.winners:
            self._stop_clock(now)
            self.phase = "finished"
