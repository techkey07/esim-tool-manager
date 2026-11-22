"""Activity and Diagnostic Logs GUI View styled with the Stripe Design System:
indigo-ink ledger on frosted glass, 4px geometry, hairline borders,
and export buttons.
"""

import os
import tkinter.filedialog as fd
import tkinter.messagebox as mb
import customtkinter as ctk
from pathlib import Path
from typing import Optional
from gui.theme import (
    COLOR_INDIGO_INK, COLOR_INDIGO_HOVER, COLOR_MIDNIGHT_INK,
    COLOR_SLATE, COLOR_STEEL, COLOR_SMOKE, COLOR_PURE_WHITE,
    COLOR_MIST, COLOR_FROST, COLOR_LAVENDER_BORDER, COLOR_LILAC_BORDER,
    COLOR_PERIWINKLE_WASH, RADIUS_BUTTON, RADIUS_CARD
)
from core.configuration_manager import ConfigurationManager
from core.system_scanner import SystemScanner


class LogView(ctk.CTkFrame):
    """View displaying application execution logs with Stripe ledger styling."""

    def __init__(
        self,
        master,
        config_manager: ConfigurationManager,
        scanner: SystemScanner,
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.config_mgr = config_manager
        self.scanner = scanner
        self.log_file = self.config_mgr.config_dir.parent / "logs" / "esim_manager.log"

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_header()
        self._build_log_display()
        self.load_logs()

    def _build_header(self):
        """Header with whisper title and export buttons."""
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=6, pady=(4, 16))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left")

        title = ctk.CTkLabel(
            title_col,
            text="System Activity & Audit Logs",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        )
        title.pack(anchor="w")

        sub = ctk.CTkLabel(
            title_col,
            text="Real-time execution telemetry, subprocess outputs, and diagnostic export utilities",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=COLOR_SLATE
        )
        sub.pack(anchor="w", pady=(2, 0))

        btn_row = ctk.CTkFrame(header, fg_color="transparent")
        btn_row.pack(side="right", pady=4)

        # Primary Indigo Ink Export TXT CTA
        btn_export_txt = ctk.CTkButton(
            btn_row,
            text="Export Log (TXT)",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            height=36,
            corner_radius=RADIUS_BUTTON,
            fg_color=COLOR_INDIGO_INK,
            hover_color=COLOR_INDIGO_HOVER,
            text_color=COLOR_PURE_WHITE,
            width=130,
            command=self._export_txt
        )
        btn_export_txt.pack(side="left", padx=(0, 8))

        # Secondary Ghost Outline Export JSON
        btn_export_json = ctk.CTkButton(
            btn_row,
            text="Export JSON Ledger",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            height=36,
            corner_radius=RADIUS_BUTTON,
            fg_color="transparent",
            hover_color=COLOR_MIST,
            text_color=COLOR_INDIGO_INK,
            border_width=1,
            border_color=COLOR_LAVENDER_BORDER,
            width=140,
            command=self._export_json
        )
        btn_export_json.pack(side="left", padx=(0, 8))

        # Tertiary Outline Refresh
        btn_refresh = ctk.CTkButton(
            btn_row,
            text="Refresh",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            height=36,
            width=90,
            corner_radius=RADIUS_BUTTON,
            fg_color="transparent",
            hover_color=COLOR_MIST,
            text_color=COLOR_STEEL,
            border_width=1,
            border_color=COLOR_FROST,
            command=self.load_logs
        )
        btn_refresh.pack(side="left")

    def _build_log_display(self):
        container = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        container.grid(row=1, column=0, sticky="nsew", padx=6, pady=(0, 16))
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(0, weight=1)

        self.text_box = ctk.CTkTextbox(
            container,
            font=ctk.CTkFont(family="Consolas", size=11),
            corner_radius=RADIUS_CARD,
            border_width=0,
            fg_color=COLOR_PURE_WHITE,
            text_color=COLOR_MIDNIGHT_INK,
            wrap="none"
        )
        self.text_box.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)

    def load_logs(self):
        """Reads recent logs from disk and updates textbox."""
        self.text_box.delete("1.0", "end")
        if not self.log_file.exists():
            self.text_box.insert("1.0", "[No log file entries recorded yet.]")
            return

        try:
            with open(self.log_file, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
                tail = lines[-300:] if len(lines) > 300 else lines
                self.text_box.insert("1.0", "".join(tail))
                self.text_box.see("end")
        except Exception as exc:
            self.text_box.insert("1.0", f"Error reading log file: {exc}")

    def _export_txt(self):
        report = self.scanner.scan()
        path = fd.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text File", "*.txt")],
            initialfile="esim_scan_report.txt"
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(report.export_text())
            mb.showinfo("Export Complete", f"Scan report successfully exported to:\n{path}")

    def _export_json(self):
        report = self.scanner.scan()
        path = fd.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON File", "*.json")],
            initialfile="esim_scan_report.json"
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(report.export_json())
            mb.showinfo("Export Complete", f"JSON scan report successfully exported to:\n{path}")
