"""Dependency Checker GUI View styled with the Stripe Design System:
indigo-ink ledger on frosted glass, 4px geometry, hairline borders,
whisper-weight typography, and batch package management.
"""

import threading
import customtkinter as ctk
from typing import Dict, Any, Optional, Callable
from gui.theme import (
    COLOR_INDIGO_INK, COLOR_INDIGO_HOVER, COLOR_MIDNIGHT_INK,
    COLOR_SLATE, COLOR_STEEL, COLOR_SMOKE, COLOR_PURE_WHITE,
    COLOR_MIST, COLOR_FROST, COLOR_LAVENDER_BORDER, COLOR_LILAC_BORDER,
    COLOR_PERIWINKLE_WASH, RADIUS_CARD, RADIUS_BUTTON, RADIUS_TAG,
    STATUS_SUCCESS_BG, STATUS_SUCCESS_TEXT, STATUS_WARNING_BG,
    STATUS_WARNING_TEXT, STATUS_DANGER_BG, STATUS_DANGER_TEXT,
    get_status_color, get_status_text_color
)
from core.dependency_checker import DependencyChecker, DependencyStatus


class DependencyView(ctk.CTkScrollableFrame):
    """View managing Python dependencies in Stripe financial-instrument ledger format."""

    def __init__(
        self,
        master,
        dep_checker: DependencyChecker,
        on_status_change: Optional[Callable[[], None]] = None,
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.dep_checker = dep_checker
        self.on_status_change = on_status_change
        self.action_labels: Dict[str, ctk.CTkLabel] = {}
        self.btn_map: Dict[str, ctk.CTkButton] = {}

        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self.refresh_dependencies()

    def _build_header(self):
        """Header with whisper title and batch install CTA button."""
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=6, pady=(4, 16))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left")

        title = ctk.CTkLabel(
            title_col,
            text="Python Runtime Dependencies",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        )
        title.pack(anchor="w")

        sub = ctk.CTkLabel(
            title_col,
            text="Subsystem package verification, minimum version constraints, and virtualenv telemetry",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=COLOR_SLATE
        )
        sub.pack(anchor="w", pady=(2, 0))

        btn_row = ctk.CTkFrame(header, fg_color="transparent")
        btn_row.pack(side="right", pady=4)

        # Primary Indigo Ink Batch Action CTA
        self.btn_install_all = ctk.CTkButton(
            btn_row,
            text="Install Missing Packages",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            height=36,
            corner_radius=RADIUS_BUTTON,
            fg_color=COLOR_INDIGO_INK,
            hover_color=COLOR_INDIGO_HOVER,
            text_color=COLOR_PURE_WHITE,
            command=self._on_install_all_click
        )
        self.btn_install_all.pack(side="left", padx=(0, 8))

        # Secondary Ghost Outline Button
        btn_check = ctk.CTkButton(
            btn_row,
            text="Audit Packages",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            width=120,
            height=36,
            corner_radius=RADIUS_BUTTON,
            fg_color="transparent",
            hover_color=COLOR_MIST,
            text_color=COLOR_INDIGO_INK,
            border_width=1,
            border_color=COLOR_LAVENDER_BORDER,
            command=self.refresh_dependencies
        )
        btn_check.pack(side="left")

    def refresh_dependencies(self):
        """Scans all Python packages and repopulates the list."""
        for child in self.grid_slaves():
            if int(child.grid_info()["row"]) > 0:
                child.destroy()

        self.action_labels.clear()
        self.btn_map.clear()
        deps = self.dep_checker.check_all_dependencies()

        has_missing = any(d.status in ["Missing", "Outdated", "Configuration Error"] for d in deps.values())
        self.btn_install_all.configure(state="normal" if has_missing else "disabled")

        row = 1
        for pkg_name, dep in deps.items():
            self._create_dep_row(pkg_name, dep, row)
            row += 1

    def _create_dep_row(self, pkg_name: str, dep: DependencyStatus, row_idx: int):
        card = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        card.grid(row=row_idx, column=0, sticky="ew", padx=6, pady=4)
        card.grid_columnconfigure(1, weight=1)

        # Left: Hairline Status Pill Tag
        status_bg = get_status_color(dep.status)
        status_fg = get_status_text_color(dep.status)
        chip = ctk.CTkLabel(
            card,
            text=dep.status,
            fg_color=status_bg,
            text_color=status_fg,
            corner_radius=RADIUS_TAG,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            width=90,
            padx=12,
            pady=4
        )
        chip.grid(row=0, column=0, rowspan=2, padx=18, pady=14)

        # Center: Package name, version info, description
        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.grid(row=0, column=1, sticky="w", padx=6, pady=(12, 2))

        name_lbl = ctk.CTkLabel(
            info_frame,
            text=pkg_name,
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        )
        name_lbl.pack(side="left", padx=(0, 10))

        ver_txt = f"Installed: {dep.installed_version or 'Not Detected'}   |   Required: >={dep.required_version}"
        ver_lbl = ctk.CTkLabel(
            info_frame,
            text=ver_txt,
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=COLOR_SLATE
        )
        ver_lbl.pack(side="left")

        desc_lbl = ctk.CTkLabel(
            card,
            text=dep.description,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=COLOR_STEEL
        )
        desc_lbl.grid(row=1, column=1, sticky="w", padx=6, pady=(0, 12))

        # Right: Action Button
        action_frame = ctk.CTkFrame(card, fg_color="transparent")
        action_frame.grid(row=0, column=2, rowspan=2, padx=18, pady=12)

        if dep.status in ["Missing", "Outdated", "Configuration Error"]:
            btn_install = ctk.CTkButton(
                action_frame,
                text="Install" if dep.status == "Missing" else "Upgrade",
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                width=90,
                height=32,
                corner_radius=RADIUS_BUTTON,
                fg_color=COLOR_INDIGO_INK,
                hover_color=COLOR_INDIGO_HOVER,
                text_color=COLOR_PURE_WHITE,
                command=lambda p=pkg_name, v=dep.required_version: self._install_single_pkg(p, v)
            )
            btn_install.pack(side="right")
            self.btn_map[pkg_name] = btn_install
        else:
            ok_chip = ctk.CTkLabel(
                action_frame,
                text="✓ Verified",
                fg_color=STATUS_SUCCESS_BG,
                text_color=STATUS_SUCCESS_TEXT,
                corner_radius=RADIUS_TAG,
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                padx=12,
                pady=4
            )
            ok_chip.pack(side="right")

    def _install_single_pkg(self, pkg_name: str, req_ver: str):
        btn = self.btn_map.get(pkg_name)
        if btn:
            btn.configure(state="disabled", text="Installing...")

        def task():
            ok = self.dep_checker.install_python_package(pkg_name, req_ver)
            def done():
                self.refresh_dependencies()
                if self.on_status_change:
                    self.on_status_change()
                if ok:
                    mb.showinfo("Dependency Installed", f"Python package '{pkg_name}' has been successfully installed and verified.")
                else:
                    mb.showerror("Installation Notice", f"Could not install package '{pkg_name}'.\nPlease check internet connectivity or install manually via 'pip install {pkg_name}'.")
            self.after(0, done)

        threading.Thread(target=task, daemon=True).start()

    def _on_install_all_click(self):
        self.btn_install_all.configure(state="disabled", text="Installing Packages...")

        def task():
            results = self.dep_checker.install_all_missing()
            def done():
                self.btn_install_all.configure(state="normal", text="Install Missing Packages")
                self.refresh_dependencies()
                if self.on_status_change:
                    self.on_status_change()
                total = len(results)
                successes = sum(1 for v in results.values() if v)
                if total == 0:
                    mb.showinfo("Dependencies", "All required Python dependencies are already installed.")
                elif successes == total:
                    mb.showinfo("Dependencies Installed", f"Successfully installed all {total} Python package(s).")
                else:
                    mb.showwarning("Partial Installation", f"Successfully installed {successes} of {total} package(s). Check logs for details.")
            self.after(0, done)

        threading.Thread(target=task, daemon=True).start()
