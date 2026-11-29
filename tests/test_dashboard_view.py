"""GUI unit tests for DashboardView scrollable 3.5-card feature groups."""

from __future__ import annotations

import tkinter as tk
from types import SimpleNamespace
from typing import Any

import pytest

from it_rpa_suite.app.theme import ThemeManager, scale
from it_rpa_suite.app.widgets import ModernScrollbar
from it_rpa_suite.features.dashboard.view import DashboardView


def _make_dummy_app(theme: ThemeManager) -> Any:
    return SimpleNamespace(
        colors=theme.colors,
        scale_factor=theme.scale_factor,
        is_dark_mode=theme.is_dark_mode,
        feature_usage_stats={
            "this_month_saved_minutes": 120,
            "last_month_saved_minutes": 95,
            "this_month_tickets": 18,
            "last_month_tickets": 14,
        },
        refresh_usage_stats=lambda: {},
        show_asset_loan=lambda: None,
        show_onboarding=lambda: None,
        show_nac_access=lambda: None,
        show_batch_notify=lambda: None,
        show_ticket_helper=lambda: None,
        show_toolbox=lambda: None,
        trigger_mock_call=lambda: None,
        show_credentials=lambda: None,
        run_updater=lambda: None,
    )


@pytest.mark.gui
def test_dashboard_shows_3_5_cards_with_modern_scrollbar_for_all_three_groups(
    tk_root: tk.Tk,
) -> None:
    sf = 1.0
    theme = ThemeManager(is_dark_mode=False, initial_scale=sf)
    theme.apply_styles(tk_root)
    app = _make_dummy_app(theme)

    win_w = scale(theme.BASE_WIDTH, sf)
    win_h = scale(theme.BASE_HEIGHT, sf)
    tk_root.geometry(f"{win_w}x{win_h}")
    tk_root.deiconify()

    view = DashboardView(tk_root, app)
    view.pack(fill="both", expand=True)
    tk_root.update()

    assert len(view._feature_groups) == 3
    for group in view._feature_groups:
        assert isinstance(group.scrollbar, ModernScrollbar)

    group_basic, group_advanced, group_system = view._feature_groups
    assert len(group_basic.cards) == 4
    assert len(group_advanced.cards) == 3
    assert len(group_system.cards) == 2

    # Viewport height targets exactly 3.5 card slots.
    card_h = group_basic.cards[0].winfo_reqheight()
    card_pady = view.s(5)
    expected_viewport = round(3.5 * (card_h + card_pady * 2))
    assert view._target_viewport_height == expected_viewport
    for group in view._feature_groups:
        assert group.canvas.winfo_height() == pytest.approx(expected_viewport, abs=2)

    # Group 0 (4 cards > 3.5) overflows and shows ModernScrollbar with ~7/8 visible ratio.
    assert group_basic.scrollbar.winfo_ismapped() == 1
    first, last = group_basic.canvas.yview()
    assert first == pytest.approx(0.0, abs=0.01)
    assert last == pytest.approx(3.5 / 4.0, abs=0.03)

    # Groups 1 (3 cards) and 2 (2 cards) fit inside 3.5 cards so scrollbars stay hidden.
    assert group_advanced.scrollbar.winfo_ismapped() == 0
    assert group_system.scrollbar.winfo_ismapped() == 0

    # Mousewheel scrolls Group 0 downward to reveal the 4th card.
    wheel_down = SimpleNamespace(delta=-120)
    assert view._on_group_mousewheel(group_basic, wheel_down) == "break"
    tk_root.update_idletasks()
    scrolled_first, scrolled_last = group_basic.canvas.yview()
    assert scrolled_first > 0.0
    assert scrolled_last > last

    # Non-overflowing groups ignore mousewheel without drifting.
    assert view._on_group_mousewheel(group_advanced, wheel_down) == "break"
    assert group_advanced.canvas.yview()[0] == pytest.approx(0.0, abs=0.01)


@pytest.mark.gui
def test_dashboard_all_three_groups_activate_scrollbar_when_overflowing(
    tk_root: tk.Tk,
) -> None:
    sf = 1.0
    theme = ThemeManager(is_dark_mode=True, initial_scale=sf)
    theme.apply_styles(tk_root)
    app = _make_dummy_app(theme)

    win_w = scale(theme.BASE_WIDTH, sf)
    win_h = scale(theme.BASE_HEIGHT, sf)
    tk_root.geometry(f"{win_w}x{win_h}")
    tk_root.deiconify()

    view = DashboardView(tk_root, app)
    view.pack(fill="both", expand=True)
    tk_root.update()

    # Scrollbar aligns with TicketHelperView card list styling across themes.
    for group in view._feature_groups:
        assert group.scrollbar.cget("background") == theme.colors["surface_soft"]
        assert group.scrollbar.thumb_color == theme.colors["border"]
        assert group.scrollbar.thumb_hover_color == theme.colors["text_muted"]

    # Add extra cards into Groups 1 and 2 to verify all 3 groups share auto-scrollbar behavior.
    for group in view._feature_groups[1:]:
        for idx in range(3):
            card = view._add_feature_button(
                group.cards_frame,
                f"擴充功能 {idx + 1}",
                "測試捲動條顯示",
                lambda: None,
            )
            group.cards.append(card)
        view._bind_mousewheel_recursive(group.frame, group)

    tk_root.update()
    for group in view._feature_groups:
        assert group.scrollbar.winfo_ismapped() == 1
        assert group.canvas.yview()[1] < 1.0
