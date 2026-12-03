"""校准按钮延时、追踪丢失与预览肩线回归。"""
import unittest
from unittest.mock import patch

from camera_input import CameraInput, PlayerTracker
from test_gestures import upper_pose


class ManualCalibrationTests(unittest.TestCase):
    def test_sampling_waits_for_button_and_two_seconds(self):
        camera = CameraInput()
        tracker = PlayerTracker(None, None)
        points = upper_pose()
        for i in range(20):
            self.assertEqual(tracker.update(points, i * .1)[2].stage, "waiting")
        with patch("camera_input.time.monotonic", return_value=2.0):
            tracker.reset(camera.request_calibration())
        self.assertEqual(camera.round_id, 1)
        for now in (2.0, 3.0, 3.999):
            self.assertEqual(tracker.update(points, now)[2].stage, "countdown")
            self.assertFalse(tracker.detector.samples)
        self.assertEqual(tracker.update(points, 4.0)[2].stage, "sampling")
        camera.round_id += 1
        self.assertIsNone(camera.calibration_deadline)

    def test_reference_matches_wide_preview_and_loss_requires_button(self):
        tracker = PlayerTracker(None, None)
        tracker.reset(2.0)
        points = upper_pose()
        for i in range(20):
            ready, _, display = tracker.update(points, 2.0 + i * .05, aspect=9/16)
        self.assertTrue(ready)
        self.assertAlmostEqual(display.shoulder_y, .3)
        for index in (11, 12, 13, 14):
            points[index].y += .04
        self.assertIn("偏低 4%", tracker.update(points, 3.0, aspect=9/16)[2].offset)
        self.assertEqual(tracker.update(None, 5.0)[2].stage, "lost")
        self.assertEqual(tracker.update(points, 5.1)[2].stage, "lost")
