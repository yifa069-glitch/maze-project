"""用 RTMPose-t 的 COCO 上肢关节点补充无头取景。输入为未镜像 RGB。"""
from pathlib import Path
from types import SimpleNamespace
import os

import cv2
import numpy as np


class UpperBodyPose:
    def __init__(self, path, *, front_facing=False):
        # 各玩家有独立会话，限制单路线程数，避免双人时两套模型争抢全部 CPU。
        try:
            import onnxruntime as ort
        except (ImportError, OSError):
            ort = None
        self.session = None
        if ort is not None:
            options = ort.SessionOptions()
            options.intra_op_num_threads = min(4, max(1, (os.cpu_count() or 2) // 2))
            options.add_session_config_entry("session.intra_op.allow_spinning", "0")
            self.session = ort.InferenceSession(str(path), sess_options=options, providers=["CPUExecutionProvider"])
            self.input_name = self.session.get_inputs()[0].name
        self.mirror_first = False
        self.corrected_view = None
        self.corrected_pose = None
        self.corrected_shape = None
        self.front_facing = front_facing
        if self.session is None:
            data = np.frombuffer(Path(path).read_bytes(), np.uint8)
            self.net = cv2.dnn.readNetFromONNX(data)
            self.outputs = self.net.getUnconnectedOutLayersNames()
        mean = np.array([123.675, 116.28, 103.53], np.float32)
        std = np.array([58.395, 57.12, 57.375], np.float32)
        # 输入为8位RGB，三个通道各自只有256个归一化值。
        levels = np.arange(256, dtype=np.float32).reshape(256, 1, 1)
        self.normalization = (levels - mean) / std

    def _infer(self, rgb):
        height, width = rgb.shape[:2]
        # 保留原图比例，为裁出画面的头部和腿部留空。模型只看到输入中的真实像素。
        scale = min(192 * .94 / width, 256 * .60 / height)
        left, top = (192 - width * scale) / 2, 256 * .09
        transform = np.float32([[scale, 0, left], [0, scale, top]])
        view = cv2.warpAffine(rgb, transform, (192, 256), borderValue=(124, 116, 104))
        tensor = cv2.dnn.blobFromImage(cv2.LUT(view, self.normalization))
        if self.session is not None:
            sim_x, sim_y = self.session.run(None, {self.input_name: tensor})
        else:
            self.net.setInput(tensor)
            sim_x, sim_y = self.net.forward(self.outputs)
        # COCO 第5至10项依次是左右肩、左右肘、左右腕。SimCC 每像素分两格。
        x, y = sim_x[0, 5:11], sim_y[0, 5:11]
        return np.column_stack(((.5 * x.argmax(1) - left) / (scale * width),
                                (.5 * y.argmax(1) - top) / (scale * height),
                                np.minimum(x.max(1), y.max(1))))

    @staticmethod
    def _credible(pts):
        span = pts[0, 0] - pts[1, 0]
        core = pts[:4]
        # 玩家面向镜头，左右肩分开。经验阈值使用 SimCC 峰值，不能当作概率。
        return (span >= .08 and abs(pts[0, 1] - pts[1, 1]) < .45 * span
                and np.linalg.norm(pts[2, :2] - pts[3, :2]) > .20 * span
                and np.min(pts[:2, 2]) >= .25 and np.min(core[:, 2]) >= .24
                and np.mean(core[:, 2]) >= .36
                and np.all((core[:, :2] >= 0) & (core[:, :2] <= 1)))

    def detect(self, rgb):
        """无可信的上半身返回 None；否则提供与原检测器相同索引的 33 个点。"""
        # 遮挡时可从镜像分开左右手臂。下一帧优先沿用上次可信的方向。
        def infer_view(mirrored):
            if not mirrored:
                return self._infer(rgb)
            pts = self._infer(cv2.flip(rgb, 1))[[1, 0, 3, 2, 5, 4]]
            pts[:, 0] = 1 - pts[:, 0]
            return pts

        # 上帧需要整体对调标签时，只在同一画幅、姿态连续且仍可信时复用该视图。
        # 手臂快速改变或换人时回到完整检查，前一位的方向不会影响新姿态。
        tested_view = self.corrected_view if self.corrected_shape == rgb.shape else None
        tested = infer_view(tested_view) if tested_view is not None else None
        pts = None
        if tested is not None:
            candidate = tested[[1, 0, 3, 2, 5, 4]]
            span = self.corrected_pose[0, 0] - self.corrected_pose[1, 0]
            if (self._credible(candidate)
                    and np.max(abs(candidate[:, :2] - self.corrected_pose[:, :2])) < .25 * span):
                pts = candidate
                self.corrected_pose = candidate

        if pts is None:
            reversed_labels = None
            self.corrected_view = self.corrected_pose = None
            for mirrored in (self.mirror_first, not self.mirror_first):
                pts = tested if tested_view == mirrored else infer_view(mirrored)
                if self._credible(pts):
                    self.mirror_first = mirrored
                    break
                if self.front_facing and reversed_labels is None and pts[0, 0] < pts[1, 0]:
                    corrected = pts[[1, 0, 3, 2, 5, 4]]
                    if self._credible(corrected):
                        reversed_labels = (mirrored, corrected)
                if np.max(pts[:4, 2]) < .35 and reversed_labels is None:
                    return None
            else:
                if reversed_labels is None:
                    return None
                self.corrected_view, self.corrected_pose = reversed_labels
                self.corrected_shape = rgb.shape
                pts = self.corrected_pose
        points = [SimpleNamespace(x=0., y=0., visibility=0.) for _ in range(33)]
        for index, (x, y, score) in enumerate(pts, 11):
            if (index <= 14 or score >= .29) and 0 <= x <= 1 and 0 <= y <= 1:
                points[index] = SimpleNamespace(x=float(x), y=float(y), visibility=1.)
        return points
