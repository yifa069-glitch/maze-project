import tkinter as tk
import unittest

from player_motion import DIRECTIONS, PlayerMotion, Pose, STEP_SECONDS
from ui import draw_maze, draw_players


class PlayerMotionTests(unittest.TestCase):
    def test_move_eases_to_exact_cell_and_restores_shape(self):
        for direction, (dr, dc) in DIRECTIONS.items():
            with self.subTest(direction=direction):
                motion = PlayerMotion((1, 1))
                target = (1 + dr, 1 + dc)
                motion.add((1, 1), target, direction)
                middle = motion.advance(STEP_SECONDS / 2)
                distance = abs(middle.row - 1) + abs(middle.col - 1)
                self.assertTrue(0.5 < distance < 1)
                self.assertGreater(middle.stretch, 1)
                self.assertEqual(motion.advance(STEP_SECONDS / 2), Pose(*target, direction))
                self.assertFalse(motion.pending)

    def test_blocked_move_peaks_at_half_time_then_returns(self):
        for direction, (dr, dc) in DIRECTIONS.items():
            with self.subTest(direction=direction):
                motion = PlayerMotion((1, 1))
                motion.add((1, 1), (1, 1), direction)
                middle = motion.advance(STEP_SECONDS / 2)
                self.assertAlmostEqual(middle.row, 1 + dr * 0.15)
                self.assertAlmostEqual(middle.col, 1 + dc * 0.15)
                self.assertAlmostEqual(middle.stretch, 0.82)
                self.assertEqual(motion.advance(STEP_SECONDS / 2), Pose(1, 1, direction))

    def test_queued_turn_visits_corner_before_changing_axis(self):
        motion = PlayerMotion((0, 0))
        motion.add((0, 0), (0, 1), "Right")
        motion.add((0, 1), (1, 1), "Down")
        self.assertEqual(motion.advance(0.025).row, 0)
        corner = motion.advance(0.025)
        self.assertEqual((corner.row, corner.col), (0, 1))
        middle = motion.advance(0.025)
        self.assertEqual(middle.col, 1)
        self.assertGreater(middle.row, 0)
        self.assertEqual(motion.advance(1), Pose(1, 1, "Down"))

    def test_animation_keeps_board_items_and_both_player_labels(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"无法创建 Tk 窗口：{error}")
        self.addCleanup(root.destroy)
        root.withdraw()
        canvas = tk.Canvas(root)
        draw_maze(canvas, [[0, 0]], (0, 0), (0, 1), (0, 0), 40)
        board = set(canvas.find_all()) - set(canvas.find_withtag("player"))
        draw_players(canvas, [Pose(0, 0, "Right", 1.12), Pose(0, 0)], 40)
        self.assertEqual(board, set(canvas.find_all()) - set(canvas.find_withtag("player")))
        labels = [item for item in canvas.find_withtag("racer") if canvas.type(item) == "text"]
        self.assertEqual([canvas.itemcget(item, "text") for item in labels], ["1", "2"])
        self.assertLess(canvas.coords(labels[0])[0], canvas.coords(labels[1])[0])
