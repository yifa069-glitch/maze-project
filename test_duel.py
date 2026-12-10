"""用同一帧中的两组输入核对双人竞速规则。"""

import unittest
from unittest.mock import patch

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


class DuelDialogTests(unittest.TestCase):
    def test_each_round_shows_one_result_dialog(self):
        import ui

        try:
            root = ui.tk.Tk()
        except ui.tk.TclError as error:
            self.skipTest(f"无法创建 Tk 窗口：{error}")
        self.addCleanup(root.destroy)
        root.withdraw()
        camera = ui.CameraInput(duel=True)
        level = dict(name="测试关", maze=[[0, 0, 0]], start=(0, 0), end=(0, 2))
        with (patch.dict("sys.modules", {"sv_ttk": None}),
              patch.object(ui.tk, "Tk", return_value=root),
              patch.object(root, "mainloop"), patch.object(root, "after") as schedule,
              patch.object(ui, "monotonic", return_value=0.0) as clock,
              patch.object(ui, "load_level", return_value=level),
              patch.object(ui, "CameraInput", return_value=camera),
              patch.object(camera.thread, "start"),
              patch.object(ui.messagebox, "showinfo") as dialog):
            ui.create_window()
            buttons = {}
            widgets = [root]
            while widgets:
                widget = widgets.pop()
                widgets.extend(widget.winfo_children())
                if isinstance(widget, ui.ttk.Button):
                    buttons[widget.cget("text")] = widget
            buttons["双人体感竞速"].invoke()
            poll = schedule.call_args.args[1]

            def frame(now, p1=None, p2=None):
                value = now, (True, True), (p1, p2), ("就绪", "就绪")
                camera.messages.put((camera.round_id, "duel_frame", value))
                poll()

            for p2, outcome, steps in ((None, "1号玩家获胜", 0), ("Right", "平局", 2)):
                with self.subTest(outcome=outcome):
                    clock.return_value = 0.0
                    schedule.reset_mock()
                    frame(0)
                    frame(3, "Right", p2)
                    dialog.assert_not_called()
                    frame(5, "Right", p2)
                    frame(6, "Right", p2)
                    dialog.assert_not_called()
                    animations = [call.args[1] for call in schedule.call_args_list
                                  if call.args[1].__name__ == "animate"]
                    self.assertEqual(len(animations), 1)
                    clock.return_value = 1.0
                    animations[0]()
                    dialog.assert_called_once()
                    frame(7)
                    dialog.assert_called_once()
                    title, message = dialog.call_args.args
                    self.assertEqual(title, "双人竞技结算")
                    for detail in (outcome, "1号玩家：2 步", f"2号玩家：{steps} 步", "用时：2 秒"):
                        self.assertIn(detail, message)
                    buttons["重新挑战"].invoke()
                    dialog.reset_mock()


if __name__ == "__main__":
    unittest.main()
