import tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox      #   加载失败时弹出提示框
from storage import load_level
from maze import generate_maze
from game import DuelRound, GameRound
from player_motion import DIRECTIONS, PlayerMotion, Pose
from time import monotonic
from camera_input import ACTION_NAMES, CameraInput
from calibration_overlay import Overlay
from math import ceil
from queue import Empty
from PIL import Image, ImageTk

def draw_maze(canvas, maze, start, end, player, cell_size, second_player=None, *, poses=None):
    canvas.delete("all")
    wall, road = "#344958", "#FBFCFD"
    # 墙块无描边，可连成整段；通道边缘只留一条浅色辅助线。
    for row, cells in enumerate(maze):
        for col, cell in enumerate(cells):
            x, y = col * cell_size, row * cell_size
            canvas.create_rectangle(x, y, x + cell_size, y + cell_size,
                                    fill=wall if cell == 1 else road, outline="")
            if cell == 0:
                canvas.create_line(x, y + cell_size - 1, x + cell_size - 1,
                                   y + cell_size - 1, x + cell_size - 1, y,
                                   fill="#E3EBEF")

    start_x, start_y = start[1] * cell_size, start[0] * cell_size
    canvas.create_rectangle(start_x, start_y, start_x + cell_size, start_y + cell_size,
                            fill="#BBEBD9", outline="")
    canvas.create_text(start_x + cell_size / 2, start_y + cell_size / 2, text="起",
                       font=("微软雅黑", -max(6, cell_size // 2), "bold"), fill="#176747")

    # 终点用暖色旗帜，玩家用蓝色圆点，缩小棋盘时仍可凭形状区别。
    x, y = end[1] * cell_size, end[0] * cell_size
    canvas.create_rectangle(x, y, x + cell_size, y + cell_size,
                            fill="#FEE3DB", outline="")
    pole_x = x + cell_size * 0.32
    canvas.create_line(pole_x, y + cell_size * 0.22, pole_x, y + cell_size * 0.78,
                       fill="#A33326", width=max(1, cell_size // 14))
    canvas.create_polygon(pole_x, y + cell_size * 0.2,
                          x + cell_size * 0.8, y + cell_size * 0.35,
                          pole_x, y + cell_size * 0.52, fill="#B93E30", outline="")
    if poses is None:
        poses = [Pose(*player)]
        if second_player is not None:
            poses.append(Pose(*second_player))
    draw_players(canvas, poses, cell_size)


def draw_players(canvas, poses, cell_size):
    canvas.delete("player")
    racing = len(poses) == 2
    overlap = 0.0
    if racing:
        a, b = poses
        overlap = max(0.0, 1 - max(abs(a.col - b.col), abs(a.row - b.row)))
    for index, pose in enumerate(poses):
        # 两人接近时渐渐缩小并错开，编号一直随棋子绘制。
        offset = (index - 0.5) * 0.5 * overlap
        cx = (pose.col + 0.5 + offset) * cell_size
        cy = (pose.row + 0.5) * cell_size
        radius = cell_size * (0.40 - 0.16 * overlap if racing else 0.32)
        dr, dc = DIRECTIONS.get(pose.direction, (0, 0))
        along, across = radius * pose.stretch, radius / pose.stretch
        rx, ry = (along, across) if dc else (across, along)
        color = ("#1766B3", "#A64612")[index]
        tags = ("player", "racer" if racing else "solo")
        canvas.create_oval(cx - rx, cy - ry, cx + rx, cy + ry, fill=color,
                           outline="white", width=max(1, cell_size // 18), tags=tags)
        if racing:
            canvas.create_text(cx, cy, text=str(index + 1), fill="white", tags=tags,
                               font=("微软雅黑", -max(5, int(radius * 1.6)), "bold"))
        elif pose.direction and cell_size >= 14:
            # 箭尖与最后一次按键一致，停下后仍可读出面向。
            tip, wing = radius * 0.42, radius * 0.33
            canvas.create_line(cx - dc * wing + dr * wing, cy - dr * wing - dc * wing,
                               cx + dc * tip, cy + dr * tip,
                               cx - dc * wing - dr * wing, cy - dr * wing + dc * wing,
                               fill="white", width=max(1, cell_size // 14),
                               capstyle="round", joinstyle="round", tags=tags)


def create_window():        #   创建界面
    root = tk.Tk()  # 创建主窗口
    root.title("迷宫探险")  # 设置标题栏文字
    if root.tk.call("tk", "windowingsystem") == "win32":
        root.iconbitmap(default=str(Path(__file__).with_name("maze.ico")))
    root.minsize(800, 650)
    root.geometry("900x700")  # 设置初始宽度和高度

    # 程序启动时，读取第1关
    try:
        level = load_level(1)
    except (OSError, ValueError) as error:
        messagebox.showerror(
            "关卡加载失败",
            f"无法加载第1关：\n{error}",
            parent=root
        )
        root.destroy()
        return

    # 从关卡数据中取出地图和起终点
    maze = level["maze"]
    start = tuple(level["start"])
    end = tuple(level["end"])

    # 角色初始位于起点
    game = GameRound(start)

    # 记录当前成功加载的关卡名称
    current_level_name = level["name"]

    # Sun Valley 负责标准控件的悬停、选中与焦点样式。
    try:
        import sv_ttk
    except ImportError:
        pass  # 课程机未安装主题时，仍可使用系统 ttk 外观。
    else:
        sv_ttk.set_theme("light")

    paper, ink, muted = "#F6F8FA", "#203440", "#435B6A"
    root.configure(bg=paper)
    header = tk.Frame(root, bg=paper)
    header.pack(fill="x", padx=24, pady=(14, 6))
    tk.Label(header, text="迷宫探险", font=("微软雅黑", 20, "bold"),
             bg=paper, fg=ink).pack(side="left")
    time_label = tk.Label(header, text="用时：0 秒", font=("微软雅黑", 11),
                          bg=paper, fg=muted)
    time_label.pack(side="right")
    steps_label = tk.Label(header, text="步数：0", font=("微软雅黑", 11, "bold"),
                           bg=paper, fg=ink)
    steps_label.pack(side="right", padx=18)
    selector = tk.Frame(root, bg=paper)
    selector.pack(fill="x", padx=24, pady=(0, 8))
    mode_frame = tk.Frame(selector, bg=paper)
    mode_frame.pack(side="left")
    timer_job = None
    camera = None
    camera_job = None
    duel = None
    race_started = False
    reopen_camera = False
    motions = [PlayerMotion(start)]
    cell_size = 0
    animation_job = None
    animation_time = 0.0
    pending_result = None

    def animate():
        nonlocal animation_job, animation_time, pending_result
        now = monotonic()
        poses = [motion.advance(now - animation_time) for motion in motions]
        animation_time = now
        if cell_size:
            draw_players(canvas, poses, cell_size)
        if any(motion.pending for motion in motions):
            animation_job = root.after(16, animate)
        else:
            animation_job = None
            if pending_result:
                title, message = pending_result
                pending_result = None
                messagebox.showinfo(title, message, parent=root)

    def queue_motion(index, source, target, direction):
        nonlocal animation_job, animation_time
        motions[index].add(source, target, direction)
        if animation_job is None:
            animation_time = monotonic()
            animation_job = root.after(16, animate)

    def clear_animation():
        nonlocal animation_job, pending_result
        if animation_job is not None:
            root.after_cancel(animation_job)
        animation_job = None
        pending_result = None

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
        nonlocal game, duel, race_started, motions  # duel 保存当前这一局双人竞速的状态
        race_started = False
        stop_timer()
        clear_animation()
        motions = [PlayerMotion(start) for _ in range(1 if duel is None else 2)]
        if camera is not None:
            camera.round_id += 1
            status_label.config(text="点击「校准」记录本局站姿")
            calibrate_button.config(text="校准")
            clear_preview()
        action_label.config(text="最近动作：—")
        game = GameRound(start)
        if duel is not None:
            duel = DuelRound(start)
            steps_label.config(text="1号：0 步　2号：0 步")
            action_label.config(text="")
            if camera is not None and not camera.stop.is_set():
                status_label.config(text="请按预览左右分站，点击「校准」")
            elif camera is None:
                status_label.config(text="请开启摄像头，按镜像预览左右分站")
        else:
            steps_label.config(text="步数：0")
        time_label.config(text="用时：0 秒")
        redraw_maze()
        canvas.focus_set()

    # 放置当前模式对应的关卡选项
    options_frame = tk.Frame(selector, bg=paper)
    options_frame.pack(side="right")

    # 记录当前选中的关卡或难度
    selected_option = tk.StringVar()

    # 加载指定关卡，并重新绘制地图
    def switch_level(level_number):
        nonlocal maze, start, end, current_level_name

        # 先读取和检查新关卡，成功后再替换当前地图
        try:
            new_level = load_level(level_number)
        except (OSError, ValueError) as error:
            # 加载失败，恢复原来关卡的选中状态
            selected_option.set(current_level_name)

            messagebox.showerror(
                "关卡加载失败",
                f"无法加载第{level_number}关：\n{error}",
                parent=root
            )
            return

        # 更新地图与起终点
        maze = new_level["maze"]
        start = tuple(new_level["start"])
        end = tuple(new_level["end"])

        # 更新实际加载的关卡名称和选中状态
        current_level_name = new_level["name"]
        selected_option.set(current_level_name)

        restart_round()

    # 根据选择的难度生成随机地图，并重新绘制
    def switch_random_level(option):
        nonlocal maze, start, end, current_level_name

        # 难度文字与地图大小的对应关系
        sizes = {
            "简单：15×15": 15,
            "中等：21×21": 21,
            "困难：31×31": 31
        }

        # 根据选项取得地图大小
        size = sizes[option]

        # 生成新地图，以及对应的起点和终点
        new_maze, new_start, new_end = generate_maze(size)

        # 更新当前地图与起终点
        maze = new_maze
        start = new_start
        end = new_end

        # 更新当前关卡名称和选中状态
        current_level_name = option
        selected_option.set(option)

        # 根据新地图重新绘制画面
        restart_round()

    def redraw_maze(event=None):
        nonlocal cell_size
        # 按地图区域的可用宽高选择格子边长
        rows, cols = len(maze), len(maze[0])
        width = map_area.winfo_width()
        height = map_area.winfo_height()
        if width <= 1 or height <= 1:
            return
        cell_size = min(50, width // cols, height // rows)
        if cell_size < 1:
            return
        canvas.config(width=cols * cell_size, height=rows * cell_size)
        draw_maze(canvas, maze, start, end, game.player, cell_size,
                  poses=[motion.pose for motion in motions])

    def move_character(direction):
        nonlocal pending_result
        if duel is not None or game.finish_seconds is not None:
            return
        previous = game.player
        moved = game.move(direction, maze, end)
        queue_motion(0, previous, game.player, direction)
        if not moved:
            return
        steps_label.config(text=f"步数：{game.steps}")
        if game.finish_seconds is not None:
            stop_timer()
            time_label.config(text=f"用时：{game.finish_seconds} 秒")
            pending_result = (
                "通关结算",
                f"{current_level_name} 挑战成功！\n步数：{game.steps}\n用时：{game.finish_seconds} 秒",
            )
        elif timer_job is None:
            update_timer()

    # 根据入口切换选项
    def show_options(mode):
        # 清除上一种模式的选项
        for widget in options_frame.winfo_children():
            widget.destroy()

        # 准备当前模式的选项文字
        if mode == "preset":
            options = [
                "第1关：入门",
                "第2关：进阶",
                "第3关：挑战"
            ]
        else:
            options = [
                "简单：15×15",
                "中等：21×21",
                "困难：31×31"
            ]

        # 默认选中第一项
        selected_option.set(options[0])

        # 同时取得选项的编号和文字
        for number, option in enumerate(options, start=1):
            option_button = ttk.Radiobutton(
                options_frame,
                text=option,
                variable=selected_option,
                value=option
            )

            # 根据模式，为选项按钮绑定对应操作
            if mode == "preset":
                option_button.config(
                    command=lambda n=number: switch_level(n)
                )
            else:
                option_button.config(
                    command=lambda text=option: switch_random_level(text)
                )

            option_button.pack(side="left", padx=(8, 0))

        # 进入模式后，加载对应的默认地图
        if mode == "preset":
            random_tip_label.pack_forget()
            switch_level(1)
        else:
            random_tip_label.pack(anchor="w", before=play_area, padx=24, pady=(0, 5))
            switch_random_level(options[0])

    # 两个入口共用一个模式变量，启动时默认选中预设关卡
    selected_mode = tk.StringVar(value="preset")
    style = ttk.Style(root)
    style.element_create("Mode.border", "from", "clam", "border")
    style.layout("Mode.TRadiobutton", [
        ("Mode.border", {"sticky": "nswe", "children": [
            ("Radiobutton.focus", {"sticky": "nswe", "children": [
                ("Radiobutton.padding", {"sticky": "nswe", "children": [
                    ("Radiobutton.label", {"sticky": "nswe"})
                ]})
            ]})
        ]})
    ])
    style.configure("Mode.TRadiobutton", padding=(10, 4), background="#E7EDF1",
                    foreground=ink, borderwidth=0, relief="flat")       #   padding 设置的是“预设关卡”和“随机关卡”两个按钮的内边距
    style.map("Mode.TRadiobutton",
              background=[("selected", "#155C91"), ("active", "#D6E3EB")],
              foreground=[("selected", "white")])

    # 选中后显示白色勾号，空白图标让切换前后的按钮宽度一致。
    empty_mark = tk.PhotoImage(master=root, width=14, height=14)
    check_mark = empty_mark.copy()
    for x, y in enumerate((7, 8, 9, 10, 9, 8, 7, 6, 5, 4), start=2):
        check_mark.put("white", to=(x, y - 1, x + 1, y + 2))
    for value, label in (("preset", "预设关卡"), ("random", "随机关卡")):
        button = ttk.Radiobutton(
            mode_frame, text=label, variable=selected_mode, value=value,
            style="Mode.TRadiobutton", compound="left",
            image=(empty_mark, "selected", check_mark),
            command=lambda mode=value: show_options(mode)
        )
        button.mode_marks = (empty_mark, check_mark)
        button.pack(side="left", padx=(0, 4))

    # 底部控制区集中放置体感说明、状态和操作按钮。
    controls = tk.Frame(root, bg=paper)
    controls.pack(side="bottom", fill="x", padx=24, pady=(5, 14))
    tk.Label(controls, text="抬左臂 ←    抬右臂 →    双手举过头顶 ↑    下蹲 ↓",
             font=("微软雅黑", 11, "bold"), bg=paper, fg=ink).pack(anchor="w")
    tk.Label(controls, text="点击「校准」，倒计时后放下双臂保持站姿。左右移动可贴身屈肘，把单手举到同侧肩旁。",
             font=("微软雅黑", 10), bg=paper, fg=muted).pack(anchor="w")
    status_row = tk.Frame(controls, bg=paper)
    status_row.pack(fill="x", pady=(8, 0))
    status_row.columnconfigure(0, weight=1)
    status_label = tk.Label(status_row, text="摄像头未开启", fg="white", bg="#25465A",
                            font=("微软雅黑", 11, "bold"), padx=8, pady=3, justify="left")
    status_label.grid(row=0, column=0, sticky="ew")
    status_label.configure(anchor="w")
    status_label.bind("<Configure>", lambda event: status_label.configure(wraplength=max(1, event.width - 20)))
    action_label = tk.Label(status_row, text="最近动作：—", fg=muted, bg=paper,
                            font=("微软雅黑", 10))
    action_label.grid(row=0, column=1, sticky="w", padx=12)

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
            preview_photo = ImageTk.PhotoImage(Image.fromarray(rgb).resize(draw_size, Image.Resampling.BILINEAR))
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
        action_label.config(text="")
        status_label.config(text="准备校准 · 请就位，倒计时后保持不动")
        refresh_preview()

    def hide_preview():
        calibrate_button.config(state="disabled", text="校准")
        clear_preview()
        preview.grid_remove()
        play_area.columnconfigure(1, weight=0, uniform="")

    def result_text():
        return "平局！双方同时到达终点" if len(duel.winners) == 2 else f"{duel.winners[0]}号玩家获胜！"

    def process_duel_frame(value):
        nonlocal race_started, pending_result
        now, ready, directions, statuses = value
        if duel.phase == "finished":
            status_label.config(text=result_text())
            return
        previous = tuple(duel.players)
        duel.update(now, ready, directions, maze, end)
        if duel.phase in ("running", "finished") and any(directions):
            arrows = {"Up": "↑", "Down": "↓", "Left": "←", "Right": "→"}
            feedback = []
            for i, direction in enumerate(directions):
                if direction:
                    queue_motion(i, previous[i], duel.players[i], direction)
                    result = "撞墙" if previous[i] == duel.players[i] else "移动"
                    feedback.append(f"{i + 1}号 {arrows[direction]} {result}")
            action_label.config(text="　".join(feedback))
        steps_label.config(text=f"1号：{duel.steps[0]} 步　2号：{duel.steps[1]} 步")
        time_label.config(text=f"用时：{duel.elapsed_seconds(now)} 秒")
        if duel.phase == "waiting":
            prefix = "比赛暂停，等待双方就绪" if race_started else "等待双方就绪"
            message = prefix + "　" + "　".join(
                f"{n}号：{status}" for n, status in enumerate(statuses, 1))
        elif duel.phase == "countdown":
            message = f"双方就绪　{duel.countdown_remaining(now)} 秒后开赛"
        elif duel.phase == "running":
            race_started = True
            message = "竞速中　先到终点获胜"
        else:
            message = result_text()
        status_label.config(text=message)
        if duel.phase == "finished":
            pending_result = (
                "双人竞技结算",
                f"{current_level_name}\n{message}\n"
                f"1号玩家：{duel.steps[0]} 步　2号玩家：{duel.steps[1]} 步\n"
                f"用时：{duel.elapsed_seconds(now)} 秒",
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
                status_label.config(text=value or "摄像头已关闭")
                camera_button.config(text="重试摄像头" if value else "开启摄像头", state="normal")
                if reopen_camera:
                    open_camera()
                elif duel is not None:
                    if duel.phase == "finished":
                        if value:
                            action_label.config(text="摄像头已断开")
                        status_label.config(text=result_text())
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
                status_label.config(text=value)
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
        preview.grid()
        status_label.config(text="正在加载模型并打开摄像头…")
        action_label.config(text="" if duel is not None else "最近动作：—")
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
        status_label.config(text="正在关闭摄像头…")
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
            status_label.config(text="摄像头未开启")
            camera_button.config(text="开启摄像头", state="normal")

    def close_window():
        nonlocal camera_job
        clear_animation()
        stop_timer()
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

    random_tip_label = tk.Label(root, text="再次点击当前地图尺寸按钮，可重新生成同尺寸的随机地图。",
                                font=("微软雅黑", 10), fg=muted, bg=paper)

    # 图片保存在按钮上，避免 Tk 的图片引用在创建窗口后被回收。
    icon_dir = Path(__file__).resolve().parent / "assets"
    camera_icon = tk.PhotoImage(file=icon_dir / "camera.png")
    retry_icon = tk.PhotoImage(file=icon_dir / "rotate-ccw.png")
    button_frame = ttk.Frame(status_row)
    button_frame.grid(row=1, column=0, columnspan=2, sticky="e", pady=(4, 0))
    camera_button = ttk.Button(button_frame, text="开启摄像头", image=camera_icon,
                               compound="left", command=toggle_camera)
    camera_button.image = camera_icon
    camera_button.pack(side="left")
    calibrate_button = ttk.Button(button_frame, text="校准", state="disabled", command=start_calibration)
    calibrate_button.pack(side="left", padx=(6, 0))
    retry_button = ttk.Button(button_frame, text="重新挑战", image=retry_icon,
                              compound="left", command=restart_round)
    retry_button.image = retry_icon
    retry_button.pack(side="left", padx=6)
    ttk.Button(button_frame, text="退出游戏", command=close_window).pack(side="left")
    root.protocol("WM_DELETE_WINDOW", close_window)

    legend = tk.Frame(root, bg=paper)
    legend.pack(side="bottom", fill="x", padx=24, pady=(4, 1))
    duel_button = ttk.Button(legend, text="双人体感竞速", command=toggle_duel)
    duel_button.pack(side="right")
    player_legend = tk.Label(legend, text="●  玩家", fg="#1766B3", bg=paper, font=("微软雅黑", 10))
    player_legend.pack(side="left", padx=(0, 18))
    second_legend = tk.Label(legend, text="●  2号 · 预览右侧", fg="#A64612", bg=paper, font=("微软雅黑", 10))
    for label, color in (("起  起点", "#176747"),
                         ("⚑  终点", "#A33326")):
        tk.Label(legend, text=label, fg=color, bg=paper,
                 font=("微软雅黑", 10)).pack(side="left", padx=(0, 18))

    play_area = tk.Frame(root, bg=paper)
    play_area.pack(fill="both", expand=True, padx=24, pady=2)
    play_area.grid_propagate(False)
    play_area.rowconfigure(0, weight=1)
    play_area.columnconfigure(0, weight=1, uniform="panes")
    map_area = tk.Frame(play_area, bg="#E8EEF1")
    map_area.grid(row=0, column=0, sticky="nsew")
    preview = tk.Canvas(play_area, name="preview", width=1, height=1, bg="#18212b",
                        highlightthickness=0)
    preview.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
    frame_item = preview.create_image(0, 0, anchor="nw", tags="frame")
    overlay = Overlay(preview)
    preview.grid_remove()
    canvas = tk.Canvas(map_area, bg="white", highlightthickness=0)
    canvas.place(relx=0.5, rely=0.5, anchor="center")
    map_area.bind("<Configure>", redraw_maze)
    for direction in ("Up", "Down", "Left", "Right"):
        canvas.bind(f"<{direction}>", lambda event: move_character(event.keysym))

    show_options("preset")

    # 保持窗口运行，等待用户操作
    root.mainloop()

