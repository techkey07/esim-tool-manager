"""Dashboard view styled with the Stripe Design System:
indigo-ink ledger on frosted glass, 4px geometry, whisper-weight typography,
and smooth dynamic animations (count-up statistics, pulsing radar, animated progress).
"""

import threading
import customtkinter as ctk
from typing import Callable, Optional, Dict, Any, List
from gui.theme import (
    COLOR_INDIGO_INK, COLOR_INDIGO_HOVER, COLOR_MIDNIGHT_INK,
    COLOR_SLATE, COLOR_STEEL, COLOR_SMOKE, COLOR_PURE_WHITE,
    COLOR_MIST, COLOR_FROST, COLOR_LAVENDER_BORDER, COLOR_LILAC_BORDER,
    COLOR_PERIWINKLE_WASH, RADIUS_CARD, RADIUS_BUTTON, RADIUS_TAG,
    STATUS_SUCCESS_TEXT, STATUS_SUCCESS_BG, STATUS_WARNING_TEXT,
    STATUS_DANGER_TEXT, STATUS_INFO_TEXT
)
from core.system_scanner import SystemScanner, ScanReport
from core.os_detector import OSDetector, OSInfo


class DashboardView(ctk.CTkScrollableFrame):
    """Stripe Ledger Dashboard displaying readiness, financial metrics, and animated system inspection."""

    def __init__(
        self,
        master,
        scanner: SystemScanner,
        on_navigate: Callable[[str], None],
        on_show_report: Callable[[ScanReport], None],
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.scanner = scanner
        self.on_navigate = on_navigate
        self.on_show_report = on_show_report
        self.latest_report: Optional[ScanReport] = None
        self._is_scanning = False

        # Animation states
        self._pulse_active = False
        self._pulse_step = 0
        self._current_progress_val = 0.0
        self._target_progress_val = 0.0

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self._build_header()
        self._build_hero_scan_card()
        self._build_metrics_row()
        self._build_bottom_panels()

    def _build_header(self):
        """Top title block with whisper-weight 300 typography and release pill."""
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=6, pady=(4, 16))

        title_col = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_col.pack(side="left")

        title_lbl = ctk.CTkLabel(
            title_col,
            text="System Diagnostic Ledger",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        )
        title_lbl.pack(anchor="w")

        sub_lbl = ctk.CTkLabel(
            title_col,
            text="Real-time environment readiness, dependency audit & automated toolchain telemetry",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=COLOR_SLATE
        )
        sub_lbl.pack(anchor="w", pady=(2, 0))

        # Pill badge for selected release
        self.release_badge = ctk.CTkLabel(
            header_frame,
            text=f"Target: {self.scanner.config_mgr.get_selected_esim_release()}",
            fg_color=COLOR_PERIWINKLE_WASH,
            text_color=COLOR_INDIGO_INK,
            corner_radius=RADIUS_TAG,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            padx=14,
            pady=5
        )
        self.release_badge.pack(side="right", pady=6)

    def _build_hero_scan_card(self):
        """Builds the Stripe-styled hero card with 4px borders, whisper headline, and animated scanner."""
        self.hero_card = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        self.hero_card.grid(row=1, column=0, columnspan=2, sticky="ew", padx=6, pady=(0, 16))
        self.hero_card.grid_columnconfigure(0, weight=1)

        # Content container
        content_box = ctk.CTkFrame(self.hero_card, fg_color="transparent")
        content_box.grid(row=0, column=0, sticky="ew", padx=28, pady=22)
        content_box.grid_columnconfigure(0, weight=1)

        # Header with Live Pulsing Radar Dot
        headline_row = ctk.CTkFrame(content_box, fg_color="transparent")
        headline_row.grid(row=0, column=0, sticky="ew", pady=(0, 4))

        # Pulsing Radar Dot
        self.radar_dot = ctk.CTkLabel(
            headline_row,
            text="●",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLOR_INDIGO_INK
        )
        self.radar_dot.pack(side="left", padx=(0, 8))

        hero_title = ctk.CTkLabel(
            headline_row,
            text="Environment Health & Verification",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        )
        hero_title.pack(side="left")

        # Descriptive whisper copy
        hero_desc = ctk.CTkLabel(
            content_box,
            text="Run an automated, non-destructive audit of all core EDA engines (Ngspice, KiCad, GHDL, Verilator) and required Python dependencies.",
            text_color=COLOR_STEEL,
            font=ctk.CTkFont(family="Segoe UI", size=13),
            wraplength=850,
            justify="left"
        )
        hero_desc.grid(row=1, column=0, sticky="w", pady=(0, 16))

        # CTA Buttons: Primary Indigo Ink + Secondary Ghost Outline + Tertiary Outline
        btn_row = ctk.CTkFrame(content_box, fg_color="transparent")
        btn_row.grid(row=2, column=0, sticky="ew", pady=(0, 16))

        # 1. Primary CTA: Filled Indigo Ink
        self.btn_scan = ctk.CTkButton(
            btn_row,
            text="Scan Environment",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color=COLOR_INDIGO_INK,
            hover_color=COLOR_INDIGO_HOVER,
            text_color=COLOR_PURE_WHITE,
            height=36,
            width=160,
            corner_radius=RADIUS_BUTTON,
            command=self.start_scan
        )
        self.btn_scan.pack(side="left", padx=(0, 10))

        # 2. Secondary Ghost Outline CTA: 1px Lavender border, transparent bg, Indigo text
        self.btn_fix_all = ctk.CTkButton(
            btn_row,
            text="Repair Center",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="transparent",
            hover_color=COLOR_MIST,
            text_color=COLOR_INDIGO_INK,
            border_width=1,
            border_color=COLOR_LAVENDER_BORDER,
            height=36,
            width=130,
            corner_radius=RADIUS_BUTTON,
            command=lambda: self.on_navigate("repair")
        )
        self.btn_fix_all.pack(side="left", padx=(0, 10))

        # 3. Tertiary Outline CTA: 1px Lilac border
        self.btn_view_report = ctk.CTkButton(
            btn_row,
            text="Export Diagnostic Ledger",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            fg_color="transparent",
            hover_color=COLOR_MIST,
            text_color=COLOR_STEEL,
            border_width=1,
            border_color=COLOR_LILAC_BORDER,
            height=36,
            width=175,
            corner_radius=RADIUS_BUTTON,
            command=self._on_click_view_report
        )
        self.btn_view_report.pack(side="left")

        # Animated Progress Bar in Indigo Ink
        self.scan_progress = ctk.CTkProgressBar(
            content_box,
            height=5,
            corner_radius=2,
            progress_color=COLOR_INDIGO_INK,
            fg_color=COLOR_FROST
        )
        self.scan_progress.set(0)
        self.scan_progress.grid(row=3, column=0, sticky="ew", pady=(0, 6))

        # Status telemetry text
        status_row = ctk.CTkFrame(content_box, fg_color="transparent")
        status_row.grid(row=4, column=0, sticky="ew")

        self.scan_status_lbl = ctk.CTkLabel(
            status_row,
            text="System ready for diagnostic scan.",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=COLOR_SLATE
        )
        self.scan_status_lbl.pack(side="left")

        self.scan_duration_lbl = ctk.CTkLabel(
            status_row,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=COLOR_SMOKE
        )
        self.scan_duration_lbl.pack(side="right")

    def _build_metrics_row(self):
        """Stripe 'Quiet Monument' metric cards with 4px corners and large crisp numbers."""
        metrics_frame = ctk.CTkFrame(self, fg_color="transparent")
        metrics_frame.grid(row=2, column=0, columnspan=2, sticky="ew", padx=6, pady=(0, 16))
        metrics_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        # 1. Readiness Score Card
        self.card_score = ctk.CTkFrame(
            metrics_frame,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        self.card_score.grid(row=0, column=0, sticky="ew", padx=(0, 6), pady=0)
        ctk.CTkLabel(
            self.card_score,
            text="READINESS SCORE",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=COLOR_SLATE
        ).pack(anchor="w", padx=18, pady=(16, 2))
        self.lbl_score_val = ctk.CTkLabel(
            self.card_score,
            text="--%",
            font=ctk.CTkFont(family="Segoe UI", size=32, weight="normal"),
            text_color=COLOR_MIDNIGHT_INK
        )
        self.lbl_score_val.pack(anchor="w", padx=18, pady=(0, 16))

        # 2. Installed Tools Card
        self.card_installed = ctk.CTkFrame(
            metrics_frame,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        self.card_installed.grid(row=0, column=1, sticky="ew", padx=6, pady=0)
        ctk.CTkLabel(
            self.card_installed,
            text="INSTALLED ENGINES",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=COLOR_SLATE
        ).pack(anchor="w", padx=18, pady=(16, 2))
        self.lbl_installed_val = ctk.CTkLabel(
            self.card_installed,
            text="-- / --",
            font=ctk.CTkFont(family="Segoe UI", size=32, weight="normal"),
            text_color=STATUS_SUCCESS_TEXT
        )
        self.lbl_installed_val.pack(anchor="w", padx=18, pady=(0, 16))

        # 3. Missing Items Card
        self.card_missing = ctk.CTkFrame(
            metrics_frame,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        self.card_missing.grid(row=0, column=2, sticky="ew", padx=6, pady=0)
        ctk.CTkLabel(
            self.card_missing,
            text="MISSING DEPENDENCIES",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=COLOR_SLATE
        ).pack(anchor="w", padx=18, pady=(16, 2))
        self.lbl_missing_val = ctk.CTkLabel(
            self.card_missing,
            text="--",
            font=ctk.CTkFont(family="Segoe UI", size=32, weight="normal"),
            text_color=STATUS_DANGER_TEXT
        )
        self.lbl_missing_val.pack(anchor="w", padx=18, pady=(0, 16))

        # 4. Warnings / Outdated Card
        self.card_warnings = ctk.CTkFrame(
            metrics_frame,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        self.card_warnings.grid(row=0, column=3, sticky="ew", padx=(6, 0), pady=0)
        ctk.CTkLabel(
            self.card_warnings,
            text="ADVISORIES / CONFLICTS",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=COLOR_SLATE
        ).pack(anchor="w", padx=18, pady=(16, 2))
        self.lbl_warnings_val = ctk.CTkLabel(
            self.card_warnings,
            text="--",
            font=ctk.CTkFont(family="Segoe UI", size=32, weight="normal"),
            text_color=STATUS_WARNING_TEXT
        )
        self.lbl_warnings_val.pack(anchor="w", padx=18, pady=(0, 16))

    def _build_bottom_panels(self):
        """Displays host environment telemetry and diagnostic action items in ledger format."""
        # Left Panel: Host Environment Ledger
        card_env = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        card_env.grid(row=3, column=0, sticky="nsew", padx=(6, 6), pady=(0, 16))
        card_env.grid_columnconfigure(1, weight=1)

        # Header with 1px hairline divider
        env_header = ctk.CTkFrame(card_env, fg_color="transparent")
        env_header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(16, 12))

        ctk.CTkLabel(
            env_header,
            text="Host Environment Telemetry",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        ).pack(side="left")

        os_info: OSInfo = OSDetector.detect()
        details = [
            ("Operating System", os_info.summary()),
            ("System Architecture", os_info.architecture),
            ("Primary Package Mgr", os_info.package_manager or "None Detected"),
            ("Platform Support", "Verified Supported" if os_info.is_supported else "Experimental"),
            ("Active Python Runtime", os_info.python_version)
        ]

        for idx, (label, val) in enumerate(details, start=1):
            ctk.CTkLabel(
                card_env,
                text=label,
                font=ctk.CTkFont(family="Segoe UI", size=12),
                text_color=COLOR_SLATE
            ).grid(row=idx, column=0, sticky="w", padx=(20, 12), pady=6)

            ctk.CTkLabel(
                card_env,
                text=val,
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                text_color=COLOR_MIDNIGHT_INK
            ).grid(row=idx, column=1, sticky="w", padx=6, pady=6)

        ctk.CTkLabel(card_env, text="").grid(row=len(details)+1, column=0, pady=8)

        # Right Panel: Action Items & Diagnostics Ledger
        self.issues_card = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        self.issues_card.grid(row=3, column=1, sticky="nsew", padx=(6, 6), pady=(0, 16))
        self.issues_card.grid_columnconfigure(0, weight=1)

        issues_header = ctk.CTkFrame(self.issues_card, fg_color="transparent")
        issues_header.grid(row=0, column=0, sticky="ew", padx=20, pady=(16, 12))

        ctk.CTkLabel(
            issues_header,
            text="Diagnostic Findings & Action Items",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        ).pack(side="left")

        self.issues_container = ctk.CTkFrame(self.issues_card, fg_color="transparent")
        self.issues_container.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 16))
        self.issues_container.grid_columnconfigure(0, weight=1)

        self.issues_placeholder = ctk.CTkLabel(
            self.issues_container,
            text="Initial scan starting...",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=COLOR_SLATE,
            wraplength=420,
            justify="left"
        )
        self.issues_placeholder.pack(anchor="w")

    def start_scan(self):
        """Runs the system scan in a separate thread with dynamic micro-animations."""
        if self._is_scanning:
            return

        self._is_scanning = True
        self.btn_scan.configure(state="disabled", text="Auditing System...")
        self.scan_progress.set(0)
        self._current_progress_val = 0.0
        self._target_progress_val = 0.0
        self.scan_status_lbl.configure(text="Initializing environment scan...")
        self.scan_duration_lbl.configure(text="")

        # Start pulsing radar dot animation
        self._start_radar_pulse()

        def run_thread():
            try:
                report = self.scanner.scan(progress_callback=self._update_progress_from_thread)
                if self.winfo_exists():
                    self.after(0, lambda: self._on_scan_finished(report))
            except Exception as exc:
                try:
                    if self.winfo_exists():
                        self.after(0, lambda: self._on_scan_error(str(exc)))
                except Exception:
                    pass

        threading.Thread(target=run_thread, daemon=True).start()

    def _start_radar_pulse(self):
        """Animates a pulsing radar dot on the scan hero card."""
        self._pulse_active = True
        self._pulse_step = 0
        self._animate_pulse()

    def _animate_pulse(self):
        try:
            if not self.winfo_exists() or not self._pulse_active:
                if self.winfo_exists():
                    self.radar_dot.configure(text_color=COLOR_INDIGO_INK)
                return

            # Pulse cycle between vivid Indigo, Soft Periwinkle, and Lilac
            pulse_colors = [COLOR_INDIGO_INK, COLOR_INDIGO_HOVER, "#a5b4fc", "#c7d2fe", "#a5b4fc", COLOR_INDIGO_HOVER]
            current_color = pulse_colors[self._pulse_step % len(pulse_colors)]
            self.radar_dot.configure(text_color=current_color)
            self._pulse_step += 1

            self.after(160, self._animate_pulse)
        except Exception:
            pass

    def _update_progress_from_thread(self, pct: int, msg: str):
        try:
            if self.winfo_exists():
                self.after(0, lambda: self._apply_progress(pct, msg))
        except Exception:
            pass

    def _apply_progress(self, pct: int, msg: str):
        self._target_progress_val = pct / 100.0
        self._smooth_progress_step()
        self.scan_status_lbl.configure(text=f"[{pct}%] {msg}")

    def _smooth_progress_step(self):
        """Smoothly interpolates the progress bar toward the target percentage."""
        diff = self._target_progress_val - self._current_progress_val
        if abs(diff) > 0.01:
            self._current_progress_val += diff * 0.4
            self.scan_progress.set(self._current_progress_val)
            self.after(20, self._smooth_progress_step)
        else:
            self._current_progress_val = self._target_progress_val
            self.scan_progress.set(self._current_progress_val)

    def _on_scan_finished(self, report: ScanReport):
        self._is_scanning = False
        self._pulse_active = False
        self.latest_report = report
        self.btn_scan.configure(state="normal", text="Scan Environment")
        self.scan_progress.set(1.0)
        self.scan_status_lbl.configure(text="Environment audit complete.")
        self.scan_duration_lbl.configure(text=f"Telemetry gathered in {report.duration_seconds:.2f}s")

        # Extract target counts for count-up animation
        score = report.readiness_score
        tools = report.tools
        total_tools = len(tools)
        installed_tools = sum(1 for t in tools.values() if t.get("is_installed"))

        missing_tools = sum(1 for t in tools.values() if not t.get("is_installed"))
        py_deps = report.python_dependencies
        missing_py = sum(1 for p in py_deps.values() if p.get("status") in ["Missing", "Configuration Error"])
        total_missing = missing_tools + missing_py

        warnings_tools = sum(1 for t in tools.values() if t.get("compatibility_status") == "Warning" or t.get("status") == "Misconfigured")
        outdated_py = sum(1 for p in py_deps.values() if p.get("status") == "Outdated")
        total_warnings = warnings_tools + outdated_py

        # Run smooth dynamic count-up animation
        self._animate_count_up(
            target_score=score,
            target_installed=installed_tools,
            total_tools=total_tools,
            target_missing=total_missing,
            target_warnings=total_warnings
        )

        # Populate structured action items in ledger format
        self._render_issues_ledger(report.issues)

    def _animate_count_up(
        self,
        target_score: float,
        target_installed: int,
        total_tools: int,
        target_missing: int,
        target_warnings: int
    ):
        """Animates numeric statistics smoothly using stepped timers."""
        steps = 22
        duration_ms = 440
        delay = duration_ms // steps

        def step(current_step: int):
            progress = current_step / steps
            # Smooth ease-out quad curve
            eased = 1.0 - (1.0 - progress) * (1.0 - progress)

            cur_score = target_score * eased
            cur_installed = int(round(target_installed * eased))
            cur_missing = int(round(target_missing * eased))
            cur_warnings = int(round(target_warnings * eased))

            score_color = STATUS_SUCCESS_TEXT if target_score >= 80 else (COLOR_INDIGO_INK if target_score >= 50 else STATUS_DANGER_TEXT)
            self.lbl_score_val.configure(text=f"{cur_score:.1f}%", text_color=score_color)
            self.lbl_installed_val.configure(text=f"{cur_installed} / {total_tools}")
            self.lbl_missing_val.configure(text=str(cur_missing))
            self.lbl_warnings_val.configure(text=str(cur_warnings))

            if current_step < steps:
                self.after(delay, lambda: step(current_step + 1))
            else:
                self.lbl_score_val.configure(text=f"{target_score:.1f}%")
                self.lbl_installed_val.configure(text=f"{target_installed} / {total_tools}")
                self.lbl_missing_val.configure(text=str(target_missing))
                self.lbl_warnings_val.configure(text=str(target_warnings))

        step(1)

    def _render_issues_ledger(self, issues: List[Dict[str, Any]]):
        """Renders diagnostic issues as crisp ledger rows with 1px dividers."""
        for child in self.issues_container.winfo_children():
            child.destroy()

        if not issues:
            ok_box = ctk.CTkFrame(self.issues_container, fg_color="transparent")
            ok_box.pack(fill="x", pady=6)

            ctk.CTkLabel(
                ok_box,
                text="✓ All EDA engines, paths, and Python packages are verified.",
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                text_color=STATUS_SUCCESS_TEXT
            ).pack(anchor="w")

            ctk.CTkLabel(
                ok_box,
                text="Your environment is fully synchronized for eSim circuit simulations.",
                font=ctk.CTkFont(family="Segoe UI", size=12),
                text_color=COLOR_SLATE
            ).pack(anchor="w", pady=(4, 0))
            return

        for idx, iss in enumerate(issues[:4], start=1):
            row = ctk.CTkFrame(self.issues_container, fg_color=COLOR_MIST, corner_radius=RADIUS_BUTTON, height=36)
            row.pack(fill="x", pady=3)
            row.pack_propagate(False)

            # Left severity indicator dot
            sev = iss.get("severity", "medium").lower()
            dot_color = STATUS_DANGER_TEXT if sev == "high" else STATUS_WARNING_TEXT

            ctk.CTkLabel(
                row,
                text="●",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=dot_color
            ).pack(side="left", padx=(12, 6))

            ctk.CTkLabel(
                row,
                text=iss.get("title", "Diagnostic Finding"),
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                text_color=COLOR_MIDNIGHT_INK
            ).pack(side="left")

        if len(issues) > 4:
            ctk.CTkLabel(
                self.issues_container,
                text=f"+ {len(issues) - 4} additional finding(s) cataloged.",
                font=ctk.CTkFont(family="Segoe UI", size=11),
                text_color=COLOR_SLATE
            ).pack(anchor="w", pady=(6, 0))

        # Bottom Repair CTA Button
        ctk.CTkButton(
            self.issues_container,
            text="Open Repair Center →",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color=COLOR_PERIWINKLE_WASH,
            hover_color=COLOR_FROST,
            text_color=COLOR_INDIGO_INK,
            height=30,
            corner_radius=RADIUS_BUTTON,
            command=lambda: self.on_navigate("repair")
        ).pack(anchor="w", pady=(10, 0))

    def _on_scan_error(self, err_msg: str):
        self._is_scanning = False
        self._pulse_active = False
        self.btn_scan.configure(state="normal", text="Scan Environment")
        self.scan_status_lbl.configure(text=f"Scan error: {err_msg}", text_color=STATUS_DANGER_TEXT)

    def _on_click_view_report(self):
        if self.latest_report:
            self.on_show_report(self.latest_report)
        else:
            self.start_scan()
