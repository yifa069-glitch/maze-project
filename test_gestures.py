"""用可重复的关节点序列检查体感输入，不依赖摄像头或模型。"""

import unittest
from types import SimpleNamespace

from gestures import GestureDetector


def pose(action="stand"):
    points = [SimpleNamespace(x=0.5, y=0.5, visibility=1.0) for _ in range(33)]
    for index, height in ((11, .30), (13, .44), (15, .57), (23, .50), (25, .70), (31, .92)):
        points[index].y = points[index + 1].y = height
    if action in ("left", "both"):
        points[13].y = points[15].y = .30
    if action in ("right", "both"):
        points[14].y = points[16].y = .30
    if action == "overhead":
        for i in (13, 14):
            points[i].y = .21
            points[i + 2].y = .05
    if action == "jump":
        for point in points:
            point.y -= .08
    if action == "squat":
        for index in (11, 12, 13, 14, 15, 16, 23, 24):
            points[index].y += .11
        points[25].y = points[26].y = .73
    if action == "tiptoe":
        points[23].y = points[24].y = .45
    if action == "partial":
        points[31].visibility = .2
    return points


class GestureTests(unittest.TestCase):
    def setUp(self):
        self.detector = GestureDetector()
        self.now = 0.0

    def frames(self, action, count=20):
        events = []
        for _ in range(count):
            self.now += .05
            event = self.detector.update(None if action == "absent" else pose(action), self.now)
            if event:
                events.append(event)
        return events

    def test_each_action_moves_once_and_rearms(self):
        self.assertEqual(self.frames("stand"), [])
        for action, direction in (("left", "Left"), ("right", "Right"), ("overhead", "Up"), ("squat", "Down")):
            for _ in range(2):
                self.assertEqual(self.frames(action), [direction])
                self.assertEqual(self.frames("stand"), [])

    def test_noise_and_squat_recovery(self):
        self.frames("stand")
        self.assertEqual(self.frames("both") + self.frames("tiptoe") + self.frames("jump"), [])
        self.assertEqual(self.frames("squat"), ["Down"])
        self.assertEqual(self.frames("tiptoe") + self.frames("stand"), [])

    def test_recalibrate_after_loss_or_round_reset(self):
        self.frames("stand")
        self.frames("partial", 2)
        self.assertEqual(self.frames("left"), ["Left"])
        self.frames("stand")
        for condition in ("absent", "reset"):
            if condition == "reset":
                self.detector.reset()
            else:
                self.frames(condition, 32)
            self.assertEqual(self.frames("left") + self.frames("stand"), [])
            self.assertEqual(self.frames("left"), ["Left"])


def upper_pose(action="stand"):
    points = pose()
    for i, p in enumerate(points):
        if i not in (11, 12, 13, 14, 15, 16):
            p.visibility = 0
            p.y = -0.3 if i < 11 else 1.3
    for i in (11, 13, 15):
        points[i].x, points[i + 1].x = .65, .35
    for i in (15, 16):
        points[i].visibility = 0
        points[i].y = 1.02
    if action in ("left", "right"):
        offset = int(action == "right")
        points[13 + offset].y = .31
        points[15 + offset].y = .23
        points[15 + offset].visibility = 1
    if action in ("both", "overhead"):
        for i in (13, 14):
            points[i].y = .21 if action == "overhead" else .30
            points[i + 2].y = .05 if action == "overhead" else .30
            points[i + 2].visibility = 1
    if action in ("jump", "squat", "one_shoulder", "jitter"):
        dy = {"jump": -.09, "squat": .11, "one_shoulder": .12, "jitter": .02}[action]
        for i in ((11, 13) if action == "one_shoulder" else (11, 12, 13, 14)):
            points[i].y += dy
    if action == "zoom":
        points[11].x, points[12].x = .75, .25
    return points


class UpperBodyTests(unittest.TestCase):
    def setUp(self):
        self.detector = GestureDetector()
        self.now = 0

    def frames(self, points, count=22):
        events = []
        for _ in range(count):
            self.now += .05
            direction = self.detector.update(points, self.now)
            if direction:
                events.append(direction)
        return events

    def test_no_head_hips_legs_or_resting_wrists_needed(self):
        self.assertEqual(self.frames(upper_pose()), [])
        self.assertEqual(self.detector.status, "已就绪")
        self.assertEqual(self.detector.mode, "upper")
        for action, direction in (("left", "Left"), ("right", "Right"), ("overhead", "Up"), ("squat", "Down")):
            for _ in range(2):
                self.assertEqual(self.frames(upper_pose(action)), [direction])
                self.assertEqual(self.frames(upper_pose()), [])

    def test_noise_crouch_recovery_and_distance_change(self):
        self.frames(upper_pose())
        for noisy in ("one_shoulder", "jitter"):
            self.assertEqual(self.frames(upper_pose(noisy)), [])
        self.assertEqual(self.frames(upper_pose("jump"), 1), [])
        self.frames(upper_pose())
        self.assertEqual(self.frames(upper_pose("squat")), ["Down"])
        self.assertEqual(self.frames(upper_pose("jitter")) + self.frames(upper_pose()), [])
        self.assertEqual(self.frames(upper_pose("zoom"), 1), [])
        self.assertIsNotNone(self.detector.baseline)
        self.frames(upper_pose("zoom"), 32)
        self.assertIsNone(self.detector.baseline)

    def test_disappearance_and_lower_body_reappearance(self):
        self.frames(upper_pose())
        visible_legs = upper_pose()
        visible_legs[23:] = pose()[23:]
        self.assertEqual(self.frames(visible_legs), [])
        self.assertEqual(self.detector.mode, "upper")
        missing = upper_pose()
        missing[11].visibility = 0
        self.assertEqual(self.frames(missing, 1), [])
        self.assertIsNotNone(self.detector.baseline)
        self.frames(missing, 32)
        self.assertIsNone(self.detector.baseline)
        self.assertEqual(self.frames(upper_pose("left")), [])
        self.assertIsNone(self.detector.baseline)
        self.frames(upper_pose())
        self.assertEqual(self.frames(upper_pose("left")), ["Left"])


class QuickArmsTests(unittest.TestCase):
    def run_sequence(self, make_pose, actions, dt):
        detector = GestureDetector()
        events = []
        for i, action in enumerate(["stand"] * 30 + actions):
            move = detector.update(make_pose(action), dt * i)
            if move:
                events.append(move)
        return events

    def test_single_peak_frames_including_release_and_repeat(self):
        for make in (pose, upper_pose):
            for dt in (.033, .075, .13):
                for action, direction in (("overhead", "Up"), ("left", "Left"), ("right", "Right")):
                    with self.subTest(make=make, dt=dt, action=action):
                        self.assertEqual(self.run_sequence(make,[action,"stand",action,"stand"],dt),
                                         [direction,direction])

    def test_staggered_hands_and_incomplete_raise(self):
        for make in (pose, upper_pose):
            moves = ["left", "both", "overhead", "overhead", "right", "stand"]
            self.assertEqual(self.run_sequence(make, moves, .075), ["Up"])
            moves = ["right", "both", "both", "left", "stand", "jump", "stand"]
            self.assertEqual(self.run_sequence(make, moves, .075), [])

    def test_visible_eyes_raise_threshold_and_missing_wrist(self):
        d = GestureDetector()
        for i in range(25):
            d.update(pose(), i * .05)
        h = pose("overhead")
        h[2].y = h[5].y = .15
        h[15].y = h[16].y = .125  # 到额头，未越过估算的头顶。
        self.assertIsNone(d.update(h, 1.3))
        h[15].y = h[16].y = .03
        h[16].visibility = 0
        self.assertIsNone(d.update(h, 1.35))
        h[16].visibility = 1
        self.assertEqual(d.update(h, 1.4), "Up")

    def test_short_loss_keeps_lock(self):
        d = GestureDetector()
        for i in range(12):
            d.update(upper_pose(), .1*i)
        base = d.baseline
        self.assertEqual(d.update(upper_pose("overhead"), 1.25), "Up")
        self.assertIsNone(d.update(None, 1.45))
        self.assertIsNone(d.update(upper_pose("overhead"), 1.6))
        self.assertIs(d.baseline,base)


class SideArmReachTests(unittest.TestCase):
    def detect(self, actions, full=False, side="Right"):
        detector = GestureDetector()
        events = []
        for i, action in enumerate(["stand"] * 22 + actions):
            p = pose() if full else upper_pose()
            p[11].x, p[12].x = .62, .38
            if action != "stand":
                # 左手稍弯，右腕比肩低，模拟镜头中常见的斜向平举。
                p[13].y, p[15].y, p[15].visibility = .37, .35, 1
            if action in ("reach", "edge", "low", "folded"):
                p[14].x, p[14].y = .25, .35
                p[16].x, p[16].y, p[16].visibility = .12, .40, 1
                if action == "edge":
                    p[14].y, p[16].visibility = .33, 0
                elif action == "low":
                    p[14].y, p[16].y = .49, .67
                elif action == "folded":
                    p[16].x = .45
            if action in ("compact", "two_compact", "opposite_shoulder"):
                p[14].x, p[14].y = .37, .47
                p[16].x, p[16].y, p[16].visibility = .38, .31, 1
                if action == "two_compact":
                    p[13].x, p[13].y, p[15].x, p[15].y = .63, .47, .62, .31
                elif action == "opposite_shoulder":
                    p[16].x = .62
            if action in ("clipped", "hanging"):
                p[14].x, p[14].y = .29, .32 if action == "clipped" else .49
                p[16].visibility = 0
            if side == "Left":
                for a, b in ((11, 12), (13, 14), (15, 16)):
                    p[a], p[b] = p[b], p[a]
                    p[a].x, p[b].x = 1 - p[a].x, 1 - p[b].x
            move = detector.update(p, i * .05)
            if move:
                events.append(move)
        return events

    def test_sloped_arm_flick_hold_and_rearm(self):
        for full in (True, False):
            for side in ("Left", "Right"):
                with self.subTest(full=full, side=side):
                    self.assertEqual(self.detect(["reach", "rest"] + ["reach"] * 20 + ["rest"], full, side),
                                     [side, side])
                    self.assertEqual(self.detect(["edge"] * 18 + ["rest"], full, side), [side])

    def test_low_or_folded_arm_does_not_move(self):
        for full in (True, False):
            for side in ("Left", "Right"):
                self.assertEqual(self.detect(["low"] * 12 + ["folded"] * 12 + ["rest"], full, side), [])

    def test_compact_arms_and_clipped_wrist(self):
        for full in (True, False):
            for side in ("Left", "Right"):
                with self.subTest(full=full, side=side):
                    flick = ["compact", "rest"]
                    hold = ["compact"] * 15 + ["rest"]
                    self.assertEqual(self.detect(flick + hold + ["clipped", "rest"], full, side),
                                     [side, side, side])
                    self.assertEqual(self.detect(["two_compact"] * 15 + ["stand"], full, side), [])
                    self.assertEqual(self.detect(["opposite_shoulder"] * 15 + ["hanging"] * 15,
                                                 full, side), [])


if __name__ == "__main__":
    unittest.main()
