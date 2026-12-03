"""在后台读取摄像头，通过消息队列把识别结果交给 Tk 主线程。"""

from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from queue import SimpleQueue
from threading import Event, Thread
from types import SimpleNamespace
from math import hypot
import time

from gestures import GestureDetector, visible


ACTION_NAMES = {"Left": "抬左臂 ←", "Right": "抬右臂 →", "Up": "双手过头 ↑", "Down": "下蹲 ↓"}
BODY_EDGES = (
    (11, 12), (11, 13), (13, 15), (12, 14), (14, 16),
    (11, 23), (12, 24), (23, 24), (23, 25), (25, 27),
    (24, 26), (26, 28), (27, 29), (29, 31), (27, 31),
    (28, 30), (30, 32), (28, 32),
)
BODY_JOINTS = sorted({index for edge in BODY_EDGES for index in edge})


def mirrored_pose(rgb, landmarks):
    """镜像仅用于显示，检测器始终接收原画面的坐标。"""
    import cv2

    preview = cv2.flip(rgb, 1)
    draw_pose(preview, landmarks, (48, 235, 177))
    return preview


def draw_pose(preview, landmarks, color):
    import cv2

    if not landmarks:
        return
    height, width = preview.shape[:2]
    visible = {}
    for index in BODY_JOINTS:
        point = landmarks[index]
        if point.visibility >= 0.5 and 0 <= point.x <= 1 and 0 <= point.y <= 1:
            visible[index] = (width - 1 - round(point.x * (width - 1)),
                              round(point.y * (height - 1)))
    for start, end in BODY_EDGES:
        if start in visible and end in visible:
            cv2.line(preview, visible[start], visible[end], color, 3, cv2.LINE_AA)
    for xy in visible.values():
        cv2.circle(preview, xy, 5, (28, 42, 52), -1, cv2.LINE_AA)
        cv2.circle(preview, xy, 3, (255, 219, 85), -1, cv2.LINE_AA)


@dataclass(frozen=True)
class PlayerDisplay:
    stage: str
    status: str
    parameters: str = ""
    offset: str = ""
    shoulder_y: float | None = None


class PlayerTracker:
    """每个取景区独立跟踪姿态、校准并锁定已触发的动作。"""
    def __init__(self, pose, get_upper_model):
        self.pose = pose
        self.get_upper_model = get_upper_model
        self.detector = GestureDetector()
        self.reset()

    def reset(self, deadline=None):
        self.detector.reset()
        self.source = None
        self.wide_reference = None
        self.last_good = float("-inf")
        self.action_until = 0
        self.action_caption = ""
        self.deadline = deadline
        self.was_calibrated = False

    def _mediapipe(self, rgb, last_ms):
        import mediapipe as mp

        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self.pose.detect_for_video(image, last_ms)
        return result.pose_landmarks[0] if result.pose_landmarks else None

    def locate(self, rgb, last_ms, now):
        # 一次漏检不应切模型；两种模型的坐标基准不同，真正切换时再重校。
        recent = now - self.last_good <= 1.5
        if self.source == "upper":
            points = self.get_upper_model().detect(rgb)
            next_source = "upper"
            if points is None and not recent:
                points = self._mediapipe(rgb, last_ms)
                next_source = "mediapipe"
        else:
            points = self._mediapipe(rgb, last_ms)
            next_source = "mediapipe"
            good_arms = all(visible(points, i) for i in (11, 12, 13, 14))
            upright = (good_arms and visible(points, 0)
                       and points[0].y < min(points[11].y, points[12].y))
            stable = self.source == "mediapipe" and self.detector.baseline is not None and recent
            if not upright and not stable:
                upper_points = self.get_upper_model().detect(rgb)
                if upper_points is not None:
                    points, next_source = upper_points, "upper"
        if all(visible(points, i) for i in (11, 12, 13, 14)):
            if next_source != self.source:
                self.detector.reset()
                self.source = next_source
                self.action_until = 0
            self.last_good = now

        if next_source != self.source:
            points = None

        return points

    def update(self, points, now, aspect=.75):
        if self.deadline is None:
            return False, None, PlayerDisplay("waiting", "请点击校准")
        if now < self.deadline:
            return False, None, PlayerDisplay("countdown", "准备校准，放下双臂")
        if self.was_calibrated and self.detector.baseline is None:
            return False, None, PlayerDisplay("lost", "已失去追踪，请重新校准")
        if self.detector.baseline is None and not all(visible(points, i) for i in (11, 12, 13, 14)):
            # 校准需连续采样，离开再回来不能沿用之前的一段。
            self.detector.samples.clear()
        gesture_points = points
        if points and aspect != .75:
            # 识别器按 4:3 画面标定肩宽和纵向阈值。在宽幅画面中统一量纲。
            gesture_points = [SimpleNamespace(x=p.x, y=.5 + (p.y-.5)*aspect/.75,
                                              visibility=p.visibility) for p in points]
        direction = self.detector.update(gesture_points, now)
        base = self.detector.baseline
        if base is None:
            if self.was_calibrated:
                self.detector.reset()
                return False, None, PlayerDisplay("lost", "已失去追踪，请重新校准")
            instruction = self.detector.status.removeprefix("校准中：")
            return False, None, PlayerDisplay("sampling", "校准中：" + instruction)
        self.was_calibrated = True
        if direction:
            self.action_caption = ACTION_NAMES[direction]
            self.action_until = now + 0.85
        caption = self.action_caption if now < self.action_until else self.detector.status
        # 从识别器使用的宽高比还原到玩家实际看到的画幅，以画高/画宽为单位。
        shoulder_y = .5 + ((base[0] + base[1]) / 2 - .5) * .75 / aspect
        scale = (f"肩宽 {base[2]:.0%}宽" if self.detector.mode == "upper"
                 else f"躯干 {base[2] * .75 / aspect:.0%}高")
        parameters = f"肩线 {shoulder_y:.0%}高 · {scale}"
        if not all(visible(points, i) for i in (11, 12)) or self.detector.status == "等待肩臂回到画面":
            return True, None, PlayerDisplay("lost", "请回到校准位置", parameters, shoulder_y=shoulder_y)
        delta = (points[11].y + points[12].y) / 2 - shoulder_y
        if abs(delta) < .01:
            offset = "肩位与基准齐平"
        else:
            offset = f"肩位偏{'低' if delta > 0 else '高'} {abs(delta):.0%}画高"
        return True, direction, PlayerDisplay("ready", caption, parameters, offset, shoulder_y)


def duel_points(rgb, slot, model, tracker=None):
    """优先近看本人的肩肘腕；靠中线的手接近边缘或丢点时，读取另一侧的上下文。"""
    width = rgb.shape[1]
    mid = width // 2
    extra_width = width // 5
    regions = (0, extra_width)
    thumbnail = None
    if tracker is not None:
        import cv2
        side = rgb[:, mid:] if slot == 0 else rgb[:, :mid]
        thumbnail = cv2.resize(side, (48, 36), interpolation=cv2.INTER_AREA)
        # 宽框上一轮成功且玩家未明显移动时，直接推理当前宽框。
        # 姿势改变立即回到窄框优先，以保留肩旁屈臂时的细节。
        if (tracker.wide_reference is not None
                and cv2.norm(tracker.wide_reference, thumbnail, cv2.NORM_INF) < 15):
            regions = (extra_width, 0)
        else:
            tracker.wide_reference = None
    narrow = None
    for extra in regions:
        left, right = (mid - extra, width) if slot == 0 else (0, mid + extra)
        points = model.detect(rgb[:, left:right])
        if not points:
            continue
        center = left + (points[11].x + points[12].x) * (right-left) / 2
        if (center >= mid) != (slot == 0):
            continue
        near_edge = any(not visible(points, i) or
                        (points[i].x if slot == 0 else 1-points[i].x) < .16 for i in (15, 16))
        for i in (11, 12, 13, 14, 15, 16):
            point = points[i]
            if not visible(points, i):
                continue
            x = point.x * (right-left)
            # 裁剪边缘的手腕坐标不可靠，动作识别可改用可见的肘部。
            if i >= 15 and min(x, right-left-x) < 3:
                point.visibility = 0.
            point.x = (left+x) / width
        if not extra and near_edge:
            narrow = points
            continue
        if tracker is not None:
            if not extra:
                tracker.wide_reference = None
            elif tracker.wide_reference is None:
                tracker.wide_reference = thumbnail
        return points
    if tracker is not None:
        tracker.wide_reference = None
    return narrow


def separate_players(pair, aspect):
    """同一双肩不能报到两次；两组估计若争用同一关节点，仅保留归属明确的一方。"""
    a, b = pair
    if a is None or b is None:
        return pair
    centers = [(p[11].x + p[12].x) / 2 for p in pair]
    spans = [abs(p[11].x - p[12].x) for p in pair]
    if centers[0] - centers[1] < .65 * min(spans):
        # 同一人在中线附近时，两次估计可能落在中线两侧。
        return (a, None) if centers[0] - .5 >= .5 - centers[1] else (None, b)

    def distance(p, q):
        return hypot(p.x-q.x, (p.y-q.y)*aspect)
    for joints in ((13, 14), (15, 16)):
        for i in joints:
            for j in joints:
                if not (visible(a, i) and visible(b, j)):
                    continue
                if distance(a[i], b[j]) > .13 * min(spans):
                    continue
                # 比较同侧上游关节到这个点的距离，用肩宽归一化。
                da = distance(a[i], a[i-2]) / spans[0]
                db = distance(b[j], b[j-2]) / spans[1]
                if da >= db-.15:
                    a[i].visibility = 0.
                if db >= da-.15:
                    b[j].visibility = 0.
    return pair


class CameraInput:
    def __init__(self, duel=False):
        self.duel = duel
        self.messages = SimpleQueue()
        self.latest_preview = None
        self._control = (0, None)
        self.stop = Event()
        self.thread = Thread(target=self._run, daemon=True)

    @property
    def round_id(self):
        return self._control[0]

    @round_id.setter
    def round_id(self, value):
        self._control = (value, None)

    @property
    def calibration_deadline(self):
        return self._control[1]

    def request_calibration(self):
        deadline = time.monotonic() + 2.0
        # 主线程一次性发布截止时间和轮次；推理中途重校的旧消息会被 UI 丢弃。
        self._control = (self.round_id + 1, deadline)
        return deadline

    def _run(self):
        camera = None
        error = None
        try:
            import cv2
            from upper_body_pose import UpperBodyPose

            models = Path(__file__).parent / "models"
            with ExitStack() as resources:
                pose = None
                if not self.duel:
                    import mediapipe as mp
                    options = mp.tasks.vision.PoseLandmarkerOptions(
                        base_options=mp.tasks.BaseOptions(model_asset_buffer=(models / "pose_landmarker_lite.task").read_bytes()),
                        running_mode=mp.tasks.vision.RunningMode.VIDEO, num_poses=1)
                    pose = resources.enter_context(mp.tasks.vision.PoseLandmarker.create_from_options(options))
                trackers = []
                for _ in range(2 if self.duel else 1):
                    # 两位玩家并行执行同一模型，各自持有推理会话和校准状态。
                    get_upper_model = lru_cache(maxsize=1)(
                        lambda: UpperBodyPose(models / "upper_pose.onnx", front_facing=self.duel))
                    trackers.append(PlayerTracker(pose, get_upper_model))
                if self.duel:
                    pool = resources.enter_context(ThreadPoolExecutor(max_workers=1))
                if self.stop.is_set():
                    return
                camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
                if not camera.isOpened():
                    raise RuntimeError("无法打开摄像头，请检查相机权限或关闭占用相机的应用。")
                camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280 if self.duel else 640)
                camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720 if self.duel else 480)
                if self.duel:
                    # 此 USB 摄像头在 720p 的 YUY2 模式最多 8 帧/秒。
                    # DirectShow 重新配置帧率时会重选格式，因此最后指定 MJPG。
                    camera.set(cv2.CAP_PROP_FPS, 30)
                    camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
                retry_standard_size = self.duel
                previous_round = None
                previous_status = None
                last_ms = -1
                while not self.stop.is_set():
                    round_id, deadline = self._control
                    if previous_round != round_id:
                        for tracker in trackers:
                            tracker.reset(deadline)
                        previous_round = round_id
                        previous_status = None
                    # 给本帧标记取帧开始时间，跨过截止时刻的旧帧仍属于准备阶段。
                    now = time.monotonic()
                    ok, frame = camera.read()
                    if (not ok or frame is None) and retry_standard_size:
                        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                        ok, frame = camera.read()
                    retry_standard_size = False
                    if not ok or frame is None:
                        raise RuntimeError("摄像头没有返回画面，请检查连接并重试。")
                    if self.duel and frame.shape[1] > 800:
                        # 等比缩小整帧以减少计算；保留宽幅模式的全部视野。
                        scale = 800 / frame.shape[1]
                        frame = cv2.resize(frame, (800, max(1, round(frame.shape[0]*scale))), interpolation=cv2.INTER_AREA)
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    last_ms = max(last_ms + 1, int(now * 1000))
                    if self.duel:
                        first = pool.submit(duel_points, rgb, 0, trackers[0].get_upper_model(), trackers[0])
                        second = duel_points(rgb, 1, trackers[1].get_upper_model(), trackers[1])
                        points = separate_players((first.result(), second), rgb.shape[0] / rgb.shape[1])
                        results = [t.update(p, now, rgb.shape[0] / rgb.shape[1]) for t, p in zip(trackers, points)]
                        ready, directions, players = zip(*results)
                        statuses = tuple(player.status for player in players)
                        self.messages.put((round_id, "duel_frame", (now, ready, directions, statuses)))
                        preview = cv2.flip(rgb, 1)
                        divider = rgb.shape[1] // 2
                        for player, color in zip(points, ((48, 235, 177), (255, 173, 74))):
                            draw_pose(preview, player, color)
                        for i, offset in enumerate((0, divider)):
                            xy = (offset + 10, rgb.shape[0] - 12)
                            for color, thickness in (((20, 20, 20), 5), ((255, 255, 255), 2)):
                                cv2.putText(preview, f"P{i + 1}", xy, cv2.FONT_HERSHEY_SIMPLEX,
                                            1, color, thickness, cv2.LINE_AA)
                    else:
                        points = trackers[0].locate(rgb, last_ms, now)
                        _, direction, player = trackers[0].update(points, now)
                        preview = mirrored_pose(rgb, points)
                        players = (player,)
                        status = player.status
                        if status != previous_status:
                            self.messages.put((round_id, "status", status))
                            previous_status = status
                        if direction:
                            self.messages.put((round_id, "move", direction))
                    self.latest_preview = (round_id, preview, players)
        except ImportError as exc:
            error = f"识别组件加载失败，请用项目启动脚本运行。{exc}"
        except FileNotFoundError:
            error = "找不到项目姿态模型，请检查 models 文件夹。"
        except Exception as exc:
            error = f"摄像头识别已停止：{exc}"
        finally:
            self.latest_preview = None
            if camera is not None:
                camera.release()
            self.messages.put((None, "closed", error))
