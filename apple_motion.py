"""Apple 物理弹簧求解器与 CSS 贝塞尔缓动常量（依据 apple-cn-design-and-motion-spec.md 第 3/5.2 节）。"""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt

from apple_theme import blend_hex


APPLE_SPRING_PRESETS: dict[str, dict[str, float]] = {
    # 临界阻尼 (zeta = 1.000, w0 = 10.000 rad/s)：滚动透明度、渐变进度、位移/缩放贴合
    "scrollCritical": {"mass": 1.0, "stiffness": 100.0, "damping": 20.0},
    # 近临界阻尼 (zeta = 0.953, w0 = 10.488 rad/s)：近零过冲收敛
    "smoothSettle": {"mass": 1.0, "stiffness": 110.0, "damping": 20.0},
    # 高刚度欠阻尼 (zeta = 0.884, w0 = 14.142 rad/s)：高频响状态切换
    "snappy": {"mass": 1.0, "stiffness": 200.0, "damping": 25.0},
    # 标准欠阻尼 (zeta = 0.707, w0 = 14.142 rad/s)：单次过冲回弹
    "standard": {"mass": 1.0, "stiffness": 200.0, "damping": 20.0},
    # 欠阻尼回振 (zeta = 0.530, w0 = 14.142 rad/s)：多周期回弹反馈
    "bouncyFast": {"mass": 1.0, "stiffness": 200.0, "damping": 15.0},
    # 过冲弹簧 (zeta = 0.500, w0 = 10.000 rad/s)：图标、色板展开、按钮宽度变化
    "iconAndSwatch": {"mass": 1.0, "stiffness": 100.0, "damping": 10.0},
    # 高过冲弹簧 (zeta = 0.400, w0 = 10.000 rad/s)：入场引导与模式切换
    "introAndMode": {"mass": 1.0, "stiffness": 100.0, "damping": 8.0},
}


APPLE_CSS_TIMING: dict[str, dict[str, object]] = {
    "controlInstant": {"durationMs": 100, "easing": "linear"},
    "localNavReveal": {"durationMs": 230, "easing": "ease"},
    "navLinkStaggerBase": {
        "durationMs": 240,
        "delayBaseMs": 200,
        "delayStepMs": 20,
        "easing": "cubic-bezier(0.4, 0, 0.6, 1)",
    },
    "navCurtain": {
        "durationMs": 320,
        "openDelayMs": 80,
        "closeDelayMs": 120,
        "easing": "cubic-bezier(0.4, 0, 0.6, 1)",
    },
    "swatchExpand": {
        "durationMs": 400,
        "staggerStepMs": 50,
        "easing": "cubic-bezier(0.3, 2, 0.5, 1)",
    },
    "canvasReveal": {
        "durationMs": 700,
        "delayMs": 250,
        "easing": "cubic-bezier(0.34, 2.16, 0.64, 1)",
    },
    "timedDotExpand": {"durationMs": 250, "cycleMs": 3000, "easing": "ease-in"},
}


def spring_metrics(mass: float, stiffness: float, damping: float) -> tuple[float, float]:
    """返回二阶弹簧的固有角频率 ω0 与阻尼比 ζ。"""
    omega0 = sqrt(stiffness / mass)
    zeta = damping / (2.0 * sqrt(stiffness * mass))
    return omega0, zeta


@dataclass
class Spring1D:
    """二阶阻尼谐振离散积分器：v_{t+dt} = v_t + ((-k*(x - x_target) - c*v_t) / m) * dt。"""

    position: float = 0.0
    target: float = 0.0
    velocity: float = 0.0
    mass: float = 1.0
    stiffness: float = 200.0
    damping: float = 25.0

    @classmethod
    def from_preset(
        cls,
        preset: str = "snappy",
        position: float = 0.0,
        target: float | None = None,
    ) -> "Spring1D":
        params = APPLE_SPRING_PRESETS[preset]
        return cls(
            position=float(position),
            target=float(position if target is None else target),
            velocity=0.0,
            **params,
        )

    def set_preset(self, preset: str) -> None:
        params = APPLE_SPRING_PRESETS[preset]
        self.mass = params["mass"]
        self.stiffness = params["stiffness"]
        self.damping = params["damping"]

    def set_target(self, target: float) -> None:
        self.target = float(target)

    def snap(self, position: float) -> None:
        self.position = float(position)
        self.target = float(position)
        self.velocity = 0.0

    def impulse(self, delta_velocity: float) -> None:
        self.velocity += float(delta_velocity)

    def step(self, dt: float) -> float:
        if dt <= 0.0:
            return self.position
        clamped = min(float(dt), 0.05)
        substeps = 2 if clamped > 0.02 else 1
        sub_dt = clamped / substeps
        k = self.stiffness
        c = self.damping
        m = self.mass
        for _ in range(substeps):
            accel = (-k * (self.position - self.target) - c * self.velocity) / m
            self.velocity += accel * sub_dt
            self.position += self.velocity * sub_dt
        return self.position

    def is_settled(self, pos_eps: float = 0.002, vel_eps: float = 0.01) -> bool:
        return (
            abs(self.position - self.target) <= pos_eps
            and abs(self.velocity) <= vel_eps
        )


class Spring2D:
    """二维平面物理弹簧（用于棋盘角色行/列坐标顺滑移动与撞墙回弹）。"""

    def __init__(
        self,
        row: float = 0.0,
        col: float = 0.0,
        preset: str = "snappy",
    ):
        self.row = Spring1D.from_preset(preset, position=row, target=row)
        self.col = Spring1D.from_preset(preset, position=col, target=col)

    def set_preset(self, preset: str) -> None:
        self.row.set_preset(preset)
        self.col.set_preset(preset)

    def set_target(self, row: float, col: float) -> None:
        self.row.set_target(row)
        self.col.set_target(col)

    def snap(self, row: float, col: float) -> None:
        self.row.snap(row)
        self.col.snap(col)

    def impulse(self, d_row: float, d_col: float) -> None:
        self.row.impulse(d_row)
        self.col.impulse(d_col)

    def step(self, dt: float) -> tuple[float, float]:
        return self.row.step(dt), self.col.step(dt)

    @property
    def position(self) -> tuple[float, float]:
        return (self.row.position, self.col.position)

    def is_settled(self, pos_eps: float = 0.002, vel_eps: float = 0.01) -> bool:
        return self.row.is_settled(pos_eps, vel_eps) and self.col.is_settled(pos_eps, vel_eps)


def _sample_bezier(p1: float, p2: float, u: float) -> float:
    return ((1.0 - 3.0 * p2 + 3.0 * p1) * u + (3.0 * p2 - 6.0 * p1)) * u * u + (3.0 * p1) * u


def _sample_bezier_slope(p1: float, p2: float, u: float) -> float:
    return (3.0 * (1.0 - 3.0 * p2 + 3.0 * p1) * u + 2.0 * (3.0 * p2 - 6.0 * p1)) * u + 3.0 * p1


def cubic_bezier(p1x: float, p1y: float, p2x: float, p2y: float, t: float) -> float:
    """求解 CSS cubic-bezier(p1x, p1y, p2x, p2y) 在进度 t ∈ [0, 1] 时的纵轴输出。"""
    x = max(0.0, min(1.0, float(t)))
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0

    # 先用牛顿迭代求解 x(u) = t，不收敛时回退二分法。
    u = x
    for _ in range(6):
        err = _sample_bezier(p1x, p2x, u) - x
        if abs(err) < 1e-6:
            return _sample_bezier(p1y, p2y, u)
        slope = _sample_bezier_slope(p1x, p2x, u)
        if abs(slope) < 1e-6:
            break
        u = max(0.0, min(1.0, u - err / slope))

    lo, hi = 0.0, 1.0
    u = x
    for _ in range(18):
        val = _sample_bezier(p1x, p2x, u)
        if abs(val - x) < 1e-6:
            break
        if x > val:
            lo = u
        else:
            hi = u
        u = 0.5 * (lo + hi)
    return _sample_bezier(p1y, p2y, u)


def ease_nav(t: float) -> float:
    """导航与状态切换曲线：cubic-bezier(0.4, 0, 0.6, 1)。"""
    return cubic_bezier(0.4, 0.0, 0.6, 1.0, t)


def ease_card(t: float) -> float:
    """卡片与翻页曲线：cubic-bezier(0, 0, 0.5, 1)。"""
    return cubic_bezier(0.0, 0.0, 0.5, 1.0, t)


def ease_overshoot_swatch(t: float) -> float:
    """色板展开模拟过冲曲线：cubic-bezier(0.3, 2, 0.5, 1)。"""
    return cubic_bezier(0.3, 2.0, 0.5, 1.0, t)


def ease_overshoot_canvas(t: float) -> float:
    """Canvas 视图揭示过冲曲线：cubic-bezier(0.34, 2.16, 0.64, 1)。"""
    return cubic_bezier(0.34, 2.16, 0.64, 1.0, t)


class ColorTween:
    """使用 Apple 导航贝塞尔曲线 (0.4, 0, 0.6, 1) 平滑过渡十六进制色值。"""

    def __init__(self, initial_hex: str, duration_s: float = 0.24):
        self.start_hex = initial_hex
        self.current_hex = initial_hex
        self.target_hex = initial_hex
        self.duration_s = max(0.01, float(duration_s))
        self.elapsed_s = self.duration_s

    def set_target(self, target_hex: str) -> None:
        if target_hex.lower() == self.target_hex.lower():
            return
        self.start_hex = self.current_hex
        self.target_hex = target_hex
        self.elapsed_s = 0.0

    def snap(self, color_hex: str) -> None:
        self.start_hex = color_hex
        self.current_hex = color_hex
        self.target_hex = color_hex
        self.elapsed_s = self.duration_s

    def step(self, dt: float) -> str:
        if self.elapsed_s >= self.duration_s:
            self.current_hex = self.target_hex
            return self.current_hex
        self.elapsed_s = min(self.duration_s, self.elapsed_s + max(0.0, float(dt)))
        progress = ease_nav(self.elapsed_s / self.duration_s)
        self.current_hex = blend_hex(self.start_hex, self.target_hex, progress)
        return self.current_hex

    def is_settled(self) -> bool:
        return self.elapsed_s >= self.duration_s
