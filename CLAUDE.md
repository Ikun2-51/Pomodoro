# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

Windows 桌面番茄钟应用，Python 3.12 + Tkinter 实现，PyInstaller 打包为单文件 exe。

## 常用命令

```bash
# 运行应用
python pomodoro.py

# 语法检查（不启动 GUI）
python -m py_compile pomodoro.py

# 打包为独立 exe
pyinstaller --onefile --windowed --name "Pomodoro" --clean pomodoro.py
# 输出: dist/Pomodoro.exe (~11MB)
```

Python 路径（未加入 PATH 时）:
```
%LOCALAPPDATA%\Programs\Python\Python312\python.exe
%LOCALAPPDATA%\Programs\Python\Python312\Scripts\pyinstaller.exe
```

## 架构

单文件 `pomodoro.py`（~760 行），`PomodoroApp` 类承载全部逻辑。

**状态机** — 三种模式循环: `work → shortBreak → work → ... → longBreak → work`
- `self.mode`: `"work"` | `"shortBreak"` | `"longBreak"`
- `self.time_left` / `self.total_time`: 秒级倒计时
- `self.is_running`: 运行/暂停标志
- `self.completed_sessions`: 累计完成番茄数，用于计算是否触发长休息

**计时机制** — 基于 `tk.after(1000, callback)` 的单线程定时器（非 threading），每秒 tick 一次。暂停时 `after_cancel` 取消 pending 回调。`winsound.Beep` 播放音效（最后 3 秒滴答 + 完成时音阶）。

**主题系统** — `self.colors` 字典存储当前主题的全部颜色键值 (`bg`, `surface`, `accent`, `text`, `text_sec`, `ring_bg`, `btn_bg`)。`_get_dark_colors()` / `_get_light_colors()` 返回对应字典。切换主题时手动遍历所有 widget 更新背景色。

**UI 布局** (从上到下):
1. 顶部栏 — 置顶复选框 + 主题切换按钮
2. 模式切换 — 三个平铺按钮，选中态高亮
3. Canvas 圆环进度 + 居中时间文字 overlay（`place` 定位）
4. 控制按钮 — 重置/开始暂停/跳过
5. 番茄计数 — 小 Canvas 圆点 + 数字
6. 可折叠设置面板 — Spinbox 调整时长
7. 快捷键提示

**平台耦合点**:
- `winsound.Beep` — Windows 独占，跨平台需替换为 `playsound` 或其他方案
- `ctypes.windll` — 任务栏闪烁和 AppUserModelID，仅 Windows 有效
- `win10toast` — 可选的系统 toast 通知，ImportError 时静默回退
- 字体 `Segoe UI` / `Consolas` — Windows 预装，其他平台需回退
