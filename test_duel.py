"""用同一帧中的两组输入核对双人竞速规则。"""

import unittest

from game import DuelRound


class DuelTests(unittest.TestCase):
    def setUp(self):
        self.maze = [[0, 0, 0], [0, 1, 0]]
        self.game = DuelRound((0, 0))

    def frame(self, now, p1=None, p2=None, ready=(True, True)):
        self.game.update(now, ready, (p1, p2), self.maze, (0, 2))

    def test_both_must_be_ready_for_three_continuous_seconds(self):
        self.frame(0, "Right", ready=(True, False))
        self.assertEqual(self.game.phase, "waiting")
        self.frame(1)
        self.assertEqual(self.game.countdown_remaining(1), 3)
        self.frame(3, "Right", ready=(False, True))
        self.frame(9)
        self.frame(11.9, "Right", "Right")
        self.assertEqual(self.game.countdown_remaining(11.9), 1)
        self.assertEqual(self.game.steps, [0, 0])
        self.frame(12, "Right", "Down")
        self.assertEqual(self.game.phase, "running")
        self.assertEqual(self.game.players, [(0, 1), (1, 0)])

    def test_pause_resume_independent_moves_and_single_winner(self):
        self.frame(0)
        self.frame(3, "Right", "Down")
        self.frame(4, "Down", "Right")  # 双方撞到同一堵墙
        self.frame(5.8, "Right", "Up", (True, False))
        self.assertEqual(self.game.steps, [1, 1])
        self.assertEqual(self.game.elapsed_seconds(20), 2)
        self.frame(20)
        self.assertEqual(self.game.elapsed_seconds(22), 2)
        self.frame(24.4, "Right", "Up")
        self.assertEqual(self.game.elapsed_seconds(100), 4)
        self.assertEqual(self.game.winners, (1,))
        self.assertEqual(self.game.players, [(0, 2), (0, 0)])
        self.frame(101, "Left", "Right", (False, False))
        self.assertEqual(self.game.phase, "finished")
        self.assertEqual(self.game.steps, [2, 2])

    def test_shared_cells_and_same_frame_tie(self):
        self.frame(0)
        self.frame(3, "Left", "Left")  # 越界
        self.frame(4, "Right", "Right")
        self.assertEqual(self.game.players, [(0, 1), (0, 1)])
        self.frame(5, "Right", "Right")
        self.assertEqual(self.game.winners, (1, 2))
        self.frame(6, "Left", "Left")
        self.assertEqual(self.game.steps, [2, 2])
        self.assertEqual(self.game.elapsed_seconds(10), 2)

    def test_players_can_pass_each_other(self):
        self.frame(0)
        self.frame(3, "Right")
        self.frame(4, "Left", "Right")
        self.assertEqual(self.game.players, [(0, 0), (0, 1)])
        self.frame(5, None, "Right")
        self.assertEqual(self.game.winners, (2,))


if __name__ == "__main__":
    unittest.main()
