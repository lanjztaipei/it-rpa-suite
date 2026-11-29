"""Dashboard overview view displaying efficiency statistics and feature navigation cards."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass
from tkinter import ttk
from typing import Any

from it_rpa_suite.app.theme import FONT_FAMILY, scale
from it_rpa_suite.app.widgets import ModernScrollbar


@dataclass
class _FeatureGroupWidgets:
    """Widget references for a single scrollable feature navigation group."""

    title: str
    frame: tk.Frame
    title_label: tk.Label
    scroll_container: tk.Frame
    canvas: tk.Canvas
    scrollbar: ModernScrollbar
    cards_frame: tk.Frame
    window_id: int
    cards: list[tk.Frame]


class DashboardView(ttk.Frame):
    """Home dashboard with 2 merged monthly KPI cards and 3 scrollable feature groups."""

    MAX_VISIBLE_FEATURE_CARDS: float = 3.5

    STATISTICS = (
        (
            "本月節省時間",
            "this_month_saved_minutes",
            "上月節省",
            "last_month_saved_minutes",
            "分鐘",
            "#16A36A",
        ),
        (
            "本月完成開單",
            "this_month_tickets",
            "上月開單",
            "last_month_tickets",
            "件",
            "#E79A24",
        ),
    )

    FEATURE_GROUPS = (
        (
            "基礎作業",
            (
                ("設備借用歸還", "本專案的起源", "show_asset_loan"),
                ("員工入職離職", "鉤子功能（Hook Feature）", "show_onboarding"),
                ("網路權限開通", "老式 frameset 網站", "show_nac_access"),
                ("批量信件通知", "Excel 報表分析與寄信", "show_batch_notify"),
            ),
        ),
        (
            "進階工具",
            (
                ("IT 服務台開單", "模板管理介面", "show_ticket_helper"),
                ("個人自訂工具箱", "快速開發小工具", "show_toolbox"),
                ("📞 觸發模擬來電", "Windows 訊息偵測與通知", "trigger_mock_call"),
            ),
        ),
        (
            "系統設定",
            (
                ("系統憑證設定", "敏感資訊 DPAPI 加密", "show_credentials"),
                ("檢查更新", "三階段安全更新程序", "run_updater"),
            ),
        ),
    )

    def __init__(self, parent: tk.Misc, app: Any) -> None:
        super().__init__(parent, style="Content.TFrame")
        self.app = app
        self.colors: dict[str, str] = app.colors
        self.sf: float = float(app.scale_factor)

        if hasattr(self.app, "refresh_usage_stats"):
            self.app.refresh_usage_stats()

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self._build_main_content()

    def s(self, value: float) -> int:
        return scale(value, self.sf)

    def _build_main_content(self) -> None:
        content = ttk.Frame(
            self,
            style="Content.TFrame",
            padding=(self.s(30), self.s(24), self.s(30), self.s(28)),
        )
        content.grid(row=0, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(2, weight=1)

        self._build_header(content)
        self._build_statistics(content)
        self._build_feature_buttons(content)

    def _build_header(self, parent: ttk.Frame) -> None:
        header = ttk.Frame(parent, style="Content.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, self.s(22)))
        header.columnconfigure(0, weight=1)

        box = ttk.Frame(header, style="Content.TFrame")
        box.grid(row=0, column=0)
        ttk.Label(box, text="IT 自動化工作區", style="Title.TLabel", anchor="center").pack(
            anchor="center"
        )

    def _build_statistics(self, parent: ttk.Frame) -> None:
        section = ttk.Frame(parent, style="Content.TFrame")
        section.grid(row=1, column=0, sticky="ew", pady=(0, self.s(22)))
        total_cols = len(self.STATISTICS)
        ttk.Label(section, text="效率統計", style="SectionTitle.TLabel").grid(
            row=0, column=0, columnspan=total_cols, sticky="w", pady=(0, self.s(12))
        )

        stats = getattr(self.app, "feature_usage_stats", {}) or {}
        for column in range(total_cols):
            section.columnconfigure(column, weight=1, uniform="statistics")

        for column, (
            label,
            stat_key,
            last_label,
            last_stat_key,
            unit,
            color,
        ) in enumerate(self.STATISTICS):
            value = stats.get(stat_key, 0)
            last_value = stats.get(last_stat_key, 0)
            self._create_stat_card(
                section,
                column,
                label,
                value,
                last_label,
                last_value,
                unit,
                color,
            )

    def _create_stat_card(
        self,
        parent: ttk.Frame,
        column: int,
        label: str,
        value: int | float,
        last_label: str,
        last_value: int | float,
        unit: str,
        accent_color: str,
    ) -> None:
        total_cols = len(self.STATISTICS)
        card = tk.Frame(
            parent,
            background=self.colors["surface"],
            highlightbackground=self.colors["border"],
            highlightthickness=1,
        )
        card.grid(
            row=1,
            column=column,
            sticky="nsew",
            padx=(
                0 if column == 0 else self.s(7),
                0 if column == total_cols - 1 else self.s(7),
            ),
        )
        tk.Frame(card, background=accent_color, width=self.s(4)).pack(side="left", fill="y")
        body = tk.Frame(
            card,
            background=self.colors["surface"],
            padx=self.s(16),
            pady=self.s(15),
        )
        body.pack(side="left", fill="both", expand=True)

        tk.Label(
            body,
            text=label,
            font=(FONT_FAMILY, self.s(9)),
            foreground=self.colors["text_secondary"],
            background=self.colors["surface"],
        ).pack(anchor="w")

        value_row = tk.Frame(body, background=self.colors["surface"])
        value_row.pack(fill="x", pady=(self.s(8), 0))
        tk.Label(
            value_row,
            text=str(value),
            font=(FONT_FAMILY, self.s(22), "bold"),
            foreground=self.colors["text"],
            background=self.colors["surface"],
        ).pack(side="left")
        tk.Label(
            value_row,
            text=unit,
            font=(FONT_FAMILY, self.s(9)),
            foreground=self.colors["text_muted"],
            background=self.colors["surface"],
        ).pack(side="left", padx=(self.s(6), 0), pady=(self.s(9), 0))
        tk.Label(
            value_row,
            text=f"{last_label}：{last_value} {unit}",
            font=(FONT_FAMILY, self.s(9)),
            foreground=self.colors["text_muted"],
            background=self.colors["surface"],
        ).pack(side="right", pady=(self.s(9), 0))

    def _build_feature_buttons(self, parent: ttk.Frame) -> None:
        section = ttk.Frame(parent, style="Content.TFrame")
        section.grid(row=2, column=0, sticky="nsew")
        for column in range(3):
            section.columnconfigure(column, weight=1, uniform="feature_groups")

        self._feature_section = section
        self._feature_groups: list[_FeatureGroupWidgets] = []
        self._feature_section_title = ttk.Label(
            section, text="常用功能", style="SectionTitle.TLabel"
        )
        self._feature_section_title.grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, self.s(12))
        )

        card_pady = self.s(5)
        for column, (title, features) in enumerate(self.FEATURE_GROUPS):
            group = self._create_feature_group(section, title, column)
            for feature_title, description, method_name in features:
                command = getattr(self.app, method_name, None)
                if callable(command):
                    card = self._add_feature_button(
                        group.cards_frame,
                        feature_title,
                        description,
                        command,
                        pady=card_pady,
                    )
                    group.cards.append(card)
            self._bind_mousewheel_recursive(group.frame, group)
            self._feature_groups.append(group)

        self._card_pady = card_pady
        self._target_viewport_height = self.s(280)
        self._min_viewport_height = self.s(120)
        self._current_viewport_height = 0

        self._sync_target_viewport_height()
        if self._current_viewport_height == 0:
            self._current_viewport_height = self._target_viewport_height
            for group in self._feature_groups:
                group.canvas.configure(height=self._current_viewport_height)
        section.bind("<Configure>", self._on_feature_section_configure, add="+")
        self.after_idle(self._refresh_all_feature_groups)

    def _sync_target_viewport_height(self) -> None:
        try:
            if not self.winfo_exists():
                return
            self._feature_section.update_idletasks()
            card_heights = [
                card.winfo_reqheight()
                for group in self._feature_groups
                for card in group.cards
                if card.winfo_exists()
            ]
        except tk.TclError:
            return

        card_height = max(card_heights, default=0)
        if card_height <= 1:
            return

        card_slot_height = card_height + self._card_pady * 2
        target_height = round(self.MAX_VISIBLE_FEATURE_CARDS * card_slot_height)
        self._target_viewport_height = target_height
        self._min_viewport_height = max(card_slot_height, self.s(120))
        if self._current_viewport_height != target_height:
            self._current_viewport_height = target_height
            for group in self._feature_groups:
                try:
                    group.canvas.configure(height=target_height)
                except tk.TclError:
                    pass

    def _create_feature_group(
        self, parent: ttk.Frame, title: str, column: int
    ) -> _FeatureGroupWidgets:
        surface_soft = self.colors["surface_soft"]
        is_dark = bool(getattr(self.app, "is_dark_mode", False))
        thumb_color = "#46556D" if is_dark else self.colors["text_muted"]
        thumb_hover_color = "#70819B" if is_dark else self.colors["text_secondary"]

        frame = tk.Frame(
            parent,
            background=surface_soft,
            highlightbackground=self.colors["border"],
            highlightthickness=1,
        )
        frame.grid(
            row=1,
            column=column,
            sticky="nsew",
            padx=(
                0 if column == 0 else self.s(7),
                0 if column == 2 else self.s(7),
            ),
        )
        title_label = tk.Label(
            frame,
            text=title,
            font=(FONT_FAMILY, self.s(10), "bold"),
            foreground=self.colors["text_secondary"],
            background=surface_soft,
        )
        title_label.pack(
            fill="x",
            anchor="w",
            padx=self.s(16),
            pady=(self.s(12), self.s(8)),
        )

        scroll_container = tk.Frame(frame, background=surface_soft)
        scroll_container.pack(fill="both", expand=True, pady=(0, self.s(12)))
        scroll_container.columnconfigure(0, weight=1)
        scroll_container.rowconfigure(0, weight=1)

        canvas = tk.Canvas(
            scroll_container,
            background=surface_soft,
            highlightthickness=0,
            borderwidth=0,
            relief="flat",
            bd=0,
            width=1,
        )
        canvas.grid(row=0, column=0, sticky="nsew", padx=(self.s(12), self.s(12)))

        scrollbar = ModernScrollbar(
            scroll_container,
            command=canvas.yview,
            width=self.s(10),
            track_color=surface_soft,
            thumb_color=thumb_color,
            thumb_hover_color=thumb_hover_color,
            min_thumb_height=self.s(40),
        )
        scrollbar.grid(
            row=0,
            column=1,
            sticky="ns",
            padx=(self.s(2), self.s(4)),
            pady=self.s(5),
        )
        scrollbar.grid_remove()
        canvas.configure(yscrollcommand=scrollbar.set)

        cards_frame = tk.Frame(canvas, background=surface_soft)
        window_id = canvas.create_window(0, 0, window=cards_frame, anchor="nw")

        group = _FeatureGroupWidgets(
            title=title,
            frame=frame,
            title_label=title_label,
            scroll_container=scroll_container,
            canvas=canvas,
            scrollbar=scrollbar,
            cards_frame=cards_frame,
            window_id=window_id,
            cards=[],
        )

        def _on_cards_configure(event: tk.Event[Any]) -> None:
            self._update_group_scroll_region(group, event)

        def _on_canvas_configure(event: tk.Event[Any]) -> None:
            self._resize_group_cards_frame(group, event)

        cards_frame.bind("<Configure>", _on_cards_configure)
        canvas.bind("<Configure>", _on_canvas_configure)
        return group

    def _refresh_all_feature_groups(self) -> None:
        if not self.winfo_exists():
            return
        for group in self._feature_groups:
            self._update_group_scroll_region(group)

    def _on_feature_section_configure(self, event: Any) -> None:
        if not self._feature_groups:
            return
        section_height = getattr(event, "height", 0)
        if section_height <= 1:
            return
        try:
            first_group = self._feature_groups[0]
            chrome_height = (
                self._feature_section_title.winfo_reqheight()
                + self.s(12)
                + 2
                + first_group.title_label.winfo_reqheight()
                + self.s(12)
                + self.s(8)
                + self.s(12)
            )
        except tk.TclError:
            return

        available_viewport = section_height - chrome_height
        desired_height = min(
            self._target_viewport_height,
            max(self._min_viewport_height, available_viewport),
        )
        if desired_height == self._current_viewport_height:
            return

        self._current_viewport_height = desired_height
        for group in self._feature_groups:
            try:
                group.canvas.configure(height=desired_height)
            except tk.TclError:
                pass
        self.after_idle(self._refresh_all_feature_groups)

    def _update_group_scroll_region(self, group: _FeatureGroupWidgets, _event: Any = None) -> None:
        try:
            if not group.canvas.winfo_exists():
                return
            bbox = group.canvas.bbox("all")
            if bbox is not None:
                group.canvas.configure(scrollregion=bbox)
            self._update_group_scrollbar(group)
        except tk.TclError:
            pass

    def _resize_group_cards_frame(self, group: _FeatureGroupWidgets, event: Any) -> None:
        try:
            if not group.canvas.winfo_exists():
                return
            group.canvas.itemconfigure(group.window_id, width=event.width)
            self._update_group_scroll_region(group)
        except tk.TclError:
            pass

    def _update_group_scrollbar(self, group: _FeatureGroupWidgets) -> None:
        try:
            if not group.canvas.winfo_exists():
                return
            canvas_height = group.canvas.winfo_height()
            if canvas_height <= 1:
                canvas_height = int(group.canvas.cget("height"))
            overflow = group.cards_frame.winfo_reqheight() - canvas_height
            if overflow > 4:
                if not group.scrollbar.winfo_ismapped():
                    group.canvas.grid_configure(padx=(self.s(12), self.s(2)))
                    group.scrollbar.grid(
                        row=0,
                        column=1,
                        sticky="ns",
                        padx=(self.s(2), self.s(4)),
                        pady=self.s(5),
                    )
                first, last = group.canvas.yview()
                group.scrollbar.set(first, last)
            else:
                if group.scrollbar.winfo_ismapped():
                    group.scrollbar.grid_remove()
                    group.canvas.grid_configure(padx=(self.s(12), self.s(12)))
                group.canvas.yview_moveto(0)
        except tk.TclError:
            pass

    def _on_group_mousewheel(self, group: _FeatureGroupWidgets, event: Any) -> str:
        try:
            if group.cards_frame.winfo_reqheight() <= group.canvas.winfo_height():
                return "break"
            delta = getattr(event, "delta", 0)
            if not delta:
                return "break"
            direction = -int(delta / 120) or (-1 if delta > 0 else 1)
            group.canvas.yview_scroll(direction, "units")
        except tk.TclError:
            pass
        return "break"

    def _bind_mousewheel_recursive(self, widget: tk.Misc, group: _FeatureGroupWidgets) -> None:
        def _on_mousewheel(event: tk.Event[Any]) -> str:
            return self._on_group_mousewheel(group, event)

        widget.bind("<MouseWheel>", _on_mousewheel, add="+")
        for child in widget.winfo_children():
            self._bind_mousewheel_recursive(child, group)

    def _add_feature_button(
        self,
        parent: tk.Frame,
        title: str,
        description: str,
        command: Callable[[], Any],
        *,
        pady: int | None = None,
    ) -> tk.Frame:
        surface = self.colors["surface"]
        card = tk.Frame(
            parent,
            background=surface,
            highlightbackground=self.colors["border"],
            highlightthickness=1,
            cursor="hand2",
        )
        card.pack(fill="x", pady=self.s(5) if pady is None else pady)
        card.columnconfigure(0, weight=1)

        text_frame = tk.Frame(card, background=surface, cursor="hand2")
        text_frame.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(self.s(14), self.s(6)),
            pady=self.s(11),
        )

        title_label = tk.Label(
            text_frame,
            text=title,
            font=(FONT_FAMILY, self.s(10), "bold"),
            foreground=self.colors["text"],
            background=surface,
            cursor="hand2",
        )
        title_label.pack(anchor="w")

        desc_label = tk.Label(
            text_frame,
            text=description,
            font=(FONT_FAMILY, self.s(8.5)),
            foreground=self.colors["text_muted"],
            background=surface,
            cursor="hand2",
        )
        desc_label.pack(anchor="w", pady=(self.s(4), 0))

        arrow = tk.Label(
            card,
            text="›",
            font=(FONT_FAMILY, self.s(18)),
            foreground=self.colors["text_muted"],
            background=surface,
            cursor="hand2",
        )
        arrow.grid(row=0, column=1, padx=(self.s(5), self.s(13)))

        widgets = (card, text_frame, title_label, desc_label, arrow)

        def set_hover(hovered: bool) -> None:
            bg = self.colors["card_hover"] if hovered else surface
            for w in widgets:
                w.configure(background=bg)
            title_label.configure(foreground=self.colors["primary" if hovered else "text"])
            arrow.configure(foreground=self.colors["primary" if hovered else "text_muted"])

        for w in widgets:
            w.bind("<Enter>", lambda _e: set_hover(True))
            w.bind("<Leave>", lambda _e: set_hover(False))
            w.bind("<Button-1>", lambda _e: command())

        return card
