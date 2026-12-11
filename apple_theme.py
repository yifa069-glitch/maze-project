"""Apple 中国官网 (apple.com.cn) 量化视觉语言 Token 与高分辨率 Tkinter 样式组件。"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont
from tkinter import ttk
from PIL import Image, ImageDraw, ImageFilter, ImageTk


APPLE_THEMES: dict[str, dict[str, object]] = {
    "light": {
        "name": "light",
        "bg_page": "#f5f5f7",
        "bg_nav": "#fafafc",
        "bg_card": "#ffffff",
        "bg_subtle": "#f5f5f7",
        "fill_quaternary": "#e8e8ed",
        "fill_tertiary": "#d2d2d7",
        "fill_secondary": "#86868b",
        "fill_gray": "#1d1d1f",
        "text_primary": "#1d1d1f",
        "text_secondary": "#6e6e73",
        "text_secondary_alt": "#424245",
        "text_tertiary": "#86868b",
        "link": "#0066cc",
        "accent_blue": "#0071e3",
        "accent_blue_hover": "#0076df",
        "accent_blue_active": "#006edb",
        "neutral_default": "#1d1d1f",
        "neutral_hover": "#272729",
        "neutral_active": "#18181a",
        "neutral_fg": "#ffffff",
        "hairline": "#e6e6e8",
        "footer_border": "#d6d6da",
        "semantic_orange_text": "#b64400",
        "semantic_orange_fill": "#f56300",
        "semantic_green_text": "#008009",
        "semantic_green_fill": "#03a10e",
        "enviro_green": "#00d959",
        "semantic_red_text": "#e30000",
        "maze_wall": "#1d1d1f",
        "maze_wall_edge": "#2c2c2f",
        "maze_road": "#fafafc",
        "maze_grid": "#e8e8ed",
        "maze_frame": "#e6e6e8",
        "start_bg": "#e3f6e7",
        "start_fg": "#008009",
        "end_bg": "#fdeaea",
        "end_fg": "#e30000",
        "p1_fill": "#0071e3",
        "p1_halo": "#cce4fc",
        "p2_fill": "#f56300",
        "p2_halo": "#fde0cc",
        "disabled_opacity": 0.42,
        "shadow_alpha": 0.08,
        "preview_card_bg": "#161617",
        "preview_card_border": "#282828",
    },
    "dark": {
        "name": "dark",
        "bg_page": "#000000",
        "bg_nav": "#161617",
        "bg_card": "#1d1d1f",
        "bg_subtle": "#161617",
        "fill_quaternary": "#333336",
        "fill_tertiary": "#424245",
        "fill_secondary": "#86868b",
        "fill_gray": "#f5f5f7",
        "text_primary": "#f5f5f7",
        "text_secondary": "#86868b",
        "text_secondary_alt": "#d2d2d7",
        "text_tertiary": "#6e6e73",
        "link": "#2997ff",
        "accent_blue": "#0071e3",
        "accent_blue_hover": "#0076df",
        "accent_blue_active": "#006edb",
        "neutral_default": "#f5f5f7",
        "neutral_hover": "#ffffff",
        "neutral_active": "#ededf2",
        "neutral_fg": "#1d1d1f",
        "hairline": "#282828",
        "footer_border": "#3a3a3d",
        "semantic_orange_text": "#ff791b",
        "semantic_orange_fill": "#f56300",
        "semantic_green_text": "#00d959",
        "semantic_green_fill": "#03a10e",
        "enviro_green": "#00d959",
        "semantic_red_text": "#ff5a52",
        "maze_wall": "#2e2e32",
        "maze_wall_edge": "#424245",
        "maze_road": "#121214",
        "maze_grid": "#222225",
        "maze_frame": "#282828",
        "start_bg": "#102d1b",
        "start_fg": "#00d959",
        "end_bg": "#341717",
        "end_fg": "#ff5a52",
        "p1_fill": "#2997ff",
        "p1_halo": "#123456",
        "p2_fill": "#ff791b",
        "p2_halo": "#442410",
        "disabled_opacity": 0.36,
        "shadow_alpha": 0.0,
        "preview_card_bg": "#161617",
        "preview_card_border": "#282828",
    },
}


PREFERRED_FONT_FAMILIES = (
    "SF Pro SC",
    "PingFang SC",
    "Microsoft YaHei UI",
    "Noto Sans SC",
    "微软雅黑",
    "Helvetica Neue",
    "Arial",
)


def resolve_font_family(root: tk.Misc | None = None) -> str:
    """按 Apple 中文字体栈优先级选择系统可用字体族。"""
    try:
        available = set(tkfont.families(root))
    except tk.TclError:
        return "微软雅黑"
    for family in PREFERRED_FONT_FAMILIES:
        if family in available:
            return family
    return "TkDefaultFont"


def apple_font(family: str, px: int, weight: str = "normal") -> tuple[str, int, str]:
    """返回像素级对齐 CSS 规范的 Tkinter 字体元组。"""
    return (family, -abs(int(px)), weight)


def hex_to_rgb(color: str) -> tuple[int, int, int]:
    value = color.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    r, g, b = (max(0, min(255, round(c))) for c in rgb)
    return f"#{r:02x}{g:02x}{b:02x}"


def blend_hex(c1: str, c2: str, t: float) -> str:
    """在两个 HEX 色值之间按 t ∈ [0, 1] 进行线性混合。"""
    t = max(0.0, min(1.0, float(t)))
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return rgb_to_hex((
        r1 + (r2 - r1) * t,
        g1 + (g2 - g1) * t,
        b1 + (b2 - b1) * t,
    ))


def _rgba(color: str | None, alpha: int = 255) -> tuple[int, int, int, int]:
    if color is None:
        return (0, 0, 0, 0)
    r, g, b = hex_to_rgb(color)
    return (r, g, b, max(0, min(255, alpha)))


def render_pill_photo(
    height: int,
    fill: str | None,
    outer_bg: str,
    border_color: str | None = None,
    border_width: float = 1.5,
    min_width: int = 80,
) -> ImageTk.PhotoImage:
    """4x 超采样渲染抗锯齿胶囊按钮底图，供 ttk 9-slice 拉伸使用。"""
    scale = 4
    w = max(int(min_width), int(height) * 2 + 12)
    h = int(height)
    bg_rgba = _rgba(outer_bg, 255)
    canvas_img = Image.new("RGBA", (w * scale, h * scale), bg_rgba)
    draw = ImageDraw.Draw(canvas_img)

    pad = scale
    x1, y1 = pad, pad
    x2, y2 = w * scale - pad - 1, h * scale - pad - 1
    radius = (y2 - y1) // 2

    if fill is not None:
        draw.rounded_rectangle((x1, y1, x2, y2), radius=radius, fill=_rgba(fill, 255))
    if border_color is not None and border_width > 0:
        draw.rounded_rectangle(
            (x1, y1, x2, y2),
            radius=radius,
            outline=_rgba(border_color, 255),
            width=max(1, round(border_width * scale)),
        )

    resized = canvas_img.resize((w, h), Image.Resampling.LANCZOS)
    return ImageTk.PhotoImage(resized)


def recolor_icon_photo(
    path: str | Path,
    hex_color: str,
    size: tuple[int, int] = (16, 16),
) -> ImageTk.PhotoImage:
    """保留原 PNG 透明度并将前景线条重着色为指定主题色。"""
    src = Image.open(path).convert("RGBA")
    if src.size != size:
        src = src.resize(size, Image.Resampling.LANCZOS)
    alpha = src.getchannel("A")
    r, g, b = hex_to_rgb(hex_color)
    colored = Image.new("RGBA", size, (r, g, b, 0))
    colored.putalpha(alpha)
    return ImageTk.PhotoImage(colored)


def render_card_photo(
    width: int,
    height: int,
    radius: int,
    fill: str,
    border_color: str,
    outer_bg: str,
    shadow_alpha: float = 0.08,
    shadow_pad: tuple[int, int, int, int] = (4, 4, 12, 12),
) -> ImageTk.PhotoImage:
    """渲染带 28px/18px 圆角、1px 发丝描边与柔和投影的 Apple 卡片底图。"""
    w = max(24, int(width))
    h = max(24, int(height))
    pad_l, pad_t, pad_r, pad_b = shadow_pad
    if shadow_alpha <= 0.0:
        pad_l = pad_t = pad_r = pad_b = 1

    scale = 2
    img = Image.new("RGBA", (w * scale, h * scale), _rgba(outer_bg, 255))

    x1 = pad_l * scale
    y1 = pad_t * scale
    x2 = max(x1 + 8, (w - pad_r) * scale - 1)
    y2 = max(y1 + 8, (h - pad_b) * scale - 1)
    r_px = min(int(radius) * scale, (x2 - x1) // 2, (y2 - y1) // 2)

    if shadow_alpha > 0.0:
        shadow_layer = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
        s_draw = ImageDraw.Draw(shadow_layer)
        offset = 4 * scale
        s_draw.rounded_rectangle(
            (x1 + offset, y1 + offset, x2 + offset, y2 + offset),
            radius=r_px,
            fill=(0, 0, 0, max(1, min(255, round(255 * shadow_alpha)))),
        )
        shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=4 * scale))
        img = Image.alpha_composite(img, shadow_layer)

    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        (x1, y1, x2, y2),
        radius=r_px,
        fill=_rgba(fill, 255),
        outline=_rgba(border_color, 255),
        width=scale,
    )

    final_img = img.resize((w, h), Image.Resampling.LANCZOS)
    return ImageTk.PhotoImage(final_img)


class AppleCard(tk.Canvas):
    """承载 28px / 18px 圆角与柔和阴影的容器卡片，内置 body Frame。"""

    def __init__(
        self,
        master: tk.Misc,
        theme: dict[str, object],
        radius: int = 28,
        inner_pad: tuple[int, int] = (16, 14),
        fill_key: str = "bg_card",
        border_key: str = "hairline",
        outer_key: str = "bg_page",
        use_shadow: bool = True,
        auto_height: bool = False,
        **kwargs,
    ):
        self._theme = theme
        self._radius = radius
        self._inner_pad = inner_pad
        self._fill_key = fill_key
        self._border_key = border_key
        self._outer_key = outer_key
        self._use_shadow = use_shadow
        self._auto_height = auto_height
        self._photo: ImageTk.PhotoImage | None = None
        self._last_spec: tuple[int, int, str, str, str, float] | None = None

        super().__init__(
            master,
            bg=str(theme[outer_key]),
            highlightthickness=0,
            bd=0,
            **kwargs,
        )
        self._bg_item = self.create_image(0, 0, anchor="nw")
        self.body = tk.Frame(self, bg=str(theme[fill_key]), highlightthickness=0, bd=0)
        self._body_window = self.create_window(0, 0, anchor="nw", window=self.body)
        self.bind("<Configure>", self._on_configure)
        if self._auto_height:
            self.body.bind("<Configure>", self._on_body_configure)

    def _on_body_configure(self, _event: tk.Event) -> None:
        _, top, _, bottom = self.content_insets()
        req_h = max(24, self.body.winfo_reqheight() + top + bottom)
        if abs(req_h - int(float(self.cget("height")))) >= 1:
            self.configure(height=req_h)

    def _shadow_pad(self) -> tuple[int, int, int, int]:
        if not self._use_shadow or float(self._theme["shadow_alpha"]) <= 0.0:
            return (1, 1, 1, 1)
        return (4, 3, 10, 11)

    def content_insets(self) -> tuple[int, int, int, int]:
        pad_l, pad_t, pad_r, pad_b = self._shadow_pad()
        ix, iy = self._inner_pad
        return (pad_l + ix, pad_t + iy, pad_r + ix, pad_b + iy)

    def set_theme(self, theme: dict[str, object]) -> None:
        self._theme = theme
        self.configure(bg=str(theme[self._outer_key]))
        self.body.configure(bg=str(theme[self._fill_key]))
        self._last_spec = None
        self._render(self.winfo_width(), self.winfo_height())

    def _on_configure(self, event: tk.Event) -> None:
        self._render(event.width, event.height)

    def _render(self, width: int, height: int) -> None:
        if width <= 8 or height <= 8:
            return
        fill = str(self._theme[self._fill_key])
        border = str(self._theme[self._border_key])
        outer = str(self._theme[self._outer_key])
        shadow_alpha = float(self._theme["shadow_alpha"]) if self._use_shadow else 0.0

        spec = (width, height, fill, border, outer, shadow_alpha)
        if spec != self._last_spec:
            pad = self._shadow_pad()
            self._photo = render_card_photo(
                width,
                height,
                self._radius,
                fill,
                border,
                outer,
                shadow_alpha=shadow_alpha,
                shadow_pad=pad,
            )
            self.itemconfigure(self._bg_item, image=self._photo)
            self._last_spec = spec

        left, top, right, bottom = self.content_insets()
        body_w = max(1, width - left - right)
        body_h = max(1, height - top - bottom)
        self.coords(self._body_window, left, top)
        self.itemconfigure(self._body_window, width=body_w, height=body_h)


class AppleStyleManager:
    """为 Light / Dark 两套主题注册幂等的 ttk 胶囊按钮与分段选择器样式。"""

    def __init__(self, root: tk.Misc, font_family: str | None = None):
        self.root = root
        self.font_family = font_family or resolve_font_family(root)
        self.style = ttk.Style(root)
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass
        self._images: dict[str, ImageTk.PhotoImage] = {}
        self._setup_done = False
        self.setup()
        # 绑定在 root 上，防止图像句柄被垃圾回收。
        setattr(root, "_apple_style_manager", self)

    def _ensure_image_element(
        self,
        elem_name: str,
        default_img: ImageTk.PhotoImage,
        states: tuple[tuple[str, ImageTk.PhotoImage], ...],
        border: tuple[int, int, int, int],
    ) -> None:
        existing = set(self.style.element_names())
        self._images[f"{elem_name}:default"] = default_img
        for state_spec, img in states:
            self._images[f"{elem_name}:{state_spec}"] = img
        if elem_name in existing:
            return
        img_spec = [default_img]
        for state_spec, img in states:
            img_spec.append((state_spec, img))
        self.style.element_create(
            elem_name,
            "image",
            *img_spec,
            border=border,
            sticky="nsew",
        )

    def setup(self) -> None:
        if self._setup_done:
            return
        for theme_name, tokens in APPLE_THEMES.items():
            self._register_theme_styles(theme_name, tokens)
        self._setup_done = True

    def _register_theme_styles(self, theme_name: str, t: dict[str, object]) -> None:
        card_bg = str(t["bg_card"])
        nav_bg = str(t["bg_nav"])
        track_bg = str(t["fill_quaternary"])
        accent = str(t["accent_blue"])
        accent_hover = str(t["accent_blue_hover"])
        accent_active = str(t["accent_blue_active"])
        link_color = str(t["link"])
        disabled_alpha = float(t["disabled_opacity"])
        disabled_fg = blend_hex(card_bg, str(t["text_secondary"]), disabled_alpha)

        # 1. Primary 实心蓝胶囊按钮 (34px)
        p_h = 34
        p_border = (19, 15, 19, 15)
        p_def = render_pill_photo(p_h, accent, card_bg)
        p_hov = render_pill_photo(p_h, accent_hover, card_bg)
        p_act = render_pill_photo(p_h, accent_active, card_bg)
        p_dis = render_pill_photo(p_h, blend_hex(card_bg, accent, disabled_alpha), card_bg)
        p_elem = f"ApplePrimary.{theme_name}.bg"
        self._ensure_image_element(
            p_elem,
            p_def,
            (("disabled", p_dis), ("pressed", p_act), ("active", p_hov)),
            border=p_border,
        )
        p_style = f"ApplePrimary.{theme_name}.TButton"
        self.style.layout(
            p_style,
            [(p_elem, {"sticky": "nswe", "children": [
                ("Button.padding", {"sticky": "nswe", "children": [
                    ("Button.label", {"sticky": "nswe"})
                ]})
            ]})],
        )
        self.style.configure(
            p_style,
            font=apple_font(self.font_family, 14, "bold"),
            foreground="#ffffff",
            background=card_bg,
            padding=(16, 6),
            borderwidth=0,
            relief="flat",
            focuscolor="",
        )
        self.style.map(
            p_style,
            foreground=[("disabled", "#ffffff"), ("active", "#ffffff")],
        )

        # 2. Secondary 描边胶囊按钮 (34px，悬停反色填充)
        s_def = render_pill_photo(p_h, None, card_bg, border_color=link_color, border_width=1.4)
        s_hov = render_pill_photo(p_h, accent_hover, card_bg, border_color=accent_hover, border_width=1.4)
        s_act = render_pill_photo(p_h, accent_active, card_bg, border_color=accent_active, border_width=1.4)
        s_dis_border = blend_hex(card_bg, link_color, disabled_alpha)
        s_dis = render_pill_photo(p_h, None, card_bg, border_color=s_dis_border, border_width=1.4)
        s_elem = f"AppleSecondary.{theme_name}.bg"
        self._ensure_image_element(
            s_elem,
            s_def,
            (("disabled", s_dis), ("pressed", s_act), ("active", s_hov)),
            border=p_border,
        )
        s_style = f"AppleSecondary.{theme_name}.TButton"
        self.style.layout(
            s_style,
            [(s_elem, {"sticky": "nswe", "children": [
                ("Button.padding", {"sticky": "nswe", "children": [
                    ("Button.label", {"sticky": "nswe"})
                ]})
            ]})],
        )
        self.style.configure(
            s_style,
            font=apple_font(self.font_family, 14, "normal"),
            foreground=link_color,
            background=card_bg,
            padding=(15, 6),
            borderwidth=0,
            relief="flat",
        )
        self.style.map(
            s_style,
            foreground=[
                ("disabled", disabled_fg),
                ("pressed", "#ffffff"),
                ("active", "#ffffff"),
            ],
        )

        # 2b. Legend 行内描边胶囊（放在页面底色 bg_page 上，如双人体感竞速按钮）
        page_bg = str(t["bg_page"])
        l_h = 30
        l_border = (17, 13, 17, 13)
        l_def = render_pill_photo(l_h, None, page_bg, border_color=link_color, border_width=1.4)
        l_hov = render_pill_photo(l_h, accent_hover, page_bg, border_color=accent_hover, border_width=1.4)
        l_act = render_pill_photo(l_h, accent_active, page_bg, border_color=accent_active, border_width=1.4)
        l_elem = f"ApplePageSecondary.{theme_name}.bg"
        self._ensure_image_element(
            l_elem,
            l_def,
            (("pressed", l_act), ("active", l_hov)),
            border=l_border,
        )
        l_style = f"ApplePageSecondary.{theme_name}.TButton"
        self.style.layout(
            l_style,
            [(l_elem, {"sticky": "nswe", "children": [
                ("Button.padding", {"sticky": "nswe", "children": [
                    ("Button.label", {"sticky": "nswe"})
                ]})
            ]})],
        )
        self.style.configure(
            l_style,
            font=apple_font(self.font_family, 13, "normal"),
            foreground=link_color,
            background=page_bg,
            padding=(14, 4),
            borderwidth=0,
            relief="flat",
        )
        self.style.map(
            l_style,
            foreground=[("pressed", "#ffffff"), ("active", "#ffffff")],
        )

        # 3. Neutral 中性浅灰/深灰胶囊按钮 (34px)
        n_fill = str(t["fill_quaternary"])
        n_hov_fill = str(t["fill_tertiary"])
        n_act_fill = blend_hex(n_hov_fill, str(t["text_primary"]), 0.14)
        n_def = render_pill_photo(p_h, n_fill, card_bg)
        n_hov = render_pill_photo(p_h, n_hov_fill, card_bg)
        n_act = render_pill_photo(p_h, n_act_fill, card_bg)
        n_elem = f"AppleNeutral.{theme_name}.bg"
        self._ensure_image_element(
            n_elem,
            n_def,
            (("pressed", n_act), ("active", n_hov)),
            border=p_border,
        )
        n_style = f"AppleNeutral.{theme_name}.TButton"
        self.style.layout(
            n_style,
            [(n_elem, {"sticky": "nswe", "children": [
                ("Button.padding", {"sticky": "nswe", "children": [
                    ("Button.label", {"sticky": "nswe"})
                ]})
            ]})],
        )
        self.style.configure(
            n_style,
            font=apple_font(self.font_family, 14, "normal"),
            foreground=str(t["text_primary"]),
            background=card_bg,
            padding=(15, 6),
            borderwidth=0,
            relief="flat",
        )
        self.style.map(
            n_style,
            foreground=[("disabled", disabled_fg)],
        )

        # 4. Compact 顶栏轻量胶囊按钮 (28px，如深浅主题切换)
        c_h = 28
        c_border = (16, 12, 16, 12)
        c_def = render_pill_photo(c_h, n_fill, nav_bg)
        c_hov = render_pill_photo(c_h, n_hov_fill, nav_bg)
        c_act = render_pill_photo(c_h, n_act_fill, nav_bg)
        c_elem = f"AppleCompact.{theme_name}.bg"
        self._ensure_image_element(
            c_elem,
            c_def,
            (("pressed", c_act), ("active", c_hov)),
            border=c_border,
        )
        c_style = f"AppleCompact.{theme_name}.TButton"
        self.style.layout(
            c_style,
            [(c_elem, {"sticky": "nswe", "children": [
                ("Button.padding", {"sticky": "nswe", "children": [
                    ("Button.label", {"sticky": "nswe"})
                ]})
            ]})],
        )
        self.style.configure(
            c_style,
            font=apple_font(self.font_family, 12, "normal"),
            foreground=str(t["text_primary"]),
            background=nav_bg,
            padding=(12, 3),
            borderwidth=0,
            relief="flat",
        )

        # 5. Mode 分段控件胶囊单选钮 (位于 fill_quaternary 轨道内，30px)
        m_h = 30
        m_sel = render_pill_photo(m_h, str(t["neutral_default"]), track_bg)
        m_hov = render_pill_photo(m_h, str(t["fill_tertiary"]), track_bg)
        m_def = render_pill_photo(m_h, track_bg, track_bg)
        m_elem = f"AppleMode.{theme_name}.bg"
        self._ensure_image_element(
            m_elem,
            m_def,
            (("selected", m_sel), ("active", m_hov)),
            border=l_border,
        )
        m_style = f"AppleMode.{theme_name}.TRadiobutton"
        self.style.layout(
            m_style,
            [(m_elem, {"sticky": "nswe", "children": [
                ("Radiobutton.padding", {"sticky": "nswe", "children": [
                    ("Radiobutton.label", {"sticky": "nswe"})
                ]})
            ]})],
        )
        self.style.configure(
            m_style,
            font=apple_font(self.font_family, 13, "bold"),
            foreground=str(t["text_secondary_alt"]),
            background=track_bg,
            padding=(14, 4),
            borderwidth=0,
            relief="flat",
        )
        self.style.map(
            m_style,
            foreground=[
                ("selected", str(t["neutral_fg"])),
                ("active", str(t["text_primary"])),
            ],
        )

        # 6. Option 关卡 / 难度胶囊单选钮 (位于 card_bg 内，30px)
        o_h = 30
        o_sel = render_pill_photo(o_h, accent, card_bg)
        o_hov = render_pill_photo(o_h, n_fill, card_bg)
        o_def = render_pill_photo(o_h, card_bg, card_bg, border_color=str(t["hairline"]), border_width=1.0)
        o_elem = f"AppleOption.{theme_name}.bg"
        self._ensure_image_element(
            o_elem,
            o_def,
            (("selected", o_sel), ("active", o_hov)),
            border=l_border,
        )
        o_style = f"AppleOption.{theme_name}.TRadiobutton"
        self.style.layout(
            o_style,
            [(o_elem, {"sticky": "nswe", "children": [
                ("Radiobutton.padding", {"sticky": "nswe", "children": [
                    ("Radiobutton.label", {"sticky": "nswe"})
                ]})
            ]})],
        )
        self.style.configure(
            o_style,
            font=apple_font(self.font_family, 13, "normal"),
            foreground=str(t["text_primary"]),
            background=card_bg,
            padding=(13, 4),
            borderwidth=0,
            relief="flat",
        )
        self.style.map(
            o_style,
            foreground=[
                ("selected", "#ffffff"),
                ("active", str(t["text_primary"])),
            ],
        )
