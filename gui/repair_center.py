"""Repair Center GUI View styled with the Stripe Design System:
indigo-ink ledger on frosted glass, 4px geometry, hairline borders,
whisper-weight typography, and safe automated remediation workflows.
"""

import threading
import tkinter.messagebox as mb
import customtkinter as ctk
from typing import List, Dict, Any, Optional, Callable
from gui.theme import (
    COLOR_INDIGO_INK, COLOR_INDIGO_HOVER, COLOR_MIDNIGHT_INK,
    COLOR_SLATE, COLOR_STEEL, COLOR_SMOKE, COLOR_PURE_WHITE,
    COLOR_MIST, COLOR_FROST, COLOR_LAVENDER_BORDER, COLOR_LILAC_BORDER,
    COLOR_PERIWINKLE_WASH, RADIUS_CARD, RADIUS_BUTTON, RADIUS_TAG,
    STATUS_SUCCESS_BG, STATUS_SUCCESS_TEXT, STATUS_WARNING_BG,
    STATUS_WARNING_TEXT, STATUS_DANGER_BG, STATUS_DANGER_TEXT
)
from core.repair_manager import RepairManager, RepairProposal, RepairResult


class RepairCenterView(ctk.CTkScrollableFrame):
    """View managing automatic diagnostics and safe configuration repairs in Stripe style."""

    def __init__(
        self,
        master,
        repair_manager: RepairManager,
        on_status_change: Optional[Callable[[], None]] = None,
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.repair_mgr = repair_manager
        self.on_status_change = on_status_change
        self.proposals: List[RepairProposal] = []

        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self.refresh_repairs()

    def _build_header(self):
        """Header with whisper title and batch repair action button."""
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=6, pady=(4, 16))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left")

        title = ctk.CTkLabel(
            title_col,
            text="Automated Repair Center",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        )
        title.pack(anchor="w")

        sub = ctk.CTkLabel(
            title_col,
            text="Safe, verifiable configuration remediation with automated rollback safeguards",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=COLOR_SLATE
        )
        sub.pack(anchor="w", pady=(2, 0))

        btn_row = ctk.CTkFrame(header, fg_color="transparent")
        btn_row.pack(side="right", pady=4)

        # Primary Indigo Ink CTA
        self.btn_repair_all = ctk.CTkButton(
            btn_row,
            text="Repair All Safe Issues",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            height=36,
            corner_radius=RADIUS_BUTTON,
            fg_color=COLOR_INDIGO_INK,
            hover_color=COLOR_INDIGO_HOVER,
            text_color=COLOR_PURE_WHITE,
            command=self._on_repair_all_click
        )
        self.btn_repair_all.pack(side="left", padx=(0, 8))

        # Secondary Ghost Outline Button
        btn_refresh = ctk.CTkButton(
            btn_row,
            text="Re-audit Issues",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            width=120,
            height=36,
            corner_radius=RADIUS_BUTTON,
            fg_color="transparent",
            hover_color=COLOR_MIST,
            text_color=COLOR_INDIGO_INK,
            border_width=1,
            border_color=COLOR_LAVENDER_BORDER,
            command=self.refresh_repairs
        )
        btn_refresh.pack(side="left")

    def refresh_repairs(self):
        """Re-scans all tools and dependencies to find repair proposals."""
        for child in self.grid_slaves():
            if int(child.grid_info()["row"]) > 0:
                child.destroy()

        self.proposals = self.repair_mgr.diagnose_all_issues()
        self.btn_repair_all.configure(state="normal" if self.proposals else "disabled")

        if not self.proposals:
            self._create_empty_state()
            return

        row = 1
        for prop in self.proposals:
            self._create_proposal_card(prop, row)
            row += 1

        self._create_history_section(row)

    def _create_empty_state(self):
        card = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        card.grid(row=1, column=0, sticky="ew", padx=6, pady=16)

        ctk.CTkLabel(
            card,
            text="✓ No Toolchain or Configuration Issues Detected",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            text_color=STATUS_SUCCESS_TEXT
        ).pack(padx=24, pady=(24, 6))

        ctk.CTkLabel(
            card,
            text="All eSim simulation engines, executable PATH entries, and Python subsystem libraries are valid.",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=COLOR_SLATE
        ).pack(padx=24, pady=(0, 24))

        self._create_history_section(2)

    def _create_proposal_card(self, prop: RepairProposal, row_idx: int):
        card = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        card.grid(row=row_idx, column=0, sticky="ew", padx=6, pady=6)
        card.grid_columnconfigure(0, weight=1)

        # Header: Title + Severity Pill Tag
        head_row = ctk.CTkFrame(card, fg_color="transparent")
        head_row.grid(row=0, column=0, sticky="ew", padx=24, pady=(16, 4))

        title_lbl = ctk.CTkLabel(
            head_row,
            text=prop.title,
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        )
        title_lbl.pack(side="left")

        # Severity Pill Tag
        is_crit = prop.severity.lower() in ["critical", "high"]
        sev_bg = STATUS_DANGER_BG if is_crit else STATUS_WARNING_BG
        sev_fg = STATUS_DANGER_TEXT if is_crit else STATUS_WARNING_TEXT

        badge = ctk.CTkLabel(
            head_row,
            text=prop.severity.upper(),
            fg_color=sev_bg,
            text_color=sev_fg,
            corner_radius=RADIUS_TAG,
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            padx=10,
            pady=3
        )
        badge.pack(side="right")

        # Problem description
        prob_lbl = ctk.CTkLabel(
            card,
            text=f"Problem: {prop.problem_description}",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=COLOR_STEEL,
            wraplength=800,
            justify="left"
        )
        prob_lbl.grid(row=1, column=0, sticky="w", padx=24, pady=3)

        # Proposed solution
        sol_lbl = ctk.CTkLabel(
            card,
            text=f"Remediation: {prop.suggested_solution}",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=STATUS_SUCCESS_TEXT,
            wraplength=800,
            justify="left"
        )
        sol_lbl.grid(row=2, column=0, sticky="w", padx=24, pady=3)

        # Changes preview box with 4px corners
        preview_box = ctk.CTkTextbox(
            card,
            height=46,
            corner_radius=RADIUS_CARD,
            border_width=1,
            border_color=COLOR_FROST,
            fg_color=COLOR_MIST,
            text_color=COLOR_MIDNIGHT_INK,
            font=ctk.CTkFont(size=11, family="Consolas")
        )
        preview_box.insert("1.0", prop.changes_preview)
        preview_box.configure(state="disabled")
        preview_box.grid(row=3, column=0, sticky="ew", padx=24, pady=6)

        # Action row with Indigo Ink button
        act_row = ctk.CTkFrame(card, fg_color="transparent")
        act_row.grid(row=4, column=0, sticky="ew", padx=24, pady=(0, 16))

        btn_apply = ctk.CTkButton(
            act_row,
            text="Apply Fix",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color=COLOR_INDIGO_INK,
            hover_color=COLOR_INDIGO_HOVER,
            text_color=COLOR_PURE_WHITE,
            width=120,
            height=34,
            corner_radius=RADIUS_BUTTON,
            command=lambda p=prop: self._execute_single_repair(p)
        )
        btn_apply.pack(side="left")

    def _execute_single_repair(self, proposal: RepairProposal):
        confirm = mb.askyesno(
            "Confirm Safe Repair",
            f"Apply the following remediation?\n\n"
            f"Action: {proposal.title}\n"
            f"Details: {proposal.suggested_solution}\n\n"
            f"An automatic configuration backup will be created before applying changes."
        )
        if not confirm:
            return

        def task():
            res: RepairResult = self.repair_mgr.execute_repair(proposal, user_confirmed=True)
            self.after(0, lambda: self._on_repair_completed(res))

        threading.Thread(target=task, daemon=True).start()

    def _on_repair_all_click(self):
        if not self.proposals:
            return
        confirm = mb.askyesno(
            "Confirm Batch Repair",
            f"Apply all {len(self.proposals)} detected safe repairs?\n\n"
            "Automated backups of configuration files will be created before each remediation."
        )
        if not confirm:
            return

        self.btn_repair_all.configure(state="disabled", text="Repairing...")

        def task():
            results = []
            for prop in self.proposals:
                res = self.repair_mgr.execute_repair(prop, user_confirmed=True)
                results.append(res)
            def done():
                self.refresh_repairs()
                if self.on_status_change:
                    self.on_status_change()
                success_count = sum(1 for r in results if r.success)
                mb.showinfo("Batch Repair Finished", f"Applied {success_count} of {len(results)} safe remediations.")
            self.after(0, done)

        threading.Thread(target=task, daemon=True).start()

    def _on_repair_completed(self, res: RepairResult):
        if res.success:
            mb.showinfo("Repair Completed", f"Remediation succeeded!\n\n{res.message}")
        else:
            mb.showerror("Repair Incomplete", f"Remediation could not be completed:\n\n{res.message}")
        self.refresh_repairs()
        if self.on_status_change:
            self.on_status_change()

    def _create_history_section(self, row_idx: int):
        hist = self.repair_mgr.get_repair_history()
        if not hist:
            return

        card = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        card.grid(row=row_idx, column=0, sticky="ew", padx=6, pady=(16, 20))
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text="Recent Remediation Ledger",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        ).pack(anchor="w", padx=24, pady=(16, 8))

        for entry in hist[:5]:
            status_symbol = "✓" if entry.get("success") else "✕"
            col = STATUS_SUCCESS_TEXT if entry.get("success") else STATUS_DANGER_TEXT
            txt = f"{status_symbol} [{entry.get('timestamp')}] {entry.get('title')}: {entry.get('message')}"
            ctk.CTkLabel(
                card,
                text=txt,
                font=ctk.CTkFont(family="Segoe UI", size=11),
                text_color=col,
                wraplength=800,
                justify="left"
            ).pack(anchor="w", padx=24, pady=3)

        ctk.CTkLabel(card, text="").pack(pady=4)
