"""Automated UI demo script for Offboarding Clearance + Background Mock Incoming Call.

Assumes ITRPASuite.exe is already open on the "員工離職清點" screen:
1. Clicks "執行離職清點".
2. Waits 8 seconds (configurable via --delay).
3. Spawns the mock incoming call window directly in the background (without
   clicking ITRPASuite.exe UI or stealing focus from Edge) so CallerIdMonitor
   detects it automatically.

Usage:
    uv run python scripts/demo_offboarding_call.py
    uv run python scripts/demo_offboarding_call.py --delay 8 --ext 50211
"""

from __future__ import annotations

import argparse
import ctypes
import sys
import time
import tkinter as tk

import win32api
import win32con
import win32gui
import win32process

from it_rpa_suite.features.caller_id.monitor import spawn_mock_incoming_call

Rect = tuple[int, int, int, int]


def enable_dpi_awareness() -> None:
    """Match ITRPASuite.exe DPI awareness so GetWindowRect & SetCursorPos align."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _rect_center(rect: Rect) -> tuple[int, int]:
    left, top, right, bottom = rect
    return (left + right) // 2, (top + bottom) // 2


def _rect_area(rect: Rect) -> int:
    left, top, right, bottom = rect
    return max(0, right - left) * max(0, bottom - top)


def _get_direct_children(parent_hwnd: int, visible_only: bool = False) -> list[int]:
    children: list[int] = []

    def _cb(hwnd: int, _param: object) -> bool:
        if win32gui.GetParent(hwnd) == parent_hwnd:
            if not visible_only or win32gui.IsWindowVisible(hwnd):
                children.append(hwnd)
        return True

    try:
        win32gui.EnumChildWindows(parent_hwnd, _cb, None)
    except win32gui.error:
        pass
    return children


def _check_abort() -> None:
    """Abort immediately if the user presses F12."""
    if win32api.GetAsyncKeyState(win32con.VK_F12) & 0x8000:
        raise KeyboardInterrupt("使用者按下 F12 中止腳本")


def _sleep_interruptible(seconds: float) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        _check_abort()
        time.sleep(min(0.05, max(0.0, deadline - time.monotonic())))


def find_main_window() -> tuple[int, int]:
    """Return (hwnd, pid) for the visible IT RPA Suite main TkTopLevel window."""
    matches: list[tuple[int, int]] = []

    def _cb(hwnd: int, _param: object) -> bool:
        if not win32gui.IsWindowVisible(hwnd):
            return True
        if win32gui.GetClassName(hwnd) != "TkTopLevel":
            return True
        title = win32gui.GetWindowText(hwnd)
        if title.startswith("IT RPA Suite"):
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            matches.append((hwnd, pid))
        return True

    win32gui.EnumWindows(_cb, None)
    if not matches:
        raise RuntimeError(
            "找不到執行中的 IT RPA Suite 視窗，請先開啟程式並停留在員工離職清點畫面。"
        )
    return matches[0]


def bring_to_front(hwnd: int) -> None:
    """Restore if minimized and bring window to the foreground."""
    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    try:
        win32gui.SetForegroundWindow(hwnd)
    except win32gui.error:
        win32api.keybd_event(win32con.VK_MENU, 0, 0, 0)
        try:
            win32gui.SetForegroundWindow(hwnd)
        except win32gui.error:
            pass
        finally:
            win32api.keybd_event(win32con.VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)
    time.sleep(0.15)


def smooth_move(target_x: int, target_y: int, duration: float = 0.35) -> None:
    """Move cursor smoothly to (target_x, target_y) with cubic ease-in-out."""
    start_x, start_y = win32api.GetCursorPos()
    steps = max(12, int(duration * 60))
    step_sleep = duration / steps

    for i in range(1, steps + 1):
        _check_abort()
        t = i / steps
        eased = 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2
        x = round(start_x + (target_x - start_x) * eased)
        y = round(start_y + (target_y - start_y) * eased)
        win32api.SetCursorPos((x, y))
        time.sleep(step_sleep)


def click_point(x: int, y: int, move_duration: float = 0.35) -> None:
    """Smoothly move to (x, y) and left-click."""
    smooth_move(x, y, duration=move_duration)
    time.sleep(0.04)
    _check_abort()
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    time.sleep(0.03)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)


def resolve_offboarding_run_button(main_hwnd: int) -> int:
    """Resolve the '執行離職清點' primary button inside OnboardingView."""
    top_children = _get_direct_children(main_hwnd)
    if not top_children:
        raise RuntimeError("找不到主視窗子元件（TkChild client wrapper）")

    root_client = top_children[0] if len(top_children) == 1 else main_hwnd
    root_children = _get_direct_children(root_client)
    if not root_children:
        raise RuntimeError("找不到 application_frame")

    app_frame = max(root_children, key=lambda h: _rect_area(win32gui.GetWindowRect(h)))
    app_children = _get_direct_children(app_frame)
    if len(app_children) < 2:
        raise RuntimeError("找不到 content_frame")

    content_frame = max(app_children, key=lambda h: win32gui.GetWindowRect(h)[0])

    # content_frame -> OnboardingView -> wrapper -> inner content_frame
    node = content_frame
    for label in ("OnboardingView", "wrapper", "inner content_frame"):
        kids = _get_direct_children(node, visible_only=True)
        if not kids:
            raise RuntimeError(f"找不到 {label}，請確認目前停留在「員工離職清點」畫面")
        node = kids[0]

    # inner content_frame children sorted top-to-bottom:
    # [0]=title_label, [1]=selector_frame, [2]=form_container, [3]=status_label
    sections = sorted(
        _get_direct_children(node, visible_only=True),
        key=lambda h: win32gui.GetWindowRect(h)[1],
    )
    if len(sections) < 3:
        raise RuntimeError("找不到表單區塊，請確認目前停留在「員工離職清點」畫面")

    form_container = sections[2]
    visible_forms = _get_direct_children(form_container, visible_only=True)
    if not visible_forms:
        raise RuntimeError("找不到可見的離職清點表單")
    offboarding_frame = visible_forms[0]

    # offboarding_frame children sorted top-to-bottom: bottom-most is btn_frame
    form_rows = sorted(
        _get_direct_children(offboarding_frame, visible_only=True),
        key=lambda h: win32gui.GetWindowRect(h)[1],
    )
    if not form_rows:
        raise RuntimeError("找不到離職清點按鈕列")
    btn_frame = form_rows[-1]

    # btn_frame children sorted left-to-right: [0]=填入範例資料, [1]=執行離職清點
    buttons = sorted(
        _get_direct_children(btn_frame, visible_only=True),
        key=lambda h: win32gui.GetWindowRect(h)[0],
    )
    if len(buttons) < 2:
        raise RuntimeError("找不到「執行離職清點」按鈕")
    return buttons[-1]


def trigger_mock_call_in_background(caller_ext: str | None, auto_close_ms: int) -> None:
    """Spawn the standalone mock incoming call window without touching ITRPASuite UI."""
    root = tk.Tk()
    root.withdraw()
    setattr(root, "scale_factor", 1.5)
    try:
        root.tk.call("tk", "scaling", 1.6)
    except tk.TclError:
        pass

    win = spawn_mock_incoming_call(
        root,
        caller_ext=caller_ext,
        auto_close_ms=auto_close_ms,
    )
    print(f"[CALL] 已在後台觸發模擬來電視窗：{win.title()}")

    def _on_destroy(event: tk.Event[tk.Misc]) -> None:
        if event.widget is win:
            root.quit()

    win.bind("<Destroy>", _on_destroy)
    try:
        root.mainloop()
    finally:
        try:
            root.destroy()
        except tk.TclError:
            pass


def run_demo(
    delay: float,
    move_duration: float,
    caller_ext: str | None,
    auto_close_ms: int,
) -> None:
    enable_dpi_awareness()
    main_hwnd, pid = find_main_window()
    print(f"[ATTACH] 已偵測到視窗：{win32gui.GetWindowText(main_hwnd)} (PID={pid})")
    bring_to_front(main_hwnd)

    # 1. 點擊「執行離職清點」
    run_btn_hwnd = resolve_offboarding_run_button(main_hwnd)
    x, y = _rect_center(win32gui.GetWindowRect(run_btn_hwnd))
    print("[CLICK] 執行離職清點")
    click_point(x, y, move_duration=move_duration)

    # 2. 等待指定秒數（預設 8 秒）
    print(f"[WAIT] 等待 {delay:.1f} 秒後於後台觸發模擬來電（過程中可按 F12 隨時中止）...")
    _sleep_interruptible(delay)

    # 3. 後台直接觸發模擬來電（不切回主視窗、不點擊 UI）
    trigger_mock_call_in_background(caller_ext=caller_ext, auto_close_ms=auto_close_ms)
    print("[DONE] 執行完成！")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Click '執行離職清點', wait 8 seconds, then trigger a mock incoming call in the background."
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=8.0,
        help="Seconds to wait after clicking '執行離職清點' (default: 8.0)",
    )
    parser.add_argument(
        "--ext",
        default=None,
        help="Optional caller extension to simulate (default: 50211)",
    )
    parser.add_argument(
        "--auto-close-ms",
        type=int,
        default=9000,
        help="Milliseconds before the mock call window auto-closes (default: 9000)",
    )
    parser.add_argument(
        "--move-duration",
        type=float,
        default=0.35,
        help="Smooth mouse movement duration in seconds (default: 0.35)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        run_demo(
            delay=args.delay,
            move_duration=args.move_duration,
            caller_ext=args.ext,
            auto_close_ms=args.auto_close_ms,
        )
        return 0
    except KeyboardInterrupt as exc:
        print(f"\n[ABORT] {exc}")
        return 130
    except Exception as exc:
        print(f"\n[ERROR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
