"""Automated UI showcase script for ITRPASuite.exe.

Walks through the left sidebar items in the current theme (up to 系統憑證設定),
clicks the top-left sun/moon icon to switch theme, walks through the sidebar
items again including 檢查更新, and clicks "立即更新" on the update dialog.

Usage:
    uv run python scripts/demo_ui_showcase.py
    uv run python scripts/demo_ui_showcase.py --move-duration 0.25
"""

from __future__ import annotations

import argparse
import ctypes
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import win32api
import win32con
import win32gui
import win32process

# Exact top-to-bottom index of every direct child packed inside MainSidebar.menu_frame.
SIDEBAR_ITEM_INDEX: dict[str, int] = {
    "首頁總覽": 1,
    "設備借用歸還": 2,
    "員工入職離職": 3,
    "網路權限開通": 4,
    "批量信件通知": 5,
    "IT服務台開單": 7,
    "個人自訂工具箱": 8,
    "觸發模擬來電": 9,
    "系統憑證設定": 11,
    "檢查更新": 12,
}

FIRST_ROUND_ORDER: tuple[str, ...] = (
    "設備借用歸還",
    "員工入職離職",
    "網路權限開通",
    "批量信件通知",
    "IT服務台開單",
    "個人自訂工具箱",
    "系統憑證設定",
)

SECOND_ROUND_ORDER: tuple[str, ...] = (
    *FIRST_ROUND_ORDER,
    "檢查更新",
)

Rect = tuple[int, int, int, int]


@dataclass(frozen=True)
class SidebarHandles:
    """Resolved Win32 HWNDs for the current MainSidebar instance."""

    brand_logo: int
    menu_canvas: int
    menu_frame: int
    menu_items: dict[str, int]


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


def _get_direct_children(parent_hwnd: int) -> list[int]:
    children: list[int] = []

    def _cb(hwnd: int, _param: object) -> bool:
        if win32gui.GetParent(hwnd) == parent_hwnd:
            children.append(hwnd)
        return True

    try:
        win32gui.EnumChildWindows(parent_hwnd, _cb, None)
    except win32gui.error:
        pass
    return children


def find_main_window() -> tuple[int, int] | None:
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
    return matches[0] if matches else None


def launch_or_attach(exe_path: Path, slow_mo_ms: int, timeout: float = 20.0) -> tuple[int, int]:
    """Attach to an existing IT RPA Suite window or launch ITRPASuite.exe."""
    existing = find_main_window()
    if existing is not None:
        hwnd, pid = existing
        print(f"[ATTACH] 已偵測到執行中的視窗：{win32gui.GetWindowText(hwnd)} (PID={pid})")
        return hwnd, pid

    if not exe_path.is_file():
        raise FileNotFoundError(f"找不到執行檔：{exe_path}")

    env = os.environ.copy()
    env.setdefault("IT_SUITE_SANDBOX_MODE", "true")
    env.setdefault("IT_SUITE_SLOW_MO", str(slow_mo_ms))

    print(f"[LAUNCH] 正在啟動 {exe_path} ...")
    subprocess.Popen([str(exe_path)], cwd=str(exe_path.parent), env=env)

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        found = find_main_window()
        if found is not None:
            hwnd, pid = found
            print(f"[READY] 視窗已就緒：{win32gui.GetWindowText(hwnd)} (PID={pid})")
            time.sleep(1.0)
            return hwnd, pid
        time.sleep(0.25)

    raise TimeoutError(f"等待 {exe_path.name} 主視窗啟動逾時（{timeout:.0f}s）")


def bring_to_front(hwnd: int) -> None:
    """Restore if minimized and bring window to the foreground."""
    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    try:
        win32gui.SetForegroundWindow(hwnd)
    except win32gui.error:
        # Windows foreground lock fallback
        win32api.keybd_event(win32con.VK_MENU, 0, 0, 0)
        try:
            win32gui.SetForegroundWindow(hwnd)
        except win32gui.error:
            pass
        finally:
            win32api.keybd_event(win32con.VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)
    time.sleep(0.25)


def resolve_sidebar_handles(main_hwnd: int) -> SidebarHandles:
    """Resolve brand logo, menu canvas, menu frame, and sidebar item HWNDs."""
    top_children = _get_direct_children(main_hwnd)
    if not top_children:
        raise RuntimeError("找不到主視窗子元件（TkChild client wrapper）")

    # On Windows, Tkinter's TkTopLevel wraps the client area in a single TkChild (root.winfo_id()).
    root_client = top_children[0] if len(top_children) == 1 else main_hwnd
    root_children = _get_direct_children(root_client)
    if not root_children:
        raise RuntimeError("找不到主視窗子元件（application_frame）")

    # application_frame is the largest direct child of root_client (above status_bar).
    app_frame = max(root_children, key=lambda h: _rect_area(win32gui.GetWindowRect(h)))

    app_children = _get_direct_children(app_frame)
    if len(app_children) < 2:
        raise RuntimeError("找不到 sidebar 容器")

    # sidebar is the left-most direct child of application_frame.
    sidebar = min(app_children, key=lambda h: win32gui.GetWindowRect(h)[0])

    sidebar_children = sorted(
        _get_direct_children(sidebar),
        key=lambda h: win32gui.GetWindowRect(h)[1],
    )
    if len(sidebar_children) < 3:
        raise RuntimeError(f"sidebar 子區塊數量異常：{len(sidebar_children)}")

    brand_frame = sidebar_children[0]
    menu_container = sidebar_children[1]

    brand_children = _get_direct_children(brand_frame)
    brand_logo = brand_children[0] if brand_children else brand_frame

    menu_container_children = _get_direct_children(menu_container)
    if not menu_container_children:
        raise RuntimeError("找不到 sidebar menu_canvas")

    # menu_canvas is the widest child inside menu_container (beside ModernScrollbar).
    menu_canvas = max(
        menu_container_children,
        key=lambda h: win32gui.GetWindowRect(h)[2] - win32gui.GetWindowRect(h)[0],
    )

    canvas_children = _get_direct_children(menu_canvas)
    if not canvas_children:
        raise RuntimeError("找不到 sidebar menu_frame")
    menu_frame = canvas_children[0]

    # Direct children of menu_frame are packed top-to-bottom; sort by top coordinate.
    packed_children = sorted(
        _get_direct_children(menu_frame),
        key=lambda h: win32gui.GetWindowRect(h)[1],
    )
    expected_min = max(SIDEBAR_ITEM_INDEX.values()) + 1
    if len(packed_children) < expected_min:
        raise RuntimeError(
            f"sidebar 選單項目數量不足：偵測到 {len(packed_children)} 個，預期至少 {expected_min} 個"
        )

    menu_items = {name: packed_children[idx] for name, idx in SIDEBAR_ITEM_INDEX.items()}
    return SidebarHandles(
        brand_logo=brand_logo,
        menu_canvas=menu_canvas,
        menu_frame=menu_frame,
        menu_items=menu_items,
    )


def _check_abort() -> None:
    """Abort immediately if the user presses F12."""
    if win32api.GetAsyncKeyState(win32con.VK_F12) & 0x8000:
        raise KeyboardInterrupt("使用者按下 F12 中止展示腳本")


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


def click_point(x: int, y: int, move_duration: float = 0.35, hover_pause: float = 0.04) -> None:
    """Smoothly move to (x, y), pause briefly for hover feedback, and left-click."""
    smooth_move(x, y, duration=move_duration)
    if hover_pause > 0:
        time.sleep(hover_pause)
    _check_abort()
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    time.sleep(0.03)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)


def ensure_sidebar_item_visible(
    menu_canvas: int,
    item_hwnd: int,
    move_duration: float = 0.25,
    max_scrolls: int = 30,
) -> Rect:
    """Scroll sidebar menu_canvas with the mouse wheel until item_hwnd is visible."""
    canvas_rect = win32gui.GetWindowRect(menu_canvas)
    item_rect = win32gui.GetWindowRect(item_hwnd)

    if item_rect[1] >= canvas_rect[1] and item_rect[3] <= canvas_rect[3]:
        return item_rect

    # Ensure cursor is inside menu_canvas so <MouseWheel> events route to MainSidebar.
    cur_x, cur_y = win32api.GetCursorPos()
    if not (
        canvas_rect[0] <= cur_x <= canvas_rect[2] and canvas_rect[1] <= cur_y <= canvas_rect[3]
    ):
        cx, cy = _rect_center(canvas_rect)
        smooth_move(cx, cy, duration=move_duration)

    unchanged_ticks = 0
    for _ in range(max_scrolls):
        _check_abort()
        canvas_rect = win32gui.GetWindowRect(menu_canvas)
        prev_rect = win32gui.GetWindowRect(item_hwnd)

        if prev_rect[1] >= canvas_rect[1] and prev_rect[3] <= canvas_rect[3]:
            return prev_rect

        # Negative wheel delta scrolls down; positive scrolls up.
        wheel_delta = -120 if prev_rect[3] > canvas_rect[3] else 120
        win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL, 0, 0, wheel_delta, 0)
        time.sleep(0.06)

        new_rect = win32gui.GetWindowRect(item_hwnd)
        if new_rect[1] >= canvas_rect[1] and new_rect[3] <= canvas_rect[3]:
            return new_rect

        if new_rect == prev_rect:
            unchanged_ticks += 1
            _, center_y = _rect_center(new_rect)
            center_visible = canvas_rect[1] + 4 <= center_y <= canvas_rect[3] - 4
            # If the button center is already visible and stopped moving, we hit the scroll limit.
            # If it's still off-screen, allow several retries in case the previous view was busy rendering.
            if (center_visible and unchanged_ticks >= 2) or unchanged_ticks >= 8:
                return new_rect
        else:
            unchanged_ticks = 0

    return win32gui.GetWindowRect(item_hwnd)


def click_sidebar_item(
    main_hwnd: int,
    item_name: str,
    move_duration: float,
) -> None:
    """Scroll to and click a sidebar item by its display name."""
    handles = resolve_sidebar_handles(main_hwnd)
    item_hwnd = handles.menu_items[item_name]
    item_rect = ensure_sidebar_item_visible(
        handles.menu_canvas,
        item_hwnd,
        move_duration=min(0.2, move_duration),
    )
    x, y = _rect_center(item_rect)
    print(f"[CLICK] 左側選單 -> {item_name}")
    click_point(x, y, move_duration=move_duration)


def click_theme_toggle(main_hwnd: int, move_duration: float) -> None:
    """Click the top-left sun/moon brand logo to toggle light/dark theme."""
    handles = resolve_sidebar_handles(main_hwnd)
    old_logo = handles.brand_logo
    logo_rect = win32gui.GetWindowRect(old_logo)
    x, y = _rect_center(logo_rect)
    print("[CLICK] 左上角主題圖示（太陽 / 月亮）")
    click_point(x, y, move_duration=move_duration)

    # Wait just until MainWindow.toggle_theme() finishes rebuilding the sidebar.
    deadline = time.monotonic() + 2.0
    while time.monotonic() < deadline:
        _check_abort()
        try:
            new_handles = resolve_sidebar_handles(main_hwnd)
            if new_handles.brand_logo != old_logo:
                break
        except RuntimeError:
            pass
        time.sleep(0.03)


def _find_active_dialog(main_hwnd: int, pid: int) -> tuple[int, str] | None:
    """Find an open modal dialog (#32770 messagebox or TkTopLevel confirm dialog)."""
    found: list[tuple[int, str]] = []

    def _cb(hwnd: int, _param: object) -> bool:
        if hwnd == main_hwnd or not win32gui.IsWindowVisible(hwnd):
            return True
        _, win_pid = win32process.GetWindowThreadProcessId(hwnd)
        if win_pid != pid:
            return True
        cls = win32gui.GetClassName(hwnd)
        if cls in ("#32770", "TkTopLevel"):
            found.append((hwnd, cls))
        return True

    win32gui.EnumWindows(_cb, None)
    return found[0] if found else None


def _find_native_ok_button(dialog_hwnd: int) -> int | None:
    """Find the '確定' / 'OK' button inside a Win32 #32770 messagebox."""
    buttons: list[tuple[int, str]] = []
    for child in _get_direct_children(dialog_hwnd):
        if win32gui.GetClassName(child) == "Button" and win32gui.IsWindowVisible(child):
            buttons.append((child, win32gui.GetWindowText(child).strip()))

    for hwnd, text in buttons:
        if any(keyword in text for keyword in ("確定", "OK", "是", "Yes")):
            return hwnd
    return buttons[0][0] if buttons else None


def _find_tk_confirm_button(dialog_hwnd: int) -> int | None:
    """Find the left primary confirm button ('立即更新') in show_confirm_dialog()."""
    buttons: list[int] = []

    def _cb(hwnd: int, _param: object) -> bool:
        if win32gui.GetClassName(hwnd) == "Button" and win32gui.IsWindowVisible(hwnd):
            buttons.append(hwnd)
        return True

    try:
        win32gui.EnumChildWindows(dialog_hwnd, _cb, None)
    except win32gui.error:
        pass

    if not buttons:
        return None
    buttons.sort(key=lambda h: win32gui.GetWindowRect(h)[0])
    return buttons[0]


def click_update_dialog(
    main_hwnd: int,
    pid: int,
    expected_label: str,
    move_duration: float,
    timeout: float = 10.0,
) -> None:
    """Wait for the update-check dialog and click '確定' or '立即更新'."""
    print(f"[WAIT] 等待「檢查更新」彈窗（目標按鈕：{expected_label}）...")
    deadline = time.monotonic() + timeout
    dialog_info: tuple[int, str] | None = None

    while time.monotonic() < deadline:
        _check_abort()
        dialog_info = _find_active_dialog(main_hwnd, pid)
        if dialog_info is not None:
            break
        time.sleep(0.05)

    if dialog_info is None:
        raise TimeoutError(f"等待「檢查更新」彈窗逾時（{timeout:.0f}s）")

    dialog_hwnd, dialog_cls = dialog_info
    dialog_title = win32gui.GetWindowText(dialog_hwnd)
    print(f"[DIALOG] 偵測到彈窗：「{dialog_title}」({dialog_cls})")

    if dialog_cls == "#32770":
        btn_hwnd = _find_native_ok_button(dialog_hwnd)
    else:
        btn_hwnd = _find_tk_confirm_button(dialog_hwnd)

    if btn_hwnd is None:
        raise RuntimeError(f"在彈窗「{dialog_title}」中找不到「{expected_label}」按鈕")

    x, y = _rect_center(win32gui.GetWindowRect(btn_hwnd))
    print(f"[CLICK] 彈窗按鈕 -> {expected_label}")
    click_point(x, y, move_duration=move_duration)


def run_showcase(args: argparse.Namespace) -> None:
    """Execute the full two-pass UI showcase sequence."""
    enable_dpi_awareness()
    main_hwnd, pid = launch_or_attach(Path(args.exe), slow_mo_ms=args.slow_mo)
    bring_to_front(main_hwnd)
    print("[INFO] 開始自動展示（過程中可按 F12 隨時中止）...")

    # 第一輪：依序點擊左側 Sidebar（到「系統憑證設定」為止）
    print("\n=== 第一輪：淺色／目前主題巡覽 ===")
    for item_name in FIRST_ROUND_ORDER:
        click_sidebar_item(
            main_hwnd,
            item_name,
            move_duration=args.move_duration,
        )

    # 切換主題：點擊左上角的太陽
    print("\n=== 切換主題 ===")
    click_theme_toggle(main_hwnd, move_duration=args.move_duration)

    # 第二輪：依序點擊左側 Sidebar -> 檢查更新 -> 彈窗中的「立即更新」
    print("\n=== 第二輪：切換主題後巡覽 ===")
    for item_name in SECOND_ROUND_ORDER:
        click_sidebar_item(
            main_hwnd,
            item_name,
            move_duration=args.move_duration,
        )
    click_update_dialog(
        main_hwnd,
        pid,
        expected_label="立即更新",
        move_duration=args.move_duration,
    )

    print("\n[DONE] UI 展示流程執行完成！")


def parse_args() -> argparse.Namespace:
    repo_root = Path(__file__).resolve().parent.parent
    default_exe = repo_root / "ITRPASuite" / "ITRPASuite.exe"

    parser = argparse.ArgumentParser(description="Automated UI showcase for ITRPASuite.exe")
    parser.add_argument(
        "--exe",
        default=str(default_exe),
        help="Path to ITRPASuite.exe (used if the app is not already running)",
    )
    parser.add_argument(
        "--slow-mo",
        type=int,
        default=300,
        help="IT_SUITE_SLOW_MO value when launching the exe (default: 300)",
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
        run_showcase(args)
        return 0
    except KeyboardInterrupt as exc:
        print(f"\n[ABORT] {exc}")
        return 130
    except Exception as exc:
        print(f"\n[ERROR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
