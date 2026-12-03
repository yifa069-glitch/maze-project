"""双人站位、跨中线腕点和重复归属；不使用摄像头或模型文件。"""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import numpy as np

from camera_input import duel_points, separate_players


def skeleton(center, span=.18):
    points = [SimpleNamespace(x=0., y=0., visibility=0.) for _ in range(33)]
    for i in range(11, 17):
        points[i] = SimpleNamespace(x=center + (span / 2 if i % 2 else -span / 2),
                                    y=.3 + .12 * ((i-11)//2), visibility=1.)
    return points


class DuelCameraTests(unittest.TestCase):
    def test_wide_view_is_reused_until_the_player_moves(self):
        image = np.zeros((96, 200, 3), dtype=np.uint8)
        tracker = SimpleNamespace(wide_reference=None)
        model = Mock()
        narrow = skeleton(.45)
        narrow[16].x = .02
        model.detect.side_effect = [narrow, skeleton(.6), skeleton(.61), skeleton(.48)]
        first = duel_points(image, 0, model, tracker)
        second = duel_points(image, 0, model, tracker)
        self.assertNotEqual(first[11].x, second[11].x)  # 复用取景范围，第二帧仍需实际推理。
        image[25:55, 120:155] = 255
        duel_points(image, 0, model, tracker)
        widths = [call.args[0].shape[1] for call in model.detect.call_args_list]
        self.assertEqual(widths, [100, 140, 140, 100])

    def test_wrist_past_middle_stays_with_its_shoulders(self):
        rgb = np.zeros((48, 100, 3), dtype=np.uint8)
        narrow = skeleton(.45)
        narrow[16].x = .02  # 原画面右侧玩家的腕已到半区内缘
        wide = skeleton(.6)
        wide[16].x = .20
        model = Mock()
        model.detect.side_effect = [narrow, wide]
        points = duel_points(rgb, 0, model)
        self.assertEqual([args.args[0].shape[1] for args in model.detect.call_args_list], [50, 70])
        self.assertLess(points[16].x, .5)
        self.assertGreater((points[11].x + points[12].x)/2, .5)

    def test_other_lanes_torso_and_duplicate_are_not_two_players(self):
        model = Mock()
        model.detect.side_effect = [None, skeleton(.1)]
        self.assertIsNone(duel_points(np.zeros((48, 100, 3)), 0, model))
        pair = separate_players((skeleton(.52), skeleton(.49)), .75)
        self.assertEqual(sum(p is not None for p in pair), 1)

    def test_shared_wrist_goes_to_nearby_elbow(self):
        a, b = skeleton(.72), skeleton(.28)
        a[14].x, b[13].x = .62, .38
        a[16].x = b[15].x = .57
        separate_players((a, b), .75)
        self.assertEqual(a[16].visibility, 1.)
        self.assertEqual(b[15].visibility, 0.)


if __name__ == '__main__':
    unittest.main()
