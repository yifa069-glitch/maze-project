"""将单人、未镜像的 MediaPipe 姿态坐标转换为迷宫方向。"""

from time import monotonic


def visible(points, index):
    if points is None or index >= len(points):
        return False
    p = points[index]
    return p.visibility >= 0.5 and 0 <= p.x <= 1 and 0 <= p.y <= 1


class GestureDetector:
    def __init__(self):
        self.reset()

    def reset(self):
        self.mode = None
        self.baseline = None
        self.samples = []
        self.locked_action = None
        self.both_raised = False
        self.candidate = None
        self.candidate_since = 0.0
        self.last_seen = None
        self.status = "请正对摄像头，让双肩和双肘入镜"

    def _missing(self, now):
        # 遮挡期间停止发指令，短暂失点保留个人校准和已触发动作的锁。
        if self.last_seen is None or now - self.last_seen > 1.5:
            self.reset()
        else:
            self.status = "等待肩臂回到画面"
            self.candidate = None

        return None

    def _calibrate(self, values, scale, relaxed, now):
        if not relaxed:
            self.samples.clear()
            self.status = "校准中：请自然放下双臂"
            return
        if self.samples and any(abs(a - b) > 0.10 * scale for a, b in zip(values, self.samples[0][1])):
            self.samples.clear()
        self.samples.append((now, values))
        self.status = "校准中：请保持不动"
        if now - self.samples[0][0] >= 0.8 and len(self.samples) >= 4:
            self.baseline = tuple(sum(v) / len(v) for v in zip(*(row for _, row in self.samples)))
            self.samples.clear()
            self.status = "已就绪"

    def update(self, landmarks, now=None):
        """返回 Up、Down、Left、Right 或 None。双手举过头顶向上，半身下蹲使用双肩的同步下降。"""
        if now is None:
            now = monotonic()
        if not all(visible(landmarks, i) for i in (11, 12)):
            return self._missing(now)
        if self.last_seen is not None and now - self.last_seen > 1.5:
            self.reset()
        y = [p.y for p in landmarks]
        elbows = all(visible(landmarks, i) for i in (13, 14))
        legs = all(visible(landmarks, i) for i in (23, 24, 25, 26, 31, 32))
        torso = (y[23] + y[24] - y[11] - y[12]) / 2 if legs else 0
        full = legs and torso >= 0.06
        width = abs(landmarks[11].x - landmarks[12].x)
        if self.mode is None:
            self.mode = "full" if full else "upper"
        if self.mode == "upper" and width < 0.045:
            return self._missing(now)

        scale = self.baseline[2] if self.baseline else (torso if self.mode == "full" else width)
        if self.mode == "upper" and abs(width - scale) > 0.35 * scale:
            return self._missing(now)

        def arm_down(shoulder, elbow, wrist):
            return (visible(landmarks, elbow) and y[elbow] > y[shoulder] + 0.22 * scale
                    and (not visible(landmarks, wrist) or y[wrist] > y[shoulder] + 0.36 * scale))

        def side_pose(shoulder, elbow, wrist, outward):
            if width < .045 or not visible(landmarks, elbow):
                return False
            elbow_reach = outward * (landmarks[elbow].x - landmarks[shoulder].x)
            elbow_drop = y[elbow] - y[shoulder]
            if not visible(landmarks, wrist):
                # 腕出画时，只用明显侧抬的上臂判断，双臂垂下不会触发。
                return ((elbow_reach >= .48 * width and elbow_drop <= .24 * scale)
                        or (elbow_reach >= .24 * width and elbow_drop <= .12 * scale))
            wrist_reach = outward * (landmarks[wrist].x - landmarks[shoulder].x)
            wrist_drop = y[wrist] - y[shoulder]
            extended = (elbow_reach >= .28 * width and elbow_drop <= .43 * scale
                        and wrist_reach >= .55 * width and wrist_drop <= .58 * scale)
            # 两人并排站也可保持肘在身体旁，将前臂弯起、手举到同侧肩旁。
            bent = (-.40 * width <= wrist_reach <= .55 * width and wrist_drop <= .17 * scale
                    and elbow_drop - wrist_drop >= .22 * scale)
            return extended or bent

        outward = 1 if landmarks[12].x > landmarks[11].x else -1
        left_side = side_pose(11, 13, 15, -outward)
        right_side = side_pose(12, 14, 16, outward)
        left_down = not left_side and arm_down(11, 13, 15)
        right_down = not right_side and arm_down(12, 14, 16)
        if self.baseline is None:
            if not elbows or (self.mode == "full" and not full):
                return self._missing(now)
            values = (y[11], y[12], scale)
            standing = True
            if self.mode == "full":
                hip, knee = (y[23] + y[24]) / 2, (y[25] + y[26]) / 2
                standing = knee - hip > 0.55 * torso and min(y[31:33]) - hip > 1.25 * torso
                values += (hip, knee, y[31], y[32])
            self.last_seen = now
            self._calibrate(values, scale, left_down and right_down and standing, now)
            return None

        self.last_seen = now
        if self.status == "等待肩臂回到画面":
            self.status = "请回到校准时的姿势" if self.locked_action else "已就绪"
        left_drop = (y[11] - self.baseline[0]) / scale
        right_drop = (y[12] - self.baseline[1]) / scale
        together = abs(left_drop - right_drop) < 0.22
        centered = max(abs(left_drop), abs(right_drop)) < 0.15
        neutral_body = max(abs(left_drop), abs(right_drop)) < 0.10
        lowering = together and min(left_drop, right_drop) > 0.25
        if self.mode == "full" and full:
            hip, knee = (y[23] + y[24]) / 2, (y[25] + y[26]) / 2
            base_hip, base_knee, left_foot, right_foot = self.baseline[3:]
            hip_drop = (hip - base_hip) / scale
            lifts = ((left_foot - y[31]) / scale, (right_foot - y[32]) / scale)
            planted = max(abs(v) for v in lifts) < 0.15
            centered = planted and abs(hip_drop) < 0.18
            neutral_body = neutral_body and max(abs(v) for v in lifts) < 0.08 and abs(hip_drop) < 0.10
            lowering = planted and hip_drop > 0.28 and (base_knee - base_hip) - (knee - hip) > 0.13 * scale

        def arm_relaxed(shoulder, elbow, wrist):
            return (visible(landmarks, elbow) and y[elbow] > y[shoulder] + .16 * scale
                    and (not visible(landmarks, wrist) or y[wrist] > y[shoulder] + .07 * scale))

        left_relaxed = not left_side and arm_relaxed(11, 13, 15)
        right_relaxed = not right_side and arm_relaxed(12, 14, 16)
        neutral = neutral_body and left_down and right_down
        def released(action):
            if action == "Left":
                return neutral_body and left_down and right_relaxed
            if action == "Right":
                return neutral_body and right_down and left_relaxed
            return neutral

        if self.locked_action:
            if released(self.locked_action):
                self.locked_action = None
                self.status = "已就绪"
            return None

        left = (visible(landmarks, 13) and visible(landmarks, 15)
                and y[15] <= y[11] + .10 * scale and y[13] <= y[11] + .30 * scale)
        right = (visible(landmarks, 14) and visible(landmarks, 16)
                 and y[16] <= y[12] + .10 * scale and y[14] <= y[12] + .30 * scale)
        direction = None
        if (left or left_side) and (right or right_side):
            self.both_raised = True
            self.candidate = None
            # 模型没有头顶点。可见眼睛时用肩到眼睛的距离估计头顶；
            # 无脸时依据已经校准的躯干长度或肩宽，画面仍需容纳两只手腕。
            shoulder_y = (y[11] + y[12]) / 2
            head_top = shoulder_y - (.60 if self.mode == "full" else .70) * scale
            if visible(landmarks, 2) and visible(landmarks, 5):
                eye_y = (y[2] + y[5]) / 2
                if eye_y < shoulder_y - .18 * scale:
                    head_top = eye_y - .37 * (shoulder_y - eye_y)
            if left and right and max(y[15], y[16]) < head_top:
                direction = "Up"
        elif self.both_raised:
            if left_down and right_down:
                self.both_raised = False
            return None
        else:
            side = None
            stable_reach = not lowering and max(abs(left_drop), abs(right_drop)) < .32
            if (centered and left and right_down) or (stable_reach and left_side and right_relaxed):
                side = "Left"
            elif (centered and right and left_down) or (stable_reach and right_side and left_relaxed):
                side = "Right"
            if side:
                # 暂存第一次单臂峰值，给另一只手一个短暂的合并窗口。
                if self.candidate != side:
                    self.candidate, self.candidate_since = side, now
                elif now - self.candidate_since >= .08:
                    direction = side
            elif (self.candidate == "Left" and right_relaxed and visible(landmarks, 13)
                  and (visible(landmarks, 15) or left_down)
                  or self.candidate == "Right" and left_relaxed and visible(landmarks, 14)
                  and (visible(landmarks, 16) or right_down)):
                # 峰值可能只持续一帧。手正在放下时也结算，不要求再次抬起。
                direction = self.candidate
            elif lowering:
                if self.candidate != "Down":
                    self.candidate, self.candidate_since = "Down", now
                elif now - self.candidate_since >= .38:
                    direction = "Down"
            else:
                self.candidate = None

        if direction:
            self.candidate = None
            self.both_raised = False
            self.locked_action = None if released(direction) else direction
            self.status = "请回到校准时的姿势" if self.locked_action else "已就绪"
        return direction
