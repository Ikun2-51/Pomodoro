#!/usr/bin/env python3
"""
Pomodoro Timer — 桌面番茄钟
基于 Tkinter 的 Windows 桌面番茄工作法计时器。
支持专注/短休息/长休息模式、圆形进度环、音效提醒、系统通知。
"""

import tkinter as tk
from tkinter import ttk
import math
import time
import threading
import winsound
import sys
import os

# ── 常量 ────────────────────────────────────────────────

# 颜色主题
DARK_BG = "#1a1a2e"          # 深色背景
DARK_SURFACE = "#16213e"     # 卡片/面板
DARK_ACCENT = "#ff6b6b"      # 强调色（红）
DARK_TEXT = "#e0e0e0"        # 主文字
DARK_TEXT_SEC = "#a0a0a0"    # 次要文字
DARK_RING_BG = "#2a2a4a"     # 进度环底色
DARK_BTN_BG = "#1f2f4f"      # 按钮背景

LIGHT_BG = "#f5f5f5"
LIGHT_SURFACE = "#ffffff"
LIGHT_ACCENT = "#e74c3c"
LIGHT_TEXT = "#2c3e50"
LIGHT_TEXT_SEC = "#7f8c8d"
LIGHT_RING_BG = "#e0e0e0"
LIGHT_BTN_BG = "#e8e8e8"

# 模式颜色
WORK_COLOR = "#ff6b6b"       # 专注 - 红
SHORT_BREAK_COLOR = "#4ecdc4" # 短休息 - 青
LONG_BREAK_COLOR = "#45b7d1"  # 长休息 - 蓝

FONT_FAMILY = "Microsoft YaHei"
MONO_FONT = "Microsoft YaHei"

# 默认时长（秒）
DEFAULT_WORK = 25 * 60
DEFAULT_SHORT_BREAK = 5 * 60
DEFAULT_LONG_BREAK = 15 * 60
DEFAULT_LONG_BREAK_INTERVAL = 4


# ── 主应用类 ────────────────────────────────────────────

class PomodoroApp:
    """番茄钟主应用"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🍅 番茄钟")
        self.root.geometry("440x640")
        self.root.minsize(380, 580)
        self.root.configure(bg=DARK_BG)

        # 设置窗口图标（用内置方法画一个番茄色方块）
        self._set_taskbar()

        # 状态
        self.mode = "work"           # work | shortBreak | longBreak
        self.time_left = DEFAULT_WORK
        self.total_time = DEFAULT_WORK
        self.is_running = False
        self.completed_sessions = 0
        self.settings = {
            "work": 25,
            "shortBreak": 5,
            "longBreak": 15,
            "longBreakInterval": 4,
        }
        self.dark_mode = True
        self.always_on_top = tk.BooleanVar(value=False)

        # 定时器
        self._timer_id = None

        # 主题
        self.colors = self._get_dark_colors()

        # 构建 UI
        self._build_ui()

        # 键盘快捷键
        self._bind_keys()

        # 窗口关闭处理
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── 颜色获取 ─────────────────────────────────────────

    def _get_dark_colors(self):
        return {
            "bg": DARK_BG, "surface": DARK_SURFACE, "accent": DARK_ACCENT,
            "text": DARK_TEXT, "text_sec": DARK_TEXT_SEC,
            "ring_bg": DARK_RING_BG, "btn_bg": DARK_BTN_BG,
        }

    def _get_light_colors(self):
        return {
            "bg": LIGHT_BG, "surface": LIGHT_SURFACE, "accent": LIGHT_ACCENT,
            "text": LIGHT_TEXT, "text_sec": LIGHT_TEXT_SEC,
            "ring_bg": LIGHT_RING_BG, "btn_bg": LIGHT_BTN_BG,
        }

    def _get_mode_color(self):
        if self.mode == "work":
            return WORK_COLOR if self.dark_mode else LIGHT_ACCENT
        elif self.mode == "shortBreak":
            return SHORT_BREAK_COLOR
        else:
            return LONG_BREAK_COLOR

    # ── 任务栏图标 ───────────────────────────────────────

    def _set_taskbar(self):
        try:
            # 设置 AppUserModelID 以便任务栏分组
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("pomodoro.timer.app")
        except Exception:
            pass

    # ── 构建 UI ──────────────────────────────────────────

    def _build_ui(self):
        c = self.colors

        # 主容器
        self.main_frame = tk.Frame(self.root, bg=c["bg"])
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=16)

        # ── 顶部栏（主题切换 + 置顶） ──
        top_bar = tk.Frame(self.main_frame, bg=c["bg"])
        top_bar.pack(fill=tk.X, pady=(0, 8))

        self.always_on_top_cb = ttk.Checkbutton(
            top_bar, text="📌 置顶", variable=self.always_on_top,
            command=self._toggle_always_on_top,
        )
        self.always_on_top_cb.pack(side=tk.LEFT)

        self.theme_btn = tk.Button(
            top_bar, text="☀️ 浅色", font=(FONT_FAMILY, 10),
            bg=c["btn_bg"], fg=c["text"], relief=tk.FLAT,
            activebackground=c["btn_bg"], activeforeground=c["text"],
            cursor="hand2", padx=10, pady=2, borderwidth=0,
            command=self._toggle_theme,
        )
        self.theme_btn.pack(side=tk.RIGHT)

        # ── 模式切换 ──
        mode_frame = tk.Frame(self.main_frame, bg=c["ring_bg"])
        mode_frame.pack(fill=tk.X, pady=(0, 24))
        # 圆角效果用内部 padding
        mode_inner = tk.Frame(mode_frame, bg=c["ring_bg"])
        mode_inner.pack(fill=tk.X, padx=3, pady=3)

        self.mode_btns = {}
        modes = [
            ("work", "🍅 专注"),
            ("shortBreak", "☕ 短休息"),
            ("longBreak", "🌿 长休息"),
        ]
        for key, label in modes:
            btn = tk.Button(
                mode_inner, text=label,
                font=(FONT_FAMILY, 11, "bold"),
                bg=c["ring_bg"], fg=c["text_sec"],
                relief=tk.FLAT, borderwidth=0,
                activebackground=c["ring_bg"], activeforeground=c["text_sec"],
                cursor="hand2", padx=12, pady=8,
                command=lambda k=key: self._set_mode(k),
            )
            btn.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            self.mode_btns[key] = btn

        # ── 圆形进度环 + 时间显示 ──
        ring_size = 300
        self.ring_canvas = tk.Canvas(
            self.main_frame, width=ring_size, height=ring_size,
            bg=c["bg"], highlightthickness=0,
        )
        self.ring_canvas.pack(pady=(0, 8))

        # 进度环参数
        self.ring_center = ring_size // 2
        self.ring_radius = 120
        self.ring_width = 10

        # 时间显示（放在 Canvas 上面用 Label overlay）
        self.time_label = tk.Label(
            self.main_frame, text="25:00",
            font=(MONO_FONT, 48, "bold"),
            bg=c["bg"], fg=c["text"],
        )
        self.time_label.place(relx=0.5, rely=0.42, anchor=tk.CENTER)

        self.status_label = tk.Label(
            self.main_frame, text="专注工作",
            font=(FONT_FAMILY, 12),
            bg=c["bg"], fg=c["text_sec"],
        )
        self.status_label.place(relx=0.5, rely=0.50, anchor=tk.CENTER)

        # 绘制初始进度环
        self._draw_ring()

        # ── 控制按钮 ──
        ctrl_frame = tk.Frame(self.main_frame, bg=c["bg"])
        ctrl_frame.pack(pady=(16, 12))

        # 重置按钮
        self.reset_btn = tk.Button(
            ctrl_frame, text="↺", font=(FONT_FAMILY, 18),
            width=3, height=1,
            bg=c["btn_bg"], fg=c["text"], relief=tk.FLAT,
            activebackground=c["btn_bg"], activeforeground=c["text"],
            cursor="hand2", borderwidth=0,
            command=self._reset,
        )
        self.reset_btn.pack(side=tk.LEFT, padx=8)

        # 开始/暂停按钮
        self.start_btn = tk.Button(
            ctrl_frame, text="▶", font=(FONT_FAMILY, 22, "bold"),
            width=4, height=1,
            bg=c["accent"], fg="white", relief=tk.FLAT,
            activebackground=c["accent"], activeforeground="white",
            cursor="hand2", borderwidth=0,
            command=self._toggle_start_pause,
        )
        self.start_btn.pack(side=tk.LEFT, padx=8)
        self._apply_start_btn_style()

        # 跳过按钮
        self.skip_btn = tk.Button(
            ctrl_frame, text="⏭", font=(FONT_FAMILY, 18),
            width=3, height=1,
            bg=c["btn_bg"], fg=c["text"], relief=tk.FLAT,
            activebackground=c["btn_bg"], activeforeground=c["text"],
            cursor="hand2", borderwidth=0,
            command=self._skip,
        )
        self.skip_btn.pack(side=tk.LEFT, padx=8)

        # ── 番茄计数 ──
        session_frame = tk.Frame(self.main_frame, bg=c["bg"])
        session_frame.pack(pady=(4, 8))

        self.session_label = tk.Label(
            session_frame, text="已完成：",
            font=(FONT_FAMILY, 10), bg=c["bg"], fg=c["text_sec"],
        )
        self.session_label.pack(side=tk.LEFT)

        self.session_dots_frame = tk.Frame(session_frame, bg=c["bg"])
        self.session_dots_frame.pack(side=tk.LEFT, padx=6)

        self.session_count_label = tk.Label(
            session_frame, text="0 / 4",
            font=(FONT_FAMILY, 10, "bold"), bg=c["bg"], fg=c["text"],
        )
        self.session_count_label.pack(side=tk.LEFT)

        self._update_session_dots()

        # ── 设置按钮 ──
        self.settings_btn = tk.Button(
            self.main_frame, text="⚙️ 设置",
            font=(FONT_FAMILY, 10),
            bg=c["bg"], fg=c["text_sec"], relief=tk.FLAT,
            activebackground=c["bg"], activeforeground=c["text"],
            cursor="hand2", borderwidth=0,
            command=self._toggle_settings,
        )
        self.settings_btn.pack(pady=(4, 0))

        # ── 设置面板（初始隐藏） ──
        self.settings_frame = tk.Frame(self.main_frame, bg=c["ring_bg"])
        self._build_settings_panel()

        # ── 底部提示 ──
        tip_label = tk.Label(
            self.main_frame,
            text="空格 开始/暂停 | R 重置 | S 跳过 | 1/2/3 切换模式",
            font=(FONT_FAMILY, 8), bg=c["bg"], fg=c["text_sec"],
        )
        tip_label.pack(side=tk.BOTTOM, pady=(8, 0))

    def _build_settings_panel(self):
        c = self.colors
        pad_frame = tk.Frame(self.settings_frame, bg=c["ring_bg"])
        pad_frame.pack(fill=tk.X, padx=16, pady=12)

        self.setting_vars = {}

        rows = [
            ("🍅 专注时长（分钟）", "work", 1, 120),
            ("☕ 短休息（分钟）", "shortBreak", 1, 60),
            ("🌿 长休息（分钟）", "longBreak", 1, 60),
            ("🔄 长休息间隔（次）", "longBreakInterval", 1, 10),
        ]

        for label, key, vmin, vmax in rows:
            row = tk.Frame(pad_frame, bg=c["ring_bg"])
            row.pack(fill=tk.X, pady=3)

            tk.Label(
                row, text=label, font=(FONT_FAMILY, 10),
                bg=c["ring_bg"], fg=c["text"],
            ).pack(side=tk.LEFT)

            var = tk.IntVar(value=self.settings[key])
            self.setting_vars[key] = var

            spin = tk.Spinbox(
                row, textvariable=var, from_=vmin, to=vmax,
                width=5, font=(FONT_FAMILY, 10),
                justify=tk.CENTER, relief=tk.FLAT,
                bg=c["surface"], fg=c["text"],
                buttonbackground=c["btn_bg"],
                readonlybackground=c["surface"],
            )
            spin.pack(side=tk.RIGHT)

        apply_btn = tk.Button(
            pad_frame, text="✓ 应用设置",
            font=(FONT_FAMILY, 10, "bold"),
            bg=c["accent"], fg="white", relief=tk.FLAT,
            activebackground=c["accent"], activeforeground="white",
            cursor="hand2", padx=16, pady=6, borderwidth=0,
            command=self._apply_settings,
        )
        apply_btn.pack(pady=(12, 0))

    def _apply_start_btn_style(self):
        c = self.colors
        if self.is_running:
            bg = "#f39c12"  # 橙色暂停状态
            text = "⏸"
        else:
            bg = c["accent"]
            text = "▶"
        self.start_btn.configure(bg=bg, activebackground=bg, text=text)

    # ── 进度环绘制 ───────────────────────────────────────

    def _draw_ring(self, progress=0.0):
        """绘制圆形进度环。progress: 0.0 ~ 1.0"""
        c = self.colors
        self.ring_canvas.delete("ring")

        cx = self.ring_center
        cy = self.ring_center
        r = self.ring_radius
        w = self.ring_width

        # 背景环
        self.ring_canvas.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            outline=c["ring_bg"], width=w,
            tags="ring",
        )

        if progress > 0:
            # 进度弧
            angle = progress * 360
            # Tkinter arc: start=0 is 3 o'clock, we want 12 o'clock, so start=90
            self.ring_canvas.create_arc(
                cx - r, cy - r, cx + r, cy + r,
                start=90, extent=-angle,
                outline=self._get_mode_color(), width=w,
                style="arc",
                tags="ring",
            )

        # 中心小圆装饰
        dot_r = 4
        color = self._get_mode_color()
        self.ring_canvas.create_oval(
            cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r,
            fill=color, outline="",
            tags="ring",
        )

    # ── 键盘快捷键 ───────────────────────────────────────

    def _bind_keys(self):
        self.root.bind("<space>", lambda e: self._toggle_start_pause())
        self.root.bind("<KeyPress-r>", lambda e: self._reset())
        self.root.bind("<KeyPress-R>", lambda e: self._reset())
        self.root.bind("<KeyPress-s>", lambda e: self._skip())
        self.root.bind("<KeyPress-S>", lambda e: self._skip())
        self.root.bind("<KeyPress-1>", lambda e: self._set_mode("work"))
        self.root.bind("<KeyPress-2>", lambda e: self._set_mode("shortBreak"))
        self.root.bind("<KeyPress-3>", lambda e: self._set_mode("longBreak"))

    # ── 模式切换 ─────────────────────────────────────────

    def _set_mode(self, mode):
        if self.is_running:
            self._pause()

        self.mode = mode
        durations = {
            "work": self.settings["work"],
            "shortBreak": self.settings["shortBreak"],
            "longBreak": self.settings["longBreak"],
        }
        self.total_time = durations[mode] * 60
        self.time_left = self.total_time

        # 更新模式按钮样式
        c = self.colors
        for key, btn in self.mode_btns.items():
            if key == mode:
                btn.configure(bg=c["surface"], fg=self._get_mode_color())
            else:
                btn.configure(bg=c["ring_bg"], fg=c["text_sec"])

        # 更新状态标签
        labels = {
            "work": "专注工作 🍅",
            "shortBreak": "短暂休息 ☕",
            "longBreak": "充分放松 🌿",
        }
        self.status_label.configure(text=labels[mode])

        self._update_display()
        self._draw_ring(0)
        self._update_title()

    # ── 开始/暂停 ────────────────────────────────────────

    def _toggle_start_pause(self):
        if self.is_running:
            self._pause()
        else:
            self._start()

    def _start(self):
        if self.time_left <= 0:
            self._reset_mode()
        self.is_running = True
        self._apply_start_btn_style()
        self._tick()

    def _pause(self):
        self.is_running = False
        if self._timer_id:
            self.root.after_cancel(self._timer_id)
            self._timer_id = None
        self._apply_start_btn_style()
        self._update_title()

    def _reset(self):
        self._pause()
        self.time_left = self.total_time
        self._update_display()
        self._draw_ring(0)
        self._update_title()

    def _skip(self):
        self._pause()
        self.time_left = 0
        self._on_complete()

    def _reset_mode(self):
        durations = {
            "work": self.settings["work"],
            "shortBreak": self.settings["shortBreak"],
            "longBreak": self.settings["longBreak"],
        }
        self.total_time = durations[self.mode] * 60
        self.time_left = self.total_time

    # ── 计时器 tick ──────────────────────────────────────

    def _tick(self):
        if not self.is_running:
            return

        if self.time_left > 0:
            self.time_left -= 1
            self._update_display()
            self._update_title()

            # 最后 3 秒播放滴答声
            if 1 <= self.time_left <= 3:
                self.root.after(1, lambda: winsound.Beep(800, 60))

            self._timer_id = self.root.after(1000, self._tick)
        else:
            self.is_running = False
            self._apply_start_btn_style()
            self._on_complete()

    # ── 计时完成 ─────────────────────────────────────────

    def _on_complete(self):
        # 播放提示音（异步线程）
        threading.Thread(target=self._play_alarm, daemon=True).start()

        # 系统通知
        self._show_notification()

        if self.mode == "work":
            self.completed_sessions += 1
            self._update_session_dots()

            if self.completed_sessions % self.settings["longBreakInterval"] == 0:
                self._set_mode("longBreak")
                self._flash_window("🌿 长休息时间到了！")
            else:
                self._set_mode("shortBreak")
                self._flash_window("☕ 短暂休息一下吧~")
        else:
            self._set_mode("work")
            self._flash_window("🍅 休息结束，继续加油！")

    def _play_alarm(self):
        """播放提示音阶"""
        notes = [523, 659, 784, 1047]  # C5 E5 G5 C6
        for freq in notes:
            winsound.Beep(freq, 200)
            time.sleep(0.1)

    def _show_notification(self):
        """Windows 系统通知"""
        try:
            from win10toast import ToastNotifier
            toaster = ToastNotifier()
            titles = {
                "work": "🍅 番茄完成！",
                "shortBreak": "☕ 休息结束！",
                "longBreak": "🌿 休息结束！",
            }
            messages = {
                "work": "干得漂亮！休息一下吧~",
                "shortBreak": "短暂休息结束，继续加油！",
                "longBreak": "充分休息完毕，元气满满继续！",
            }
            toaster.show_toast(
                titles.get(self.mode, "时间到！"),
                messages.get(self.mode, ""),
                duration=5,
                threaded=True,
            )
        except ImportError:
            # win10toast 未安装，用 tk 弹窗替代
            pass

    def _flash_window(self, msg):
        """闪烁窗口提示"""
        try:
            # 尝试闪烁任务栏
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            ctypes.windll.user32.FlashWindow(hwnd, True)

            # 也短暂更改标题
            orig = self.root.title()
            self.root.title(msg)
            self.root.after(3000, lambda: self.root.title(orig))
        except Exception:
            pass

    # ── 显示更新 ─────────────────────────────────────────

    def _update_display(self):
        mins = self.time_left // 60
        secs = self.time_left % 60
        self.time_label.configure(
            text=f"{mins:02d}:{secs:02d}"
        )
        if self.total_time > 0:
            progress = 1 - (self.time_left / self.total_time)
        else:
            progress = 0
        self._draw_ring(progress)

    def _update_title(self):
        """更新窗口标题"""
        mins = self.time_left // 60
        secs = self.time_left % 60
        labels = {"work": "专注", "shortBreak": "短休息", "longBreak": "长休息"}
        state = "⏸" if not self.is_running else "▶"
        self.root.title(
            f"{state} {mins:02d}:{secs:02d} - {labels[self.mode]} 🍅"
        )

    def _update_session_dots(self):
        """更新番茄完成点"""
        c = self.colors
        for widget in self.session_dots_frame.winfo_children():
            widget.destroy()

        interval = self.settings["longBreakInterval"]
        completed_in_cycle = self.completed_sessions % interval
        if completed_in_cycle == 0 and self.completed_sessions > 0:
            completed_in_cycle = interval

        dot_size = 10
        for i in range(interval):
            filled = i < completed_in_cycle
            color = c["accent"] if filled else c["ring_bg"]
            dot = tk.Canvas(
                self.session_dots_frame,
                width=dot_size + 4, height=dot_size + 4,
                bg=c["bg"], highlightthickness=0,
            )
            dot.create_oval(
                2, 2, dot_size + 2, dot_size + 2,
                fill=color, outline="",
            )
            dot.pack(side=tk.LEFT, padx=2)

        self.session_count_label.configure(
            text=f"{self.completed_sessions} 完成"
        )

    # ── 设置面板 ─────────────────────────────────────────

    def _toggle_settings(self):
        if self.settings_frame.winfo_manager():
            self.settings_frame.pack_forget()
            self.settings_btn.configure(text="⚙️ 设置")
        else:
            self.settings_frame.pack(fill=tk.X, pady=(8, 0))
            self.settings_btn.configure(text="✕ 收起设置")

    def _apply_settings(self):
        self.settings["work"] = self.setting_vars["work"].get()
        self.settings["shortBreak"] = self.setting_vars["shortBreak"].get()
        self.settings["longBreak"] = self.setting_vars["longBreak"].get()
        self.settings["longBreakInterval"] = self.setting_vars["longBreakInterval"].get()

        # 重置为当前模式的时长
        self._pause()
        durations = {
            "work": self.settings["work"],
            "shortBreak": self.settings["shortBreak"],
            "longBreak": self.settings["longBreak"],
        }
        self.total_time = durations[self.mode] * 60
        self.time_left = self.total_time
        self.completed_sessions = 0
        self._update_display()
        self._draw_ring(0)
        self._update_session_dots()
        self._update_title()
        self._toggle_settings()

    # ── 主题切换 ─────────────────────────────────────────

    def _toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self.colors = self._get_dark_colors() if self.dark_mode else self._get_light_colors()
        c = self.colors

        self.root.configure(bg=c["bg"])
        self.main_frame.configure(bg=c["bg"])

        self.theme_btn.configure(
            text="☀️ 浅色" if self.dark_mode else "🌙 深色",
            bg=c["btn_bg"], fg=c["text"],
            activebackground=c["btn_bg"], activeforeground=c["text"],
        )
        self.time_label.configure(bg=c["bg"], fg=c["text"])
        self.status_label.configure(bg=c["bg"], fg=c["text_sec"])
        self.ring_canvas.configure(bg=c["bg"])
        self.reset_btn.configure(
            bg=c["btn_bg"], fg=c["text"],
            activebackground=c["btn_bg"], activeforeground=c["text"],
        )
        self.skip_btn.configure(
            bg=c["btn_bg"], fg=c["text"],
            activebackground=c["btn_bg"], activeforeground=c["text"],
        )
        self.settings_btn.configure(
            bg=c["bg"], fg=c["text_sec"],
            activebackground=c["bg"], activeforeground=c["text"],
        )
        self.session_label.configure(bg=c["bg"], fg=c["text_sec"])
        self.session_count_label.configure(bg=c["bg"], fg=c["text"])
        self.session_dots_frame.configure(bg=c["bg"])

        # 更新模式按钮
        for key, btn in self.mode_btns.items():
            if key == self.mode:
                btn.configure(bg=c["surface"], fg=self._get_mode_color())
            else:
                btn.configure(bg=c["ring_bg"], fg=c["text_sec"])
            btn.configure(
                activebackground=c["ring_bg"] if key != self.mode else c["surface"],
                activeforeground=c["text_sec"] if key != self.mode else self._get_mode_color(),
            )

        # 更新设置面板
        self.settings_frame.configure(bg=c["ring_bg"])
        for child in self.settings_frame.winfo_children():
            self._recursive_update_bg(child, c)

        self._apply_start_btn_style()
        self._draw_ring(1 - self.time_left / self.total_time if self.total_time > 0 else 0)
        self._update_session_dots()

    def _recursive_update_bg(self, widget, c):
        """递归更新 widget 背景色"""
        try:
            if isinstance(widget, (tk.Frame, tk.LabelFrame)):
                widget.configure(bg=c["ring_bg"])
            elif isinstance(widget, tk.Label):
                widget.configure(bg=c["ring_bg"], fg=c["text"])
            elif isinstance(widget, tk.Spinbox):
                widget.configure(
                    bg=c["surface"], fg=c["text"],
                    buttonbackground=c["btn_bg"],
                    readonlybackground=c["surface"],
                )
            for child in widget.winfo_children():
                self._recursive_update_bg(child, c)
        except Exception:
            pass

    # ── 置顶 ─────────────────────────────────────────────

    def _toggle_always_on_top(self):
        self.root.attributes("-topmost", self.always_on_top.get())

    # ── 关闭 ─────────────────────────────────────────────

    def _on_close(self):
        self._pause()
        self.root.destroy()

    # ── 运行 ─────────────────────────────────────────────

    def run(self):
        self._update_display()
        self._update_title()
        self.root.mainloop()


# ── 入口 ─────────────────────────────────────────────────

def main():
    app = PomodoroApp()
    app.run()


if __name__ == "__main__":
    main()
