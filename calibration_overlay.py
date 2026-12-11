"""在游戏摄像头预览上标出 Apple 暗色毛玻璃风格的校准状态与参考肩线。"""

from apple_theme import apple_font, resolve_font_family


def _create_rounded_rect(canvas, x1, y1, x2, y2, radius, **kwargs):
    """在 Tk Canvas 上绘制平滑圆角矩形。"""
    r = max(2.0, min(float(radius), (x2 - x1) / 2.0, (y2 - y1) / 2.0))
    points = (
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    )
    return canvas.create_polygon(points, smooth=True, splinesteps=16, **kwargs)


class Overlay:
    stage_colors = {
        "waiting": "#2a2a2d",
        "countdown": "#f56300",
        "sampling": "#0071e3",
        "ready": "#03a10e",
        "lost": "#e30000",
    }

    def __init__(self, canvas):
        self.canvas = canvas
        self.last_view = None
        self.font_family = resolve_font_family(canvas)

    def clear(self):
        self.canvas.delete("calibration_overlay")
        self.last_view = None

    def draw(self, players, x, y, w, h, seconds=0):
        players = tuple(players)
        view = (players, x, y, w, h, seconds)
        if view == self.last_view:
            return
        self.clear()
        self.last_view = view
        if min(w, h) < 12:
            return
        c = self.canvas
        tag = "calibration_overlay"
        column = w / max(1, len(players))
        font_size = max(13, min(19, round(column / 15)))
        detail_size = max(11, min(15, round(column / 18)))
        margin = max(6, min(12, round(w / 60)))

        for index, player in enumerate(players):
            left = round(x + index * column) + margin
            right = round(x + (index + 1) * column) - margin
            text_width = max(1, right - left - 20)
            baseline = getattr(player, "shoulder_y", None)
            if baseline is not None and 0 <= baseline <= 1:
                line_y = y + baseline * h
                inset = (right - left) * 0.16
                line = (left + inset, line_y, right - inset, line_y)
                c.create_line(*line, fill="#161617", width=4, tags=tag)
                c.create_line(
                    *line,
                    fill="#00d959",
                    width=2,
                    dash=(7, 5),
                    tags=(tag, "shoulder_reference"),
                )

            name = f"{index + 1}号" if len(players) > 1 else "玩家"
            title = c.create_text(
                left + 12,
                y + margin + 6,
                anchor="nw",
                text=f"{name}  {player.status}",
                width=text_width,
                fill="#f5f5f7",
                font=apple_font(self.font_family, font_size, "bold"),
                tags=(tag, "player_status"),
            )
            bottom = c.bbox(title)[3] + 6
            bar = _create_rounded_rect(
                c,
                left,
                y + margin,
                right,
                bottom,
                radius=10,
                fill=self.stage_colors.get(player.stage, "#2a2a2d"),
                outline="#48484a",
                width=1,
                tags=tag,
            )
            c.tag_lower(bar, title)

            details = "\n".join(t for t in (player.parameters, player.offset) if t)
            if details:
                text = c.create_text(
                    left + 12,
                    y + h - margin - 6,
                    anchor="sw",
                    text=details,
                    width=text_width,
                    fill="#f5f5f7",
                    font=apple_font(self.font_family, detail_size, "normal"),
                    tags=(tag, "player_parameters"),
                )
                top = c.bbox(text)[1] - 6
                panel = _create_rounded_rect(
                    c,
                    left,
                    top,
                    right,
                    y + h - margin,
                    radius=12,
                    fill="#1d1d1f",
                    outline="#48484a",
                    width=1,
                    tags=tag,
                )
                c.tag_lower(panel, text)

        if seconds > 0:
            cx, cy = x + w / 2, y + h / 2
            size = max(32, min(74, round(h * 0.22)))
            label_size = max(13, min(20, round(size * 0.34)))
            label = c.create_text(
                cx,
                cy - size * 0.44,
                anchor="center",
                text="校准倒计时",
                fill="#f5f5f7",
                font=apple_font(self.font_family, label_size, "bold"),
                tags=tag,
            )
            number = c.create_text(
                cx,
                cy + label_size * 0.55,
                anchor="center",
                text=str(seconds),
                fill="#ff791b",
                font=apple_font(self.font_family, size, "bold"),
                tags=(tag, "calibration_countdown"),
            )
            bounds = c.bbox(label)
            bottom = c.bbox(number)[3]
            panel = _create_rounded_rect(
                c,
                bounds[0] - 20,
                bounds[1] - 8,
                bounds[2] + 20,
                bottom + 8,
                radius=22,
                fill="#161617",
                outline="#48484a",
                width=1,
                tags=tag,
            )
            c.tag_lower(panel, label)
