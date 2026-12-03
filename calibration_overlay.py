"""在游戏摄像头预览上标出校准状态和每位玩家的参考肩线。"""


class Overlay:
    stage_colors = {
        "waiting": "#294761",
        "countdown": "#754008",
        "sampling": "#80510B",
        "ready": "#00654F",
        "lost": "#9B3032",
    }

    def __init__(self, canvas):
        self.canvas = canvas
        self.last_view = None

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
        font_size = max(14, min(21, round(column / 14)))
        detail_size = max(12, min(17, round(column / 16)))
        margin = max(3, min(8, round(w / 85)))

        for index, player in enumerate(players):
            left = round(x + index * column) + margin
            right = round(x + (index + 1) * column) - margin
            text_width = max(1, right - left - 12)
            baseline = getattr(player, "shoulder_y", None)
            if baseline is not None and 0 <= baseline <= 1:
                line_y = y + baseline * h
                inset = (right - left) * .18
                line = (left + inset, line_y, right - inset, line_y)
                c.create_line(*line, fill="#152632", width=3, tags=tag)
                c.create_line(*line, fill="#FFF081",
                              width=2, dash=(7, 5), tags=(tag, "shoulder_reference"))

            name = f"{index + 1}号" if len(players) > 1 else "玩家"
            title = c.create_text(left + 6, y + margin + 4, anchor="nw",
                                  text=f"{name}  {player.status}", width=text_width,
                                  fill="white", font=("微软雅黑", -font_size, "bold"),
                                  tags=(tag, "player_status"))
            bottom = c.bbox(title)[3] + 4
            bar = c.create_rectangle(left, y + margin, right, bottom,
                                     fill=self.stage_colors.get(player.stage, "#294761"),
                                     outline="", tags=tag)
            c.tag_lower(bar, title)

            details = "\n".join(t for t in (player.parameters, player.offset) if t)
            if details:
                text = c.create_text(left + 6, y + h - margin - 4, anchor="sw",
                                     text=details, width=text_width, fill="#FFFFFF",
                                     font=("微软雅黑", -detail_size), tags=(tag, "player_parameters"))
                top = c.bbox(text)[1] - 4
                panel = c.create_rectangle(left, top, right, y + h - margin,
                                           fill="#172934", outline="", tags=tag)
                c.tag_lower(panel, text)

        if seconds > 0:
            cx, cy = x + w / 2, y + h / 2
            size = max(30, min(76, round(h * .23)))
            label_size = max(14, min(22, round(size * .35)))
            label = c.create_text(cx, cy - size * .45, anchor="center", text="校准倒计时",
                                  fill="white", font=("微软雅黑", -label_size, "bold"), tags=tag)
            number = c.create_text(cx, cy + label_size / 2, anchor="center",
                                   text=str(seconds), fill="#FFE279",
                                   font=("微软雅黑", -size, "bold"), tags=(tag, "calibration_countdown"))
            bounds = c.bbox(label)
            bottom = c.bbox(number)[3]
            panel = c.create_rectangle(bounds[0] - 14, bounds[1] - 5,
                                       bounds[2] + 14, bottom + 3, outline="#FFE279",
                                       width=2, fill="#2F2617", tags=tag)
            c.tag_lower(panel, label)
