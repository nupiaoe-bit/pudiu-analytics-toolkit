# -*- coding: utf-8 -*-
"""屏幕工具：取工作区尺寸、把窗口约束在屏幕内。

Windows 下多显示器/缩放比例经常导致 pywebview 或 Chrome 窗口跑到屏幕外，
这里统一用 Win32 API 取"工作区"（排除任务栏），再计算安全的位置和尺寸。
"""
import ctypes
import sys


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


SPI_GETWORKAREA = 0x0030


def make_dpi_aware():
    """尽早调用，避免缩放环境下坐标被系统虚拟放大导致窗口偏移。"""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # SYSTEM_DPI_AWARE
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def work_area():
    """返回 (x, y, width, height) 主屏工作区，失败时回退到常见分辨率。"""
    if sys.platform != "win32":
        return 0, 0, 1366, 768
    try:
        r = RECT()
        ok = ctypes.windll.user32.SystemParametersInfoW(
            SPI_GETWORKAREA, 0, ctypes.byref(r), 0)
        if ok and r.right > r.left and r.bottom > r.top:
            return r.left, r.top, r.right - r.left, r.bottom - r.top
    except Exception:
        pass
    try:
        return 0, 0, ctypes.windll.user32.GetSystemMetrics(0), ctypes.windll.user32.GetSystemMetrics(1)
    except Exception:
        return 0, 0, 1366, 768


def fit_window(width, height, margin=24, anchor="center"):
    """把请求尺寸限制在工作区内，返回 (x, y, w, h)。

    anchor: center / left / right —— 用于让抓包工具与浏览器窗口错开。
    """
    x0, y0, aw, ah = work_area()
    w = max(640, min(int(width), aw - 2 * margin))
    h = max(460, min(int(height), ah - 2 * margin))
    if anchor == "left":
        x = x0 + margin
    elif anchor == "right":
        x = x0 + aw - w - margin
    else:
        x = x0 + (aw - w) // 2
    y = y0 + (ah - h) // 2
    return x, y, w, h


def overlay_layout(nav_w=86, top_h=120, margin=20, gap=6):
    """工具窗口保持原版尺寸位置；Chrome 窗口叠在其右下方，露出工具的左侧导航与顶部搜索栏。

    返回 (app_rect, browser_rect)，每个是 (x, y, w, h)。
    - app_rect：工具窗口，沿用旧版 fit_window(1400,880, anchor=left) 的大窗口。
    - browser_rect：抓包浏览器，从工具内容区左上角往右下错开，
      让工具的网址搜索栏（顶部）和左侧导航条（左侧）露在外面仍可见。

    nav_w 覆盖左侧导航条(72px)+边框余量；top_h 覆盖标题栏+搜索栏+书签条。
    """
    x0, y0, aw, ah = work_area()
    ax, ay, ww, wh = fit_window(1400, 880, margin=margin, anchor="left")
    bx = ax + nav_w + gap
    by = ay + top_h + gap
    bw = max(760, x0 + aw - margin - bx)
    bh = max(400, y0 + ah - margin - by)
    return (ax, ay, ww, wh), (bx, by, bw, bh)


def chrome_window_args(kind="browser"):
    """给 Playwright/Chrome 用的 --window-position / --window-size 参数。

    kind='browser'：叠在工具窗口右下方，露出工具的搜索栏和左侧导航。
    kind='app'：返回工具窗口自身的几何（兼容旧调用）。
    """
    app, br = overlay_layout()
    x, y, w, h = (app if kind == "app" else br)
    return [f"--window-position={x},{y}", f"--window-size={w},{h}"]


if __name__ == "__main__":
    print("work_area =", work_area())
    app, br = overlay_layout()
    print("tool window  =", app)
    print("chrome window=", br)
    print("chrome args  =", chrome_window_args())
