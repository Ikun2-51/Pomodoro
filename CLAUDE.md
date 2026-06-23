# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

Windows 桌面应用合集，Python 3.12 + Tkinter 实现，PyInstaller 打包为单文件 exe。

### 项目列表

| 文件 | 说明 | 行数 |
|------|------|------|
| `pomodoro.py` | 番茄钟 — 专注/短休息/长休息循环计时 | ~760 |
| `video_downloader.py` | 视频下载器 — 支持 YouTube/Bilibili 等 1800+ 网站 | ~1226 |

## 常用命令

```bash
# 运行番茄钟
python pomodoro.py

# 运行视频下载器
python video_downloader.py

# 语法检查（不启动 GUI）
python -m py_compile pomodoro.py
python -m py_compile video_downloader.py

# 打包为独立 exe
pyinstaller --onefile --windowed --name "Pomodoro" --clean pomodoro.py
pyinstaller --onefile --windowed --name "VideoDownloader" --clean --collect-all yt_dlp video_downloader.py
# 输出: dist/Pomodoro.exe (~11MB) / dist/VideoDownloader.exe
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

### Video Downloader 架构

单文件 `video_downloader.py`（~1226 行），`VideoDownloaderApp` 类承载全部逻辑。

**依赖**: `yt-dlp`（视频解析和下载引擎），可选 `ffmpeg`（视频和音频流合并）

**数据流**: `URL 输入 → 防抖 500ms → 后台线程 extract_info() → 队列 → 主线程填充 UI → 用户选择分辨率和路径 → 后台线程 download() → progress_hook → 队列 → 主线程每 100ms 更新进度`

**线程安全**:
- `threading.Thread(daemon=True)` — 解析和下载在后台运行
- `queue.Queue()` — 后台线程到主线程的唯一通信通道
- `tk.after(100, callback)` — 主线程轮询队列更新 UI
- `self.cancel_requested` bool — GIL 保证原子性，安全取消下载

**主题** — 参考 Obsidian 设计：`#0d0d0d` 深色背景、`#6930C7` 紫色 accent、4px 网格间距、`Microsoft YaHei` 字体。使用 `ttk.Style` + `clam` 主题进行全局样式控制。

**UI 布局** (从上到下):
1. 标题 + 副标题
2. URL 输入 + 粘贴按钮 + 平台选择下拉
3. 视频信息卡片（缩略图 + 标题/时长/上传者）— 解析后显示
4. 分辨率下拉 + 保存路径 + 浏览按钮
5. 下载/取消按钮（紫色 accent 大按钮）
6. 进度条 + 百分比 + 速度 + ETA — 下载时显示
7. 下载历史列表
8. 状态栏

**PyInstaller 打包注意事项**:
- 必须 `--collect-all yt_dlp` 确保所有提取器插件被打包
- 隐藏依赖：`queue`、`urllib.request`、`subprocess`
