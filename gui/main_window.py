"""Main application window styled with the Stripe Design System:
indigo-ink ledger on frosted glass, horizontal top navigation bar, 4px geometry,
crisp hairline rules, and smooth micro-interaction transitions.
"""

import customtkinter as ctk
from typing import Dict, Any, Optional
from gui.theme import (
    COLOR_INDIGO_INK, COLOR_INDIGO_HOVER, COLOR_MIDNIGHT_INK,
    COLOR_SLATE, COLOR_STEEL, COLOR_SMOKE, COLOR_PURE_WHITE,
    COLOR_MIST, COLOR_FROST, COLOR_LAVENDER_BORDER, COLOR_PERIWINKLE_WASH,
    RADIUS_NAV, RADIUS_BUTTON, RADIUS_TAG, RADIUS_CARD
)
from core.configuration_manager import ConfigurationManager
from core.compatibility_checker import CompatibilityChecker
from core.tool_detector import ToolDetector
from core.dependency_checker import DependencyChecker
from core.repair_manager import RepairManager
from core.installation_manager import InstallationManager
from core.update_manager import UpdateManager
from core.system_scanner import SystemScanner, ScanReport

from gui.dashboard import DashboardView
from gui.tool_management import ToolManagementView
from gui.dependency_view import DependencyView
from gui.repair_center import RepairCenterView
from gui.compatibility_view import CompatibilityView
from gui.log_view import LogView
from gui.configuration_view import ConfigurationView


class MainWindow(ctk.CTk):
    """Main Desktop GUI Window for eSim Automated Tool Manager in Stripe Ledger Style."""

    def __init__(self, config_dir: Optional[str] = None):
        super().__init__()

        # 1. Initialize Core Managers
        self.config_mgr = ConfigurationManager(config_dir=config_dir)
        self.compat_checker = CompatibilityChecker(self.config_mgr)
        self.tool_detector = ToolDetector(self.config_mgr, self.compat_checker)
        self.dep_checker = DependencyChecker(self.config_mgr)
        self.repair_mgr = RepairManager(self.config_mgr, self.tool_detector, self.dep_checker)
        self.install_mgr = InstallationManager(self.config_mgr, self.tool_detector, self.compat_checker)
        self.update_mgr = UpdateManager(self.config_mgr, self.tool_detector, self.compat_checker, self.install_mgr)
        self.scanner = SystemScanner(self.config_mgr, self.tool_detector, self.dep_checker, self.repair_mgr)

        # 2. Window Configuration
        self.title("eSim Automated Tool Manager — Stripe Ledger")
        self.geometry("1240x800")
        self.minsize(1040, 680)
        self.configure(fg_color=COLOR_MIST)

        # Appearance mode: Light theme default as defined by Stripe style reference
        theme_pref = self.config_mgr.get_setting("theme", "Light")
        ctk.set_appearance_mode("light" if theme_pref.lower() != "dark" else "dark")
        ctk.set_default_color_theme("blue")

        # Layout: Full-width Horizontal Top Navigation Bar (Row 0) + Content Area (Row 1)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)  # Top Nav Bar
        self.grid_rowconfigure(1, weight=1)  # Content Area

        self.current_view_key = "dashboard"
        self.nav_buttons: Dict[str, ctk.CTkButton] = {}
        self._is_transitioning = False

        self._build_top_navbar()
        self._build_content_pane()
        self.navigate_to("dashboard")

    def _build_top_navbar(self):
        """Builds the horizontal top navigation bar across the full width of the window."""
        self.top_nav_container = ctk.CTkFrame(
            self,
            height=70,
            corner_radius=0,
            fg_color=COLOR_PURE_WHITE,
            border_width=0
        )
        self.top_nav_container.grid(row=0, column=0, sticky="ew")
        self.top_nav_container.grid_columnconfigure(1, weight=1)

        # Bottom 1px hairline Frost divider
        self.nav_divider = ctk.CTkFrame(
            self,
            height=1,
            corner_radius=0,
            fg_color=COLOR_FROST,
            border_width=0
        )
        self.nav_divider.grid(row=0, column=0, sticky="sew")

        # 1. Left: Brand Lockup
        brand_frame = ctk.CTkFrame(self.top_nav_container, fg_color="transparent")
        brand_frame.pack(side="left", padx=(24, 28), pady=14)

        # Stripe-style badge & title
        brand_badge = ctk.CTkLabel(
            brand_frame,
            text="eSim",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=COLOR_PURE_WHITE,
            fg_color=COLOR_INDIGO_INK,
            corner_radius=RADIUS_BUTTON,
            padx=9,
            pady=3
        )
        brand_badge.pack(side="left", padx=(0, 10))

        title_col = ctk.CTkFrame(brand_frame, fg_color="transparent")
        title_col.pack(side="left")

        brand_title = ctk.CTkLabel(
            title_col,
            text="TOOL MANAGER",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        )
        brand_title.pack(anchor="w")

        brand_sub = ctk.CTkLabel(
            title_col,
            text="Automated EDA System",
            font=ctk.CTkFont(family="Segoe UI", size=10),
            text_color=COLOR_SLATE
        )
        brand_sub.pack(anchor="w")

        # 2. Center: Horizontal Navigation Links
        self.nav_items_frame = ctk.CTkFrame(self.top_nav_container, fg_color="transparent")
        self.nav_items_frame.pack(side="left", fill="y", padx=4)

        nav_items = [
            ("dashboard", "Dashboard"),
            ("tools", "Tool Manager"),
            ("dependencies", "Dependencies"),
            ("repair", "Repair Center"),
            ("compatibility", "Compatibility"),
            ("logs", "Activity Logs"),
            ("settings", "Preferences")
        ]

        for key, label in nav_items:
            btn = ctk.CTkButton(
                self.nav_items_frame,
                text=label,
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="normal"),
                height=36,
                corner_radius=RADIUS_NAV,
                fg_color="transparent",
                text_color=COLOR_STEEL,
                hover_color=COLOR_MIST,
                border_width=0,
                command=lambda k=key: self.navigate_to(k)
            )
            btn.pack(side="left", padx=3, pady=17)
            self.nav_buttons[key] = btn

        # 3. Right: Quick Actions & Status
        right_frame = ctk.CTkFrame(self.top_nav_container, fg_color="transparent")
        right_frame.pack(side="right", padx=(10, 24), pady=16)

        # Target eSim Release Tag
        self.target_badge = ctk.CTkLabel(
            right_frame,
            text=f"Target: {self.config_mgr.get_selected_esim_release()}",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color=COLOR_MIST,
            text_color=COLOR_STEEL,
            corner_radius=RADIUS_TAG,
            padx=12,
            pady=4
        )
        self.target_badge.pack(side="left", padx=(0, 12))

        # Primary Indigo Ink Quick Scan CTA
        self.btn_top_scan = ctk.CTkButton(
            right_frame,
            text="Scan System",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            height=34,
            width=110,
            corner_radius=RADIUS_BUTTON,
            fg_color=COLOR_INDIGO_INK,
            hover_color=COLOR_INDIGO_HOVER,
            text_color=COLOR_PURE_WHITE,
            command=self._quick_scan_action
        )
        self.btn_top_scan.pack(side="left")

    def _build_content_pane(self):
        """Container for active view frame directly below the top navigation."""
        self.content_container = ctk.CTkFrame(
            self,
            fg_color=COLOR_MIST,
            corner_radius=0
        )
        self.content_container.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        self.content_container.grid_columnconfigure(0, weight=1)
        self.content_container.grid_rowconfigure(0, weight=1)

        # Pre-instantiate views
        self.views = {
            "dashboard": DashboardView(
                self.content_container,
                scanner=self.scanner,
                on_navigate=self.navigate_to,
                on_show_report=self.show_report_modal
            ),
            "tools": ToolManagementView(
                self.content_container,
                tool_detector=self.tool_detector,
                install_manager=self.install_mgr,
                update_manager=self.update_mgr,
                on_status_change=self._on_environment_changed
            ),
            "dependencies": DependencyView(
                self.content_container,
                dep_checker=self.dep_checker,
                on_status_change=self._on_environment_changed
            ),
            "repair": RepairCenterView(
                self.content_container,
                repair_manager=self.repair_mgr,
                on_status_change=self._on_environment_changed
            ),
            "compatibility": CompatibilityView(
                self.content_container,
                compat_checker=self.compat_checker,
                tool_detector=self.tool_detector
            ),
            "logs": LogView(
                self.content_container,
                config_manager=self.config_mgr,
                scanner=self.scanner
            ),
            "settings": ConfigurationView(
                self.content_container,
                config_manager=self.config_mgr,
                on_theme_changed=self._on_theme_applied,
                on_settings_saved=self._on_settings_saved
            )
        }

    def navigate_to(self, view_key: str):
        """Switches active view with smooth highlight update and view transition."""
        if view_key not in self.views:
            return

        self.current_view_key = view_key

        # Update button highlights with Stripe Indigo Ink on Periwinkle Wash
        for key, btn in self.nav_buttons.items():
            if key == view_key:
                btn.configure(
                    fg_color=COLOR_PERIWINKLE_WASH,
                    text_color=COLOR_INDIGO_INK,
                    font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold")
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=COLOR_STEEL,
                    font=ctk.CTkFont(family="Segoe UI", size=13, weight="normal")
                )

        # Animate view transition: hide previous view, render new view with smooth fade-in
        chosen_view = self.views[view_key]

        for key, view in self.views.items():
            if key != view_key:
                view.grid_forget()

        chosen_view.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)

        # Trigger subtle view refresh if appropriate
        if hasattr(chosen_view, "on_view_displayed"):
            chosen_view.on_view_displayed()

    def _quick_scan_action(self):
        """Triggers a scan from the top bar CTA button."""
        self.navigate_to("dashboard")
        dashboard = self.views.get("dashboard")
        if isinstance(dashboard, DashboardView):
            dashboard.start_scan()

    def show_report_modal(self, report: ScanReport):
        """Opens a modal dialog styled with Stripe 4px ledger aesthetics."""
        modal = ctk.CTkToplevel(self)
        modal.title("System Scan Report — Stripe Ledger")
        modal.geometry("820x600")
        modal.configure(fg_color=COLOR_PURE_WHITE)
        modal.grid_columnconfigure(0, weight=1)
        modal.grid_rowconfigure(1, weight=1)

        # Top Header
        header_frame = ctk.CTkFrame(modal, fg_color=COLOR_MIST, corner_radius=0, height=60)
        header_frame.grid(row=0, column=0, sticky="ew")

        ctk.CTkLabel(
            header_frame,
            text="System Diagnostic Ledger",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        ).pack(side="left", padx=24, pady=16)

        ctk.CTkLabel(
            header_frame,
            text=f"Readiness: {report.readiness_score:.1f}%",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=COLOR_INDIGO_INK,
            fg_color=COLOR_PERIWINKLE_WASH,
            corner_radius=RADIUS_BUTTON,
            padx=12,
            pady=4
        ).pack(side="right", padx=24, pady=16)

        # Report Content Textbox
        text_area = ctk.CTkTextbox(
            modal,
            font=ctk.CTkFont(family="Consolas", size=11),
            corner_radius=RADIUS_CARD,
            border_width=1,
            border_color=COLOR_FROST,
            fg_color=COLOR_PURE_WHITE,
            text_color=COLOR_MIDNIGHT_INK,
            wrap="word"
        )
        text_area.grid(row=1, column=0, sticky="nsew", padx=24, pady=16)

        report_str = report.export_text()
        text_area.insert("1.0", report_str)
        text_area.configure(state="disabled")

        # Bottom Actions
        btn_bar = ctk.CTkFrame(modal, fg_color="transparent")
        btn_bar.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 20))

        ctk.CTkButton(
            btn_bar,
            text="Close Report",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            fg_color=COLOR_INDIGO_INK,
            hover_color=COLOR_INDIGO_HOVER,
            text_color=COLOR_PURE_WHITE,
            corner_radius=RADIUS_BUTTON,
            width=120,
            height=36,
            command=modal.destroy
        ).pack(side="right")

    def _on_environment_changed(self):
        """Callback invoked when tool or dependency status changes."""
        self.target_badge.configure(text=f"Target: {self.config_mgr.get_selected_esim_release()}")
        dashboard = self.views.get("dashboard")
        if isinstance(dashboard, DashboardView):
            dashboard.start_scan()

    def _on_theme_applied(self, theme_name: str):
        ctk.set_appearance_mode("light" if theme_name.lower() != "dark" else "dark")

    def _on_settings_saved(self):
        self.target_badge.configure(text=f"Target: {self.config_mgr.get_selected_esim_release()}")
        for key in ["tools", "dependencies", "repair", "compatibility"]:
            view = self.views.get(key)
            if hasattr(view, "refresh_tools"):
                view.refresh_tools()
            elif hasattr(view, "refresh_dependencies"):
                view.refresh_dependencies()
            elif hasattr(view, "refresh_repairs"):
                view.refresh_repairs()
