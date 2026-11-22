"""Compatibility Center GUI View styled with the Stripe Design System:
indigo-ink ledger on frosted glass, 4px geometry, hairline dividers,
and dense matrix comparison tables.
"""

import customtkinter as ctk
from typing import Dict, Any, Optional
from gui.theme import (
    COLOR_INDIGO_INK, COLOR_INDIGO_HOVER, COLOR_MIDNIGHT_INK,
    COLOR_SLATE, COLOR_STEEL, COLOR_SMOKE, COLOR_PURE_WHITE,
    COLOR_MIST, COLOR_FROST, COLOR_LAVENDER_BORDER, COLOR_LILAC_BORDER,
    COLOR_PERIWINKLE_WASH, RADIUS_CARD, RADIUS_BUTTON, RADIUS_TAG,
    STATUS_SUCCESS_BG, STATUS_SUCCESS_TEXT, STATUS_WARNING_BG,
    STATUS_WARNING_TEXT, STATUS_DANGER_BG, STATUS_DANGER_TEXT,
    get_status_color, get_status_text_color
)
from core.compatibility_checker import CompatibilityChecker
from core.tool_detector import ToolDetector


class CompatibilityView(ctk.CTkScrollableFrame):
    """View displaying verified eSim release matrices and version protection guidelines in Stripe ledger format."""

    def __init__(
        self,
        master,
        compat_checker: CompatibilityChecker,
        tool_detector: ToolDetector,
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.compat_checker = compat_checker
        self.tool_detector = tool_detector
        self.selected_release_var = ctk.StringVar(value=self.compat_checker.config_mgr.get_selected_esim_release())

        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_matrix_cards()
        self._build_rules_explanation_card()

    def _build_header(self):
        """Header with whisper title and matrix release selector."""
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=6, pady=(4, 16))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left")

        title = ctk.CTkLabel(
            title_col,
            text="eSim Version Compatibility Matrix",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        )
        title.pack(anchor="w")

        sub = ctk.CTkLabel(
            title_col,
            text="Cross-version stability matrices, parser schema verification, and guarded upgrade protections",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=COLOR_SLATE
        )
        sub.pack(anchor="w", pady=(2, 0))

        # Release selector dropdown with 4px corners
        releases = list(self.compat_checker.config_mgr.get_compatibility_releases().keys())
        self.combo_release = ctk.CTkOptionMenu(
            header,
            values=releases,
            variable=self.selected_release_var,
            command=self._on_release_changed,
            width=160,
            height=36,
            corner_radius=RADIUS_BUTTON,
            fg_color=COLOR_PERIWINKLE_WASH,
            button_color=COLOR_FROST,
            button_hover_color=COLOR_LAVENDER_BORDER,
            text_color=COLOR_INDIGO_INK
        )
        self.combo_release.pack(side="right", pady=4)

        ctk.CTkLabel(
            header,
            text="Target Release:",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=COLOR_STEEL
        ).pack(side="right", padx=10, pady=4)

    def _on_release_changed(self, chosen_release: str):
        self._build_matrix_cards()

    def _build_matrix_cards(self):
        for child in self.grid_slaves():
            if int(child.grid_info()["row"]) in [1, 2]:
                child.destroy()

        chosen_release = self.selected_release_var.get()
        compat_tools = self.compat_checker.config_mgr.get_compatibility_for_release(chosen_release)
        current_tools = self.tool_detector.detect_all(target_release=chosen_release)

        table_card = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        table_card.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 16))
        table_card.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)

        # Table Header
        headers = ["TOOL / ENGINE", "INSTALLED VERSION", "RECOMMENDED VERSION", "TESTED RANGE", "COMPATIBILITY STATUS"]
        for col_idx, h in enumerate(headers):
            ctk.CTkLabel(
                table_card,
                text=h,
                font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                text_color=COLOR_SLATE
            ).grid(row=0, column=col_idx, sticky="w", padx=20, pady=(18, 10))

        # Hairline divider under header
        div = ctk.CTkFrame(table_card, height=1, fg_color=COLOR_FROST)
        div.grid(row=1, column=0, columnspan=5, sticky="ew", padx=20, pady=(0, 6))

        row = 2
        tools_def = self.compat_checker.config_mgr.get_tools_definition()

        for tid, t_data in tools_def.items():
            name = t_data.get("name", tid)
            t_compat = compat_tools.get(tid, {})
            cur_info = current_tools.get(tid)

            inst_ver = cur_info.installed_version if cur_info and cur_info.is_installed else "Not Detected"
            rec_ver = t_compat.get("recommended_version", "N/A")
            range_ver = t_compat.get("supported_range", f">={t_compat.get('minimum_version')},<={t_compat.get('maximum_version')}")

            status = cur_info.compatibility_status if cur_info and cur_info.is_installed else "Missing"
            status_bg = get_status_color(status)
            status_fg = get_status_text_color(status)

            ctk.CTkLabel(
                table_card,
                text=name,
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                text_color=COLOR_MIDNIGHT_INK
            ).grid(row=row, column=0, sticky="w", padx=20, pady=8)

            ctk.CTkLabel(
                table_card,
                text=inst_ver,
                font=ctk.CTkFont(family="Segoe UI", size=12),
                text_color=COLOR_STEEL
            ).grid(row=row, column=1, sticky="w", padx=20, pady=8)

            ctk.CTkLabel(
                table_card,
                text=rec_ver,
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                text_color=STATUS_SUCCESS_TEXT
            ).grid(row=row, column=2, sticky="w", padx=20, pady=8)

            ctk.CTkLabel(
                table_card,
                text=range_ver,
                font=ctk.CTkFont(family="Segoe UI", size=11),
                text_color=COLOR_SLATE
            ).grid(row=row, column=3, sticky="w", padx=20, pady=8)

            chip = ctk.CTkLabel(
                table_card,
                text=status,
                fg_color=status_bg,
                text_color=status_fg,
                corner_radius=RADIUS_TAG,
                font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                padx=10,
                pady=3
            )
            chip.grid(row=row, column=4, sticky="w", padx=20, pady=8)

            if t_compat.get("notes"):
                note_lbl = ctk.CTkLabel(
                    table_card,
                    text=f"↳ Advisory: {t_compat.get('notes')}",
                    font=ctk.CTkFont(family="Segoe UI", size=11, slant="italic"),
                    text_color=COLOR_SLATE
                )
                note_lbl.grid(row=row+1, column=0, columnspan=5, sticky="w", padx=30, pady=(0, 6))
                row += 1

            row += 1

        ctk.CTkLabel(table_card, text="").grid(row=row, column=0, pady=6)

    def _build_rules_explanation_card(self):
        """Card explaining version protection rules."""
        card = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        card.grid(row=3, column=0, sticky="ew", padx=6, pady=(0, 20))

        head_frame = ctk.CTkFrame(card, fg_color="transparent")
        head_frame.pack(anchor="w", padx=24, pady=(18, 6))

        ctk.CTkLabel(
            head_frame,
            text="Compatibility Protection Principles",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        ).pack(side="left")

        principles = [
            "1. Why Not Always Use the Newest Version?: eSim translates KiCad schematics and netlists into Ngspice simulation decks. Newer major releases often change netlist syntax, pin definitions, or library footprints that break parser logic.",
            "2. Verified Reference Releases: eSim 2.4 is officially tested and benchmarked with KiCad 6.0.11 and Ngspice 42. Using these exact releases ensures complete stability across all tutorial projects and coursework.",
            "3. Guarded Upgrades: The manager checks incoming versions against the tested compatibility range and warns before installing untested major versions, preventing accidental breakage of your EDA setup."
        ]

        for p in principles:
            ctk.CTkLabel(
                card,
                text=p,
                font=ctk.CTkFont(family="Segoe UI", size=12),
                text_color=COLOR_STEEL,
                wraplength=800,
                justify="left"
            ).pack(anchor="w", padx=24, pady=4)

        ctk.CTkLabel(card, text="").pack(pady=6)
