import tkinter as tk
from math import ceil
from pathlib import Path
from queue import Empty
from time import monotonic
from tkinter import messagebox, ttk
from PIL import Image, ImageTk

from apple_motion import ColorTween, Spring2D
from apple_theme import (
    APPLE_THEMES,
    AppleCard,
    AppleStyleManager,
    apple_font,
    blend_hex,
    recolor_icon_photo,
    resolve_font_family,
)
from calibration_overlay import Overlay
from camera_input import ACTION_NAMES, CameraInput
from game import DuelRound, GameRound
from maze import generate_maze
from storage import load_level


def _draw_rounded_cell(canvas, x1, y1, x2, y2, radius, **kwargs):
    r = max(1.0, min(float(radius), (x2 - x1) / 2.0, (y2 - y1) / 2.0))
    pts = (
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
    return canvas.create_polygon(pts, smooth=True, splinesteps=12, **kwargs)


def _draw_players(canvas, player, cell_size, theme, second_player=None, font_family="微软雅黑"):
    canvas.delete("player_layer")
    if second_player is not None:
        shared = abs(player[0] - second_player[0]) < 0.08 and abs(player[1] - second_player[1]) < 0.08
        specs = (
            (player, str(theme["p1_fill"]), str(theme["p1_halo"])),
            (second_player, str(theme["p2_fill"]), str(theme["p2_halo"])),
        )
        for index, (position, color, halo) in enumerate(specs):
            offset = (0.28 + 0.44 * index) if shared else 0.5
            cx = (position[1] + offset) * cell_size
            cy = (position[0] + 0.5) * cell_size
            radius = cell_size * (0.23 if shared else 0.37)
            halo_r = radius * 1.24
            canvas.create_oval(
                cx - halo_r, cy - halo_r, cx + halo_r, cy + halo_r,
                fill=halo, outline="", tags=("player_layer", "racer"),
            )
            canvas.create_oval(
                cx - radius, cy - radius, cx + radius, cy + radius,
                fill=color, outline="#ffffff", width=max(1, cell_size // 18),
                tags=("player_layer", "racer"),
            )
            canvas.create_text(
                cx, cy, text=str(index + 1), fill="#ffffff",
                tags=("player_layer", "racer"),
                font=apple_font(font_family, max(7, int(radius * 1.45)), "bold"),
            )
        return

    cy = (player[0] + 0.5) * cell_size
    cx = (player[1] + 0.5) * cell_size
    radius = max(3.0, cell_size * 0.36)
    halo_r = radius * 1.32
    canvas.create_oval(
        cx - halo_r, cy - halo_r, cx + halo_r, cy + halo_r,
        fill=str(theme["p1_halo"]), outline="", tags="player_layer",
    )
    canvas.create_oval(
        cx - radius, cy - radius, cx + radius, cy + radius,
        fill=str(theme["p1_fill"]), outline="#ffffff",
        width=max(1, cell_size // 16), tags="player_layer",
    )
    if cell_size >= 16:
        dot_r = max(1.5, radius * 0.28)
        canvas.create_oval(
            cx - radius * 0.35 - dot_r,
            cy - radius * 0.35 - dot_r,
            cx - radius * 0.35 + dot_r,
            cy - radius * 0.35 + dot_r,
            fill="#ffffff",
            outline="",
            tags="player_layer",
        )


def draw_maze(
    canvas,
    maze,
    start,
    end,
    player,
    cell_size,
    second_player=None,
    theme=None,
    font_family="微软雅黑",
):
    """绘制迷宫静态棋盘与当前角色位置（支持浅色/深色主题与浮点弹簧坐标）。"""
    t = theme or APPLE_THEMES["light"]
    canvas.delete("all")
    wall = str(t["maze_wall"])
    wall_edge = str(t["maze_wall_edge"])
    road = str(t["maze_road"])
    grid_line = str(t["maze_grid"])

    rows = len(maze)
    cols = len(maze[0])
    canvas.create_rectangle(
        0, 0, cols * cell_size, rows * cell_size,
        fill=road, outline="", tags="maze_static",
    )

    for row, cells in enumerate(maze):
        for col, cell in enumerate(cells):
            x, y = col * cell_size, row * cell_size
            if cell == 1:
                canvas.create_rectangle(
                    x, y, x + cell_size, y + cell_size,
                    fill=wall, outline="", tags="maze_static",
                )
                if cell_size >= 10 and row > 0 and maze[row - 1][col] == 0:
                    canvas.create_line(
                        x, y, x + cell_size, y,
                        fill=wall_edge, width=1, tags="maze_static",
                    )
            else:
                canvas.create_line(
                    x, y + cell_size - 1, x + cell_size - 1, y + cell_size - 1,
                    x + cell_size - 1, y,
                    fill=grid_line, tags="maze_static",
                )

    # 起点微章
    sx, sy = start[1] * cell_size, start[0] * cell_size
    inset = max(1, cell_size // 12)
    if cell_size >= 14:
        _draw_rounded_cell(
            canvas,
            sx + inset, sy + inset,
            sx + cell_size - inset, sy + cell_size - inset,
            radius=max(3, cell_size // 5),
            fill=str(t["start_bg"]),
            outline="",
            tags="maze_static",
        )
    else:
        canvas.create_rectangle(
            sx, sy, sx + cell_size, sy + cell_size,
            fill=str(t["start_bg"]), outline="", tags="maze_static",
        )
    canvas.create_text(
        sx + cell_size / 2, sy + cell_size / 2,
        text="起",
        font=apple_font(font_family, max(7, int(cell_size * 0.48)), "bold"),
        fill=str(t["start_fg"]),
        tags="maze_static",
    )

    # 终点红旗
    ex, ey = end[1] * cell_size, end[0] * cell_size
    if cell_size >= 14:
        _draw_rounded_cell(
            canvas,
            ex + inset, ey + inset,
            ex + cell_size - inset, ey + cell_size - inset,
            radius=max(3, cell_size // 5),
            fill=str(t["end_bg"]),
            outline="",
            tags="maze_static",
        )
    else:
        canvas.create_rectangle(
            ex, ey, ex + cell_size, ey + cell_size,
            fill=str(t["end_bg"]), outline="", tags="maze_static",
        )
    pole_x = ex + cell_size * 0.34
    canvas.create_line(
        pole_x, ey + cell_size * 0.22, pole_x, ey + cell_size * 0.78,
        fill=str(t["end_fg"]), width=max(1, cell_size // 13),
        capstyle="round", tags="maze_static",
    )
    canvas.create_polygon(
        pole_x, ey + cell_size * 0.21,
        ex + cell_size * 0.78, ey + cell_size * 0.36,
        pole_x, ey + cell_size * 0.52,
        fill=str(t["end_fg"]), outline="", tags="maze_static",
    )

    _draw_players(
        canvas,
        player,
        cell_size,
        t,
        second_player=second_player,
        font_family=font_family,
    )


def create_window(initial_theme: str = "light"):
    """创建遵循 Apple 中国官网量化设计与动效规范的主界面窗口。"""
    root = tk.Tk()
    root.title("迷宫探险")
    if root.tk.call("tk", "windowingsystem") == "win32":
        ico = Path(__file__).with_name("maze.ico")
        if ico.is_file():
            root.iconbitmap(default=str(ico))
    root.minsize(900, 720)
    root.geometry("980x760")

    try:
        level = load_level(1)
    except (OSError, ValueError) as error:
        messagebox.showerror(
            "关卡加载失败",
            f"无法加载第1关：\n{error}",
            parent=root,
        )
        root.destroy()
        return

    maze = level["maze"]
    start = tuple(level["start"])
    end = tuple(level["end"])
    game = GameRound(start)
    current_level_name = level["name"]

    font_family = resolve_font_family(root)
    AppleStyleManager(root, font_family=font_family)

    theme_name = initial_theme if initial_theme in APPLE_THEMES else "light"
    theme = APPLE_THEMES[theme_name]
    root.configure(bg=str(theme["bg_page"]))

    # ─── 顶部 Global Nav Bar (54px + 1px 发丝底线) ───────────────────────────
    nav_bar = tk.Frame(root, bg=str(theme["bg_nav"]), height=54)
    nav_bar.pack(fill="x")
    nav_bar.pack_propagate(False)
    nav_inner = tk.Frame(nav_bar, bg=str(theme["bg_nav"]))
    nav_inner.pack(fill="both", expand=True, padx=24)

    title_group = tk.Frame(nav_inner, bg=str(theme["bg_nav"]))
    title_group.pack(side="left", pady=8)
    title_label = tk.Label(
        title_group,
        text="迷宫探险",
        font=apple_font(font_family, 21, "bold"),
        bg=str(theme["bg_nav"]),
        fg=str(theme["text_primary"]),
    )
    title_label.pack(side="left")
    subtitle_label = tk.Label(
        title_group,
        text="体感与寻路",
        font=apple_font(font_family, 12, "normal"),
        bg=str(theme["bg_nav"]),
        fg=str(theme["text_secondary"]),
    )
    subtitle_label.pack(side="left", padx=(10, 0), pady=(4, 0))

    nav_right = tk.Frame(nav_inner, bg=str(theme["bg_nav"]))
    nav_right.pack(side="right", pady=8)

    theme_button = ttk.Button(
        nav_right,
        text="深色模式" if theme_name == "light" else "浅色模式",
        style=f"AppleCompact.{theme_name}.TButton",
    )
    theme_button.pack(side="right", padx=(12, 0))

    time_chip = tk.Frame(nav_right, bg=str(theme["fill_quaternary"]), padx=12, pady=4)
    time_chip.pack(side="right", padx=(8, 0))
    time_label = tk.Label(
        time_chip,
        text="用时：0 秒",
        font=apple_font(font_family, 12, "normal"),
        bg=str(theme["fill_quaternary"]),
        fg=str(theme["text_secondary_alt"]),
    )
    time_label.pack()

    steps_chip = tk.Frame(nav_right, bg=str(theme["fill_quaternary"]), padx=12, pady=4)
    steps_chip.pack(side="right")
    steps_label = tk.Label(
        steps_chip,
        text="步数：0",
        font=apple_font(font_family, 12, "bold"),
        bg=str(theme["fill_quaternary"]),
        fg=str(theme["text_primary"]),
    )
    steps_label.pack()

    nav_hairline = tk.Frame(root, bg=str(theme["hairline"]), height=1)
    nav_hairline.pack(fill="x")

    # ─── 悬浮 Local-Nav 关卡与模式选择卡片 (18px 圆角) ───────────────────────
    localnav_card = AppleCard(
        root,
        theme,
        radius=18,
        inner_pad=(14, 8),
        use_shadow=True,
        auto_height=True,
        height=64,
    )
    localnav_card.pack(fill="x", padx=22, pady=(10, 4))

    selector_row = tk.Frame(localnav_card.body, bg=str(theme["bg_card"]))
    selector_row.pack(fill="x", expand=True)

    mode_track = tk.Frame(
        selector_row,
        bg=str(theme["fill_quaternary"]),
        padx=3,
        pady=3,
    )
    mode_track.pack(side="left")

    options_frame = tk.Frame(selector_row, bg=str(theme["bg_card"]))
    options_frame.pack(side="right")

    random_tip_label = tk.Label(
        root,
        text="再次点击当前地图尺寸按钮，可重新生成同尺寸的随机地图。",
        font=apple_font(font_family, 12, "normal"),
        fg=str(theme["text_secondary"]),
        bg=str(theme["bg_page"]),
    )

    # ─── 运行状态与动画引擎状态 ─────────────────────────────────────────────
    timer_job = None
    camera = None
    camera_job = None
    duel = None
    race_started = False
    reopen_camera = False
    current_cell_size = 24
    last_static_key = None

    p1_spring = Spring2D(start[0], start[1], preset="snappy")
    p2_spring = Spring2D(start[0], start[1], preset="snappy")
    anim_job = None
    last_anim_tick = monotonic()

    status_tone = "idle"
    status_tween = ColorTween(str(theme["fill_quaternary"]), duration_s=0.24)
    status_dot_tween = ColorTween(str(theme["text_tertiary"]), duration_s=0.24)

    def _tone_palette(tone: str, t: dict[str, object]) -> tuple[str, str, str]:
        if tone == "active":
            bg = blend_hex(str(t["bg_card"]), str(t["accent_blue"]), 0.14)
            return bg, str(t["accent_blue"]), str(t["link"])
        if tone == "calibrating":
            bg = blend_hex(str(t["bg_card"]), str(t["semantic_orange_fill"]), 0.16)
            return bg, str(t["semantic_orange_fill"]), str(t["semantic_orange_text"])
        if tone == "ready":
            bg = blend_hex(str(t["bg_card"]), str(t["semantic_green_fill"]), 0.15)
            return bg, str(t["enviro_green"]), str(t["semantic_green_text"])
        if tone == "error":
            bg = blend_hex(str(t["bg_card"]), str(t["semantic_red_text"]), 0.14)
            return bg, str(t["semantic_red_text"]), str(t["semantic_red_text"])
        return str(t["fill_quaternary"]), str(t["text_tertiary"]), str(t["text_primary"])

    def _classify_status_tone(text: str) -> str:
        if "未开启" in text or "已关闭" in text:
            return "idle"
        if any(k in text for k in ("获胜", "平局", "就绪", "竞速中", "识别中", "保持")):
            if "等待" in text or "失去" in text or "暂停" in text:
                return "calibrating"
            return "ready"
        if any(k in text for k in ("校准", "倒计时", "准备", "等待", "开赛", "暂停")):
            return "calibrating"
        if any(k in text for k in ("失败", "断开", "无法", "找不到", "停止", "失去")):
            return "error"
        if any(k in text for k in ("正在加载", "开启", "关闭摄像头…")):
            return "active"
        return "idle"

    def _apply_status_colors(bg: str, dot: str, fg: str) -> None:
        status_pill.configure(bg=bg)
        status_dot.configure(bg=bg)
        status_dot.itemconfigure(status_dot_item, fill=dot)
        status_label.configure(bg=bg, fg=fg)

    def set_status_text(text: str, animate: bool = True) -> None:
        nonlocal status_tone
        status_label.config(text=text)
        status_tone = _classify_status_tone(text)
        target_bg, target_dot, fg = _tone_palette(status_tone, theme)
        status_label.configure(fg=fg)
        if animate:
            status_tween.set_target(target_bg)
            status_dot_tween.set_target(target_dot)
            _schedule_animation()
        else:
            status_tween.snap(target_bg)
            status_dot_tween.snap(target_dot)
            _apply_status_colors(target_bg, target_dot, fg)

    def _step_animations() -> None:
        nonlocal anim_job, last_anim_tick
        anim_job = None
        now = monotonic()
        dt = min(0.05, max(0.001, now - last_anim_tick))
        last_anim_tick = now

        need_more = False
        if not p1_spring.is_settled() or (duel is not None and not p2_spring.is_settled()):
            p1_pos = p1_spring.step(dt)
            if duel is not None:
                p2_pos = p2_spring.step(dt)
                _draw_players(
                    canvas, p1_pos, current_cell_size, theme,
                    second_player=p2_pos, font_family=font_family,
                )
            else:
                _draw_players(
                    canvas, p1_pos, current_cell_size, theme,
                    second_player=None, font_family=font_family,
                )
            need_more = True
        else:
            p1_spring.snap(p1_spring.row.target, p1_spring.col.target)
            if duel is not None:
                p2_spring.snap(p2_spring.row.target, p2_spring.col.target)

        if not status_tween.is_settled() or not status_dot_tween.is_settled():
            bg = status_tween.step(dt)
            dot = status_dot_tween.step(dt)
            _, _, fg = _tone_palette(status_tone, theme)
            _apply_status_colors(bg, dot, fg)
            need_more = True

        if need_more:
            anim_job = root.after(16, _step_animations)

    def _schedule_animation() -> None:
        nonlocal anim_job, last_anim_tick
        if anim_job is None:
            last_anim_tick = monotonic()
            anim_job = root.after(16, _step_animations)

    def update_timer():
        nonlocal timer_job
        time_label.config(text=f"用时：{game.elapsed_seconds()} 秒")
        timer_job = root.after(200, update_timer)

    def stop_timer():
        nonlocal timer_job
        if timer_job is not None:
            root.after_cancel(timer_job)
            timer_job = None

    def restart_round():
        nonlocal game, duel, race_started, last_static_key
        race_started = False
        stop_timer()
        if camera is not None:
            camera.round_id += 1
            set_status_text("点击「校准」记录本局站姿", animate=False)
            calibrate_button.config(text="校准")
            clear_preview()
        action_label.config(text="最近动作：—")
        game = GameRound(start)
        p1_spring.snap(start[0], start[1])
        p2_spring.snap(start[0], start[1])
        last_static_key = None
        if duel is not None:
            duel = DuelRound(start)
            steps_label.config(text="1号：0 步　2号：0 步")
            action_label.config(text="最近动作：等待开赛")
            if camera is not None and not camera.stop.is_set():
                set_status_text("请按预览左右分站，点击「校准」", animate=False)
            elif camera is None:
                set_status_text("请开启摄像头，按镜像预览左右分站", animate=False)
        else:
            steps_label.config(text="步数：0")
            if camera is None:
                set_status_text("摄像头未开启", animate=False)
        time_label.config(text="用时：0 秒")
        redraw_maze()
        canvas.focus_set()

    selected_option = tk.StringVar()

    def switch_level(level_number):
        nonlocal maze, start, end, current_level_name, last_static_key
        try:
            new_level = load_level(level_number)
        except (OSError, ValueError) as error:
            selected_option.set(current_level_name)
            messagebox.showerror(
                "关卡加载失败",
                f"无法加载第{level_number}关：\n{error}",
                parent=root,
            )
            return
        maze = new_level["maze"]
        start = tuple(new_level["start"])
        end = tuple(new_level["end"])
        current_level_name = new_level["name"]
        selected_option.set(current_level_name)
        last_static_key = None
        restart_round()

    def switch_random_level(option):
        nonlocal maze, start, end, current_level_name, last_static_key
        sizes = {
            "简单：15×15": 15,
            "中等：21×21": 21,
            "困难：31×31": 31,
        }
        size = sizes[option]
        new_maze, new_start, new_end = generate_maze(size)
        maze = new_maze
        start = new_start
        end = new_end
        current_level_name = option
        selected_option.set(option)
        last_static_key = None
        restart_round()

    def redraw_maze(event=None):
        nonlocal current_cell_size, last_static_key
        rows, cols = len(maze), len(maze[0])
        width = map_area.winfo_width()
        height = map_area.winfo_height()
        if width <= 1 or height <= 1:
            return
        cell_size = min(50, max(1, (width - 8) // cols), max(1, (height - 8) // rows))
        if cell_size < 1:
            return
        current_cell_size = cell_size
        canvas.config(width=cols * cell_size, height=rows * cell_size)
        static_key = (id(maze), rows, cols, start, end, cell_size, theme_name)
        if static_key != last_static_key:
            if duel is None:
                draw_maze(
                    canvas, maze, start, end, p1_spring.position, cell_size,
                    theme=theme, font_family=font_family,
                )
            else:
                draw_maze(
                    canvas, maze, start, end, p1_spring.position, cell_size,
                    second_player=p2_spring.position, theme=theme, font_family=font_family,
                )
            last_static_key = static_key
        else:
            if duel is None:
                _draw_players(
                    canvas, p1_spring.position, cell_size, theme,
                    second_player=None, font_family=font_family,
                )
            else:
                _draw_players(
                    canvas, p1_spring.position, cell_size, theme,
                    second_player=p2_spring.position, font_family=font_family,
                )

    def move_character(direction):
        if duel is not None:
            return
        moved = game.move(direction, maze, end)
        if not moved:
            if game.finish_seconds is None:
                impulses = {
                    "Up": (-2.4, 0.0),
                    "Down": (2.4, 0.0),
                    "Left": (0.0, -2.4),
                    "Right": (0.0, 2.4),
                }
                dr, dc = impulses.get(direction, (0.0, 0.0))
                p1_spring.impulse(dr, dc)
                _schedule_animation()
            return
        steps_label.config(text=f"步数：{game.steps}")
        p1_spring.set_target(game.player[0], game.player[1])
        _schedule_animation()
        if game.finish_seconds is not None:
            p1_spring.snap(game.player[0], game.player[1])
            redraw_maze()
            stop_timer()
            time_label.config(text=f"用时：{game.finish_seconds} 秒")
            messagebox.showinfo(
                "通关结算",
                f"{current_level_name} 挑战成功！\n步数：{game.steps}\n用时：{game.finish_seconds} 秒",
                parent=root,
            )
        elif timer_job is None:
            update_timer()

    mode_buttons = []
    option_buttons = []

    def show_options(mode):
        for widget in options_frame.winfo_children():
            widget.destroy()
        option_buttons.clear()

        if mode == "preset":
            options = ["第1关：入门", "第2关：进阶", "第3关：挑战"]
        else:
            options = ["简单：15×15", "中等：21×21", "困难：31×31"]

        selected_option.set(options[0])

        for number, option in enumerate(options, start=1):
            option_button = ttk.Radiobutton(
                options_frame,
                text=option,
                variable=selected_option,
                value=option,
                style=f"AppleOption.{theme_name}.TRadiobutton",
            )
            if mode == "preset":
                option_button.config(command=lambda n=number: switch_level(n))
            else:
                option_button.config(command=lambda text=option: switch_random_level(text))
            option_button.pack(side="left", padx=(6, 0))
            option_buttons.append(option_button)

        if mode == "preset":
            random_tip_label.pack_forget()
            switch_level(1)
        else:
            random_tip_label.pack(anchor="w", before=play_area, padx=26, pady=(2, 4))
            switch_random_level(options[0])

    selected_mode = tk.StringVar(value="preset")
    for value, label in (("preset", "预设关卡"), ("random", "随机关卡")):
        btn = ttk.Radiobutton(
            mode_track,
            text=label,
            variable=selected_mode,
            value=value,
            style=f"AppleMode.{theme_name}.TRadiobutton",
            command=lambda mode=value: show_options(mode),
        )
        btn.pack(side="left", padx=2)
        mode_buttons.append(btn)

    # ─── 主游戏区（左侧 28px 迷宫卡片 + 右侧 28px 摄像头暗色卡片）──────────────
    play_area = tk.Frame(root, bg=str(theme["bg_page"]))
    play_area.pack(fill="both", expand=True, padx=22, pady=(4, 2))
    play_area.grid_propagate(False)
    play_area.rowconfigure(0, weight=1)
    play_area.columnconfigure(0, weight=1, uniform="panes")

    maze_card = AppleCard(
        play_area,
        theme,
        radius=28,
        inner_pad=(14, 14),
        use_shadow=True,
    )
    maze_card.grid(row=0, column=0, sticky="nsew")
    map_area = tk.Frame(maze_card.body, bg=str(theme["bg_card"]))
    map_area.pack(fill="both", expand=True)

    canvas = tk.Canvas(map_area, bg=str(theme["maze_road"]), highlightthickness=0)
    canvas.place(relx=0.5, rely=0.5, anchor="center")
    map_area.bind("<Configure>", redraw_maze)
    for direction in ("Up", "Down", "Left", "Right"):
        canvas.bind(f"<{direction}>", lambda event: move_character(event.keysym))

    preview_card = AppleCard(
        play_area,
        theme,
        radius=28,
        inner_pad=(10, 10),
        fill_key="preview_card_bg",
        border_key="preview_card_border",
        use_shadow=True,
    )
    preview_card.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
    preview = tk.Canvas(
        preview_card.body,
        name="preview",
        width=1,
        height=1,
        bg="#161617",
        highlightthickness=0,
    )
    preview.pack(fill="both", expand=True)
    frame_item = preview.create_image(0, 0, anchor="nw", tags="frame")
    overlay = Overlay(preview)
    preview_card.grid_remove()

    # ─── 棋盘图例与双人模式切换行 ───────────────────────────────────────────
    legend = tk.Frame(root, bg=str(theme["bg_page"]))
    legend.pack(fill="x", padx=26, pady=(4, 4))

    duel_button = ttk.Button(
        legend,
        text="双人体感竞速",
        style=f"ApplePageSecondary.{theme_name}.TButton",
    )
    duel_button.pack(side="right")

    player_legend = tk.Label(
        legend,
        text="●  玩家",
        fg=str(theme["p1_fill"]),
        bg=str(theme["bg_page"]),
        font=apple_font(font_family, 13, "bold"),
    )
    player_legend.pack(side="left", padx=(0, 18))

    second_legend = tk.Label(
        legend,
        text="●  2号 · 预览右侧",
        fg=str(theme["p2_fill"]),
        bg=str(theme["bg_page"]),
        font=apple_font(font_family, 13, "bold"),
    )

    start_legend = tk.Label(
        legend,
        text="起  起点",
        fg=str(theme["start_fg"]),
        bg=str(theme["bg_page"]),
        font=apple_font(font_family, 13, "normal"),
    )
    start_legend.pack(side="left", padx=(0, 18))

    end_legend = tk.Label(
        legend,
        text="⚑  终点",
        fg=str(theme["end_fg"]),
        bg=str(theme["bg_page"]),
        font=apple_font(font_family, 13, "normal"),
    )
    end_legend.pack(side="left")

    # ─── 底部控制坞站卡片 (18px 圆角) ──────────────────────────────────────
    controls_card = AppleCard(
        root,
        theme,
        radius=18,
        inner_pad=(18, 12),
        use_shadow=True,
        auto_height=True,
        height=174,
    )
    controls_card.pack(side="bottom", fill="x", padx=22, pady=(2, 14))

    guide_primary = tk.Label(
        controls_card.body,
        text="抬左臂 ←    抬右臂 →    双手举过头顶 ↑    下蹲 ↓",
        font=apple_font(font_family, 14, "bold"),
        bg=str(theme["bg_card"]),
        fg=str(theme["text_primary"]),
    )
    guide_primary.pack(anchor="w")

    guide_secondary = tk.Label(
        controls_card.body,
        text="点击「校准」，倒计时后放下双臂保持站姿。左右移动可贴身屈肘，把单手举到同侧肩旁。",
        font=apple_font(font_family, 12, "normal"),
        bg=str(theme["bg_card"]),
        fg=str(theme["text_secondary"]),
    )
    guide_secondary.pack(anchor="w", pady=(2, 8))

    status_row = tk.Frame(controls_card.body, bg=str(theme["bg_card"]))
    status_row.pack(fill="x")
    status_row.columnconfigure(0, weight=1)

    status_pill = tk.Frame(status_row, bg=str(theme["fill_quaternary"]), padx=10, pady=5)
    status_pill.grid(row=0, column=0, sticky="ew")
    status_dot = tk.Canvas(
        status_pill, width=10, height=10,
        bg=str(theme["fill_quaternary"]), highlightthickness=0, bd=0,
    )
    status_dot.pack(side="left", padx=(2, 8))
    status_dot_item = status_dot.create_oval(1, 1, 9, 9, fill=str(theme["text_tertiary"]), outline="")

    status_label = tk.Label(
        status_pill,
        text="摄像头未开启",
        fg=str(theme["text_primary"]),
        bg=str(theme["fill_quaternary"]),
        font=apple_font(font_family, 13, "bold"),
        justify="left",
        anchor="w",
    )
    status_label.pack(side="left", fill="x", expand=True)
    status_pill.bind(
        "<Configure>",
        lambda event: status_label.configure(wraplength=max(80, event.width - 42)),
    )

    action_chip = tk.Frame(status_row, bg=str(theme["bg_subtle"]), padx=12, pady=5)
    action_chip.grid(row=0, column=1, sticky="w", padx=(10, 0))
    action_label = tk.Label(
        action_chip,
        text="最近动作：—",
        fg=str(theme["text_secondary"]),
        bg=str(theme["bg_subtle"]),
        font=apple_font(font_family, 12, "normal"),
    )
    action_label.pack()

    icon_dir = Path(__file__).resolve().parent / "assets"
    camera_icon_path = icon_dir / "camera.png"
    retry_icon_path = icon_dir / "rotate-ccw.png"

    button_frame = tk.Frame(status_row, bg=str(theme["bg_card"]))
    button_frame.grid(row=1, column=0, columnspan=2, sticky="e", pady=(10, 0))

    camera_icon = recolor_icon_photo(camera_icon_path, "#ffffff", size=(16, 16))
    retry_icon = recolor_icon_photo(retry_icon_path, str(theme["text_primary"]), size=(16, 16))

    camera_button = ttk.Button(
        button_frame,
        text="开启摄像头",
        image=camera_icon,
        compound="left",
        style=f"ApplePrimary.{theme_name}.TButton",
    )
    camera_button.image = camera_icon
    camera_button.pack(side="left")

    calibrate_button = ttk.Button(
        button_frame,
        text="校准",
        state="disabled",
        style=f"AppleSecondary.{theme_name}.TButton",
    )
    calibrate_button.pack(side="left", padx=(8, 0))

    retry_button = ttk.Button(
        button_frame,
        text="重新挑战",
        image=retry_icon,
        compound="left",
        style=f"AppleNeutral.{theme_name}.TButton",
    )
    retry_button.image = retry_icon
    retry_button.pack(side="left", padx=(8, 0))

    quit_button = ttk.Button(
        button_frame,
        text="退出游戏",
        style=f"AppleNeutral.{theme_name}.TButton",
    )
    quit_button.pack(side="left", padx=(8, 0))

    # ─── 预览与摄像头交互逻辑 ──────────────────────────────────────────────
    shown_packet = None
    shown_size = None
    preview_photo = None

    def clear_preview():
        nonlocal shown_packet, shown_size, preview_photo
        preview.itemconfigure(frame_item, image="")
        overlay.clear()
        shown_packet = shown_size = preview_photo = None

    def refresh_preview():
        nonlocal shown_packet, shown_size, preview_photo
        packet = camera.latest_preview
        deadline = camera.calibration_deadline
        seconds = max(0, ceil(deadline - monotonic())) if deadline is not None else 0
        size = preview.winfo_width(), preview.winfo_height()
        if min(size) <= 1:
            return
        if packet is None or packet[0] != camera.round_id:
            if seconds:
                overlay.draw((), 0, 0, *size, seconds=seconds)
            elif shown_packet is not None:
                clear_preview()
            return
        _, rgb, players = packet
        height, width = rgb.shape[:2]
        scale = min(size[0] / width, size[1] / height)
        draw_size = max(1, int(width * scale)), max(1, int(height * scale))
        x, y = (size[0] - draw_size[0]) // 2, (size[1] - draw_size[1]) // 2
        if packet is not shown_packet or size != shown_size:
            preview_photo = ImageTk.PhotoImage(
                Image.fromarray(rgb).resize(draw_size, Image.Resampling.BILINEAR)
            )
            preview.coords(frame_item, x, y)
            preview.itemconfigure(frame_item, image=preview_photo)
            shown_packet, shown_size = packet, size
            calibrate_button.config(state="normal")
        overlay.draw(players, x, y, *draw_size, seconds=seconds)

    def start_calibration():
        if camera is None or camera.stop.is_set():
            return
        camera.request_calibration()
        calibrate_button.config(text="重新校准")
        if duel is not None:
            duel.update(monotonic(), (False, False), (None, None), maze, end)
        action_label.config(text="最近动作：准备校准")
        set_status_text("准备校准 · 请就位，倒计时后保持不动")
        refresh_preview()

    def hide_preview():
        calibrate_button.config(state="disabled", text="校准")
        clear_preview()
        preview_card.grid_remove()
        play_area.columnconfigure(1, weight=0, uniform="")

    def result_text():
        return "平局！双方同时到达终点" if len(duel.winners) == 2 else f"{duel.winners[0]}号玩家获胜！"

    def process_duel_frame(value):
        nonlocal race_started
        now, ready, directions, statuses = value
        if duel.phase == "finished":
            set_status_text(result_text())
            return
        previous = tuple(duel.players)
        duel.update(now, ready, directions, maze, end)
        if previous != tuple(duel.players):
            p1_spring.set_target(duel.players[0][0], duel.players[0][1])
            p2_spring.set_target(duel.players[1][0], duel.players[1][1])
            if duel.phase == "finished":
                p1_spring.snap(duel.players[0][0], duel.players[0][1])
                p2_spring.snap(duel.players[1][0], duel.players[1][1])
                redraw_maze()
            else:
                _schedule_animation()
        if duel.phase in ("running", "finished") and any(directions):
            arrows = {"Up": "↑", "Down": "↓", "Left": "←", "Right": "→"}
            feedback = []
            for i, direction in enumerate(directions):
                if direction:
                    result = "撞墙" if previous[i] == duel.players[i] else "移动"
                    feedback.append(f"{i + 1}号 {arrows[direction]} {result}")
            action_label.config(text="　".join(feedback))
        steps_label.config(text=f"1号：{duel.steps[0]} 步　2号：{duel.steps[1]} 步")
        time_label.config(text=f"用时：{duel.elapsed_seconds(now)} 秒")
        if duel.phase == "waiting":
            prefix = "比赛暂停，等待双方就绪" if race_started else "等待双方就绪"
            message = prefix + "　" + "　".join(
                f"{n}号：{status}" for n, status in enumerate(statuses, 1)
            )
        elif duel.phase == "countdown":
            message = f"双方就绪　{duel.countdown_remaining(now)} 秒后开赛"
        elif duel.phase == "running":
            race_started = True
            message = "竞速中　先到终点获胜"
        else:
            message = result_text()
        set_status_text(message)
        if duel.phase == "finished":
            messagebox.showinfo(
                "双人竞技结算",
                f"{current_level_name}\n{message}\n"
                f"1号玩家：{duel.steps[0]} 步　2号玩家：{duel.steps[1]} 步\n"
                f"用时：{duel.elapsed_seconds(now)} 秒",
                parent=root,
            )

    def poll_camera():
        nonlocal camera, camera_job
        camera_job = None
        while True:
            try:
                round_id, kind, value = camera.messages.get_nowait()
            except Empty:
                break
            if kind == "closed":
                camera = None
                hide_preview()
                set_status_text(value or "摄像头已关闭")
                camera_button.config(text="重试摄像头" if value else "开启摄像头", state="normal")
                if reopen_camera:
                    open_camera()
                elif duel is not None:
                    if duel.phase == "finished":
                        if value:
                            action_label.config(text="摄像头已断开")
                        set_status_text(result_text())
                    else:
                        now = monotonic()
                        duel.update(now, (False, False), (None, None), maze, end)
                        time_label.config(text=f"用时：{duel.elapsed_seconds(now)} 秒")
                return
            if round_id != camera.round_id or camera.stop.is_set():
                continue
            if kind == "duel_frame" and duel is not None:
                process_duel_frame(value)
            elif kind == "status" and duel is None:
                set_status_text(value)
            elif kind == "move" and duel is None and game.finish_seconds is None:
                action_label.config(text="最近动作：" + ACTION_NAMES[value])
                move_character(value)
        if not camera.stop.is_set():
            refresh_preview()
        camera_job = root.after(16, poll_camera)

    def open_camera():
        nonlocal camera, camera_job, reopen_camera
        reopen_camera = False
        camera = CameraInput(duel=True) if duel is not None else CameraInput()
        play_area.columnconfigure(1, weight=1, uniform="panes")
        preview_card.grid()
        set_status_text("正在加载模型并打开摄像头…")
        action_label.config(text="最近动作：准备中" if duel is not None else "最近动作：—")
        camera_button.config(text="关闭摄像头", state="normal")
        camera.thread.start()
        camera_job = root.after(16, poll_camera)

    def toggle_camera():
        if camera is None:
            open_camera()
            return
        camera.stop.set()
        hide_preview()
        camera_button.config(state="disabled")
        set_status_text("正在关闭摄像头…")
        if duel is not None:
            duel.update(monotonic(), (False, False), (None, None), maze, end)

    def toggle_duel():
        nonlocal duel, reopen_camera
        entering = duel is None
        duel = DuelRound(start) if entering else None
        duel_button.config(text="返回单人" if entering else "双人体感竞速")
        retry_button.config(text="再来一局" if entering else "重新挑战")
        player_legend.config(text="●  1号 · 预览左侧" if entering else "●  玩家")
        if entering:
            second_legend.pack(side="left", after=player_legend, padx=(0, 18))
        else:
            second_legend.pack_forget()
        restart_round()
        reopen_camera = entering
        if camera is not None:
            toggle_camera()
        elif entering:
            open_camera()
        else:
            set_status_text("摄像头未开启", animate=False)
            camera_button.config(text="开启摄像头", state="normal")

    def close_window():
        nonlocal camera_job, anim_job
        stop_timer()
        if anim_job is not None:
            root.after_cancel(anim_job)
            anim_job = None
        if camera_job is not None:
            root.after_cancel(camera_job)
            camera_job = None
        if camera is not None:
            camera.stop.set()
            root.withdraw()
            if camera.thread.is_alive():
                root.after(50, close_window)
                return
        root.destroy()

    def apply_theme(new_name: str):
        nonlocal theme_name, theme, last_static_key, camera_icon, retry_icon
        theme_name = new_name
        theme = APPLE_THEMES[theme_name]
        last_static_key = None

        root.configure(bg=str(theme["bg_page"]))
        nav_bar.configure(bg=str(theme["bg_nav"]))
        nav_inner.configure(bg=str(theme["bg_nav"]))
        title_group.configure(bg=str(theme["bg_nav"]))
        nav_right.configure(bg=str(theme["bg_nav"]))
        title_label.configure(bg=str(theme["bg_nav"]), fg=str(theme["text_primary"]))
        subtitle_label.configure(bg=str(theme["bg_nav"]), fg=str(theme["text_secondary"]))
        nav_hairline.configure(bg=str(theme["hairline"]))

        steps_chip.configure(bg=str(theme["fill_quaternary"]))
        steps_label.configure(bg=str(theme["fill_quaternary"]), fg=str(theme["text_primary"]))
        time_chip.configure(bg=str(theme["fill_quaternary"]))
        time_label.configure(bg=str(theme["fill_quaternary"]), fg=str(theme["text_secondary_alt"]))
        theme_button.configure(
            text="深色模式" if theme_name == "light" else "浅色模式",
            style=f"AppleCompact.{theme_name}.TButton",
        )

        localnav_card.set_theme(theme)
        selector_row.configure(bg=str(theme["bg_card"]))
        mode_track.configure(bg=str(theme["fill_quaternary"]))
        options_frame.configure(bg=str(theme["bg_card"]))
        for btn in mode_buttons:
            btn.configure(style=f"AppleMode.{theme_name}.TRadiobutton")
        for btn in option_buttons:
            btn.configure(style=f"AppleOption.{theme_name}.TRadiobutton")
        random_tip_label.configure(bg=str(theme["bg_page"]), fg=str(theme["text_secondary"]))

        play_area.configure(bg=str(theme["bg_page"]))
        maze_card.set_theme(theme)
        map_area.configure(bg=str(theme["bg_card"]))
        canvas.configure(bg=str(theme["maze_road"]))
        preview_card.set_theme(theme)

        legend.configure(bg=str(theme["bg_page"]))
        duel_button.configure(style=f"ApplePageSecondary.{theme_name}.TButton")
        player_legend.configure(bg=str(theme["bg_page"]), fg=str(theme["p1_fill"]))
        second_legend.configure(bg=str(theme["bg_page"]), fg=str(theme["p2_fill"]))
        start_legend.configure(bg=str(theme["bg_page"]), fg=str(theme["start_fg"]))
        end_legend.configure(bg=str(theme["bg_page"]), fg=str(theme["end_fg"]))

        controls_card.set_theme(theme)
        guide_primary.configure(bg=str(theme["bg_card"]), fg=str(theme["text_primary"]))
        guide_secondary.configure(bg=str(theme["bg_card"]), fg=str(theme["text_secondary"]))
        status_row.configure(bg=str(theme["bg_card"]))
        button_frame.configure(bg=str(theme["bg_card"]))
        action_chip.configure(bg=str(theme["bg_subtle"]))
        action_label.configure(bg=str(theme["bg_subtle"]), fg=str(theme["text_secondary"]))

        target_bg, target_dot, fg = _tone_palette(status_tone, theme)
        status_tween.snap(target_bg)
        status_dot_tween.snap(target_dot)
        _apply_status_colors(target_bg, target_dot, fg)

        camera_icon = recolor_icon_photo(camera_icon_path, "#ffffff", size=(16, 16))
        retry_icon = recolor_icon_photo(retry_icon_path, str(theme["text_primary"]), size=(16, 16))
        camera_button.configure(image=camera_icon, style=f"ApplePrimary.{theme_name}.TButton")
        camera_button.image = camera_icon
        calibrate_button.configure(style=f"AppleSecondary.{theme_name}.TButton")
        retry_button.configure(image=retry_icon, style=f"AppleNeutral.{theme_name}.TButton")
        retry_button.image = retry_icon
        quit_button.configure(style=f"AppleNeutral.{theme_name}.TButton")

        redraw_maze()

    def toggle_theme():
        apply_theme("dark" if theme_name == "light" else "light")

    theme_button.configure(command=toggle_theme)
    duel_button.configure(command=toggle_duel)
    camera_button.configure(command=toggle_camera)
    calibrate_button.configure(command=start_calibration)
    retry_button.configure(command=restart_round)
    quit_button.configure(command=close_window)
    root.protocol("WM_DELETE_WINDOW", close_window)

    show_options("preset")
    root.mainloop()
