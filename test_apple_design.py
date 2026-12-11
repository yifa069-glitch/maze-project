"""验证 Apple 设计 Token、物理弹簧动效、叠层绘制与样式注册幂等性。"""

import tkinter as tk
import unittest

from apple_motion import (
    APPLE_CSS_TIMING,
    APPLE_SPRING_PRESETS,
    ColorTween,
    Spring1D,
    Spring2D,
    cubic_bezier,
    ease_nav,
    ease_overshoot_swatch,
    spring_metrics,
)
from apple_theme import APPLE_THEMES, AppleStyleManager, blend_hex
from calibration_overlay import Overlay
from camera_input import PlayerDisplay


class AppleTokensAndStyleTests(unittest.TestCase):
    def test_exact_light_and_dark_tokens(self):
        light = APPLE_THEMES["light"]
        dark = APPLE_THEMES["dark"]

        self.assertEqual(light["bg_card"], "#ffffff")
        self.assertEqual(light["bg_nav"], "#fafafc")
        self.assertEqual(light["bg_page"], "#f5f5f7")
        self.assertEqual(light["fill_quaternary"], "#e8e8ed")
        self.assertEqual(light["fill_tertiary"], "#d2d2d7")
        self.assertEqual(light["text_primary"], "#1d1d1f")
        self.assertEqual(light["text_secondary"], "#6e6e73")
        self.assertEqual(light["link"], "#0066cc")
        self.assertEqual(light["accent_blue"], "#0071e3")
        self.assertEqual(light["accent_blue_hover"], "#0076df")
        self.assertEqual(light["accent_blue_active"], "#006edb")
        self.assertAlmostEqual(light["disabled_opacity"], 0.42)

        self.assertEqual(dark["bg_page"], "#000000")
        self.assertEqual(dark["bg_nav"], "#161617")
        self.assertEqual(dark["bg_card"], "#1d1d1f")
        self.assertEqual(dark["fill_quaternary"], "#333336")
        self.assertEqual(dark["fill_tertiary"], "#424245")
        self.assertEqual(dark["text_primary"], "#f5f5f7")
        self.assertEqual(dark["text_secondary"], "#86868b")
        self.assertEqual(dark["link"], "#2997ff")
        self.assertAlmostEqual(dark["disabled_opacity"], 0.36)

    def test_style_manager_idempotent_across_repeated_calls(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"无法创建 Tk 窗口：{error}")
        self.addCleanup(root.destroy)
        root.withdraw()

        manager = AppleStyleManager(root)
        manager.setup()
        AppleStyleManager(root)

        btn = tk.ttk.Button(root, text="测试", style="ApplePrimary.light.TButton")
        btn.configure(style="ApplePrimary.dark.TButton")
        btn.configure(style="AppleSecondary.dark.TButton")
        btn.configure(style="AppleNeutral.light.TButton")
        self.assertEqual(btn.cget("style"), "AppleNeutral.light.TButton")


class AppleMotionTests(unittest.TestCase):
    def test_spring_presets_and_physics_metrics(self):
        omega, zeta = spring_metrics(**APPLE_SPRING_PRESETS["scrollCritical"])
        self.assertAlmostEqual(omega, 10.0, places=3)
        self.assertAlmostEqual(zeta, 1.0, places=3)

        omega_s, zeta_s = spring_metrics(**APPLE_SPRING_PRESETS["snappy"])
        self.assertAlmostEqual(omega_s, 14.142, places=3)
        self.assertAlmostEqual(zeta_s, 0.884, places=3)

        self.assertEqual(APPLE_CSS_TIMING["navCurtain"]["durationMs"], 320)

    def test_critical_spring_zero_overshoot_and_underdamped_overshoot(self):
        critical = Spring1D.from_preset("scrollCritical", position=0.0, target=10.0)
        positions = [critical.step(1 / 60) for _ in range(90)]
        self.assertLessEqual(max(positions), 10.05)
        self.assertAlmostEqual(positions[-1], 10.0, places=1)

        bouncy = Spring1D.from_preset("iconAndSwatch", position=0.0, target=10.0)
        b_positions = [bouncy.step(1 / 60) for _ in range(120)]
        self.assertGreater(max(b_positions), 11.0)
        self.assertAlmostEqual(b_positions[-1], 10.0, places=1)

    def test_spring_2d_and_bezier_and_color_tween(self):
        s2 = Spring2D(1.0, 1.0, preset="snappy")
        s2.set_target(1.0, 2.0)
        for _ in range(90):
            s2.step(1 / 60)
        self.assertTrue(s2.is_settled(pos_eps=0.01, vel_eps=0.05))
        self.assertAlmostEqual(s2.position[1], 2.0, places=2)

        self.assertEqual(cubic_bezier(0.4, 0.0, 0.6, 1.0, 0.0), 0.0)
        self.assertEqual(cubic_bezier(0.4, 0.0, 0.6, 1.0, 1.0), 1.0)
        self.assertAlmostEqual(ease_nav(0.5), 0.5, places=3)
        self.assertGreater(ease_overshoot_swatch(0.5), 1.0)

        tween = ColorTween("#000000", duration_s=0.2)
        tween.set_target("#ffffff")
        tween.step(0.1)
        self.assertEqual(tween.current_hex, blend_hex("#000000", "#ffffff", ease_nav(0.5)))
        tween.step(0.2)
        self.assertTrue(tween.is_settled())
        self.assertEqual(tween.current_hex, "#ffffff")


class OverlayTests(unittest.TestCase):
    def test_overlay_renders_all_stages_and_countdown(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"无法创建 Tk 窗口：{error}")
        self.addCleanup(root.destroy)
        root.withdraw()

        canvas = tk.Canvas(root, width=640, height=480)
        overlay = Overlay(canvas)
        for stage in ("waiting", "countdown", "sampling", "ready", "lost"):
            players = (
                PlayerDisplay(stage=stage, status="状态提示", parameters="肩线 42%高", offset="齐平", shoulder_y=0.42),
            )
            overlay.draw(players, 0, 0, 640, 480, seconds=2 if stage == "countdown" else 0)
            self.assertTrue(canvas.find_withtag("calibration_overlay"))
        overlay.clear()
        self.assertFalse(canvas.find_withtag("calibration_overlay"))


if __name__ == "__main__":
    unittest.main()
