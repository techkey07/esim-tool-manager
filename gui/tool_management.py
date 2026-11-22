"""Tool Management GUI view styled with the Stripe Design System:
indigo-ink ledger on frosted glass, 4px geometry, hairline borders,
whisper-weight typography, and clear action CTA hierarchies.
"""

import threading
import webbrowser
import tkinter.filedialog as fd
import tkinter.messagebox as mb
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
from core.tool_detector import ToolDetector, ToolInfo
from core.installation_manager import InstallationManager
from core.update_manager import UpdateManager


class ToolManagementView(ctk.CTkScrollableFrame):
    """View presenting EDA toolchain cards with Stripe 4px geometry and hairline dividers."""

    def __init__(
        self,
        master,
        tool_detector: ToolDetector,
        install_manager: InstallationManager,
        update_manager: UpdateManager,
        on_status_change: Optional[Callable[[], None]] = None,
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.detector = tool_detector
        self.install_mgr = install_manager
        self.update_mgr = update_manager
        self.on_status_change = on_status_change
        self.card_widgets: Dict[str, Dict[str, Any]] = {}

        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self.refresh_tools()

    def _build_header(self):
        """Header with whisper title and refresh ghost button."""
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=6, pady=(4, 16))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left")

        title = ctk.CTkLabel(
            title_col,
            text="External EDA Engines & Simulators",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        )
        title.pack(anchor="w")

        sub = ctk.CTkLabel(
            title_col,
            text="Installed engines, executable path configurations, and automated version lifecycles",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=COLOR_SLATE
        )
        sub.pack(anchor="w", pady=(2, 0))

        # Secondary Ghost Outline Button
        btn_refresh = ctk.CTkButton(
            header,
            text="Refresh Engines",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            width=130,
            height=36,
            corner_radius=RADIUS_BUTTON,
            fg_color="transparent",
            hover_color=COLOR_MIST,
            text_color=COLOR_INDIGO_INK,
            border_width=1,
            border_color=COLOR_LAVENDER_BORDER,
            command=self.refresh_tools
        )
        btn_refresh.pack(side="right", pady=4)

    def refresh_tools(self):
        """Re-scans all tools and repopulates cards."""
        for child in self.grid_slaves():
            if int(child.grid_info()["row"]) > 0:
                child.destroy()

        self.card_widgets.clear()
        target_release = self.detector.config_mgr.get_selected_esim_release()
        tools_dict = self.detector.detect_all(target_release=target_release)

        row_idx = 1
        for tool_id, tool_info in tools_dict.items():
            self._create_tool_card(tool_id, tool_info, row_idx)
            row_idx += 1

    def _create_tool_card(self, tool_id: str, tool_info: ToolInfo, row_idx: int):
        card = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        card.grid(row=row_idx, column=0, sticky="ew", padx=6, pady=6)
        card.grid_columnconfigure(0, weight=1)

        # Top row: Tool Name + Category + Status Chip
        top_row = ctk.CTkFrame(card, fg_color="transparent")
        top_row.grid(row=0, column=0, sticky="ew", padx=24, pady=(18, 4))

        name_lbl = ctk.CTkLabel(
            top_row,
            text=tool_info.name,
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        )
        name_lbl.pack(side="left", padx=(0, 8))

        cat_lbl = ctk.CTkLabel(
            top_row,
            text=f"• {tool_info.category}",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=COLOR_SLATE
        )
        cat_lbl.pack(side="left")

        # Hairline Status Pill Badge
        badge_status = tool_info.compatibility_status if tool_info.is_installed else "Missing"
        status_bg = get_status_color(badge_status)
        status_fg = get_status_text_color(badge_status)
        badge_text = tool_info.compatibility_status if tool_info.is_installed else "Not Installed"

        badge = ctk.CTkLabel(
            top_row,
            text=badge_text,
            fg_color=status_bg,
            text_color=status_fg,
            corner_radius=RADIUS_TAG,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            padx=12,
            pady=4
        )
        badge.pack(side="right")

        # Description
        desc_lbl = ctk.CTkLabel(
            card,
            text=tool_info.description,
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=COLOR_STEEL,
            wraplength=800,
            justify="left"
        )
        desc_lbl.grid(row=1, column=0, sticky="w", padx=24, pady=(0, 10))

        # Version & Path Info Grid in Ledger Format
        info_frame = ctk.CTkFrame(card, fg_color=COLOR_MIST, corner_radius=RADIUS_BUTTON)
        info_frame.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 10))
        info_frame.grid_columnconfigure((0, 1), weight=1)

        inst_txt = tool_info.installed_version or "Not Detected"
        ctk.CTkLabel(
            info_frame,
            text=f"Installed Version: {inst_txt}",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        ).grid(row=0, column=0, sticky="w", padx=14, pady=8)

        ctk.CTkLabel(
            info_frame,
            text=f"Recommended for {self.detector.config_mgr.get_selected_esim_release()}: {tool_info.recommended_version}",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=COLOR_SLATE
        ).grid(row=0, column=1, sticky="w", padx=14, pady=8)

        # Executable location
        path_txt = tool_info.executable_path or "Executable path not resolved in system PATH or custom settings"
        path_lbl = ctk.CTkLabel(
            card,
            text=f"Binary Location: {path_txt}",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=COLOR_SLATE,
            wraplength=800,
            justify="left"
        )
        path_lbl.grid(row=3, column=0, sticky="w", padx=24, pady=(0, 14))

        # Action Buttons Row
        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.grid(row=4, column=0, sticky="ew", padx=24, pady=(0, 16))

        # Primary CTA: Filled Indigo Ink
        btn_install = ctk.CTkButton(
            btn_row,
            text="Install Engine" if not tool_info.is_installed else "Reinstall",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            width=115,
            height=34,
            corner_radius=RADIUS_BUTTON,
            fg_color=COLOR_INDIGO_INK,
            hover_color=COLOR_INDIGO_HOVER,
            text_color=COLOR_PURE_WHITE,
            command=lambda tid=tool_id: self._on_install_click(tid)
        )
        btn_install.pack(side="left", padx=(0, 8))

        if tool_info.is_installed:
            # Update Button: Secondary Ghost Outline
            btn_update = ctk.CTkButton(
                btn_row,
                text="Update",
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                width=90,
                height=34,
                corner_radius=RADIUS_BUTTON,
                fg_color="transparent",
                hover_color=COLOR_MIST,
                text_color=COLOR_INDIGO_INK,
                border_width=1,
                border_color=COLOR_LAVENDER_BORDER,
                command=lambda tid=tool_id: self._on_update_click(tid)
            )
            btn_update.pack(side="left", padx=(0, 8))

        # Locate Path Button: Tertiary Outline
        btn_locate = ctk.CTkButton(
            btn_row,
            text="Configure Path...",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            width=125,
            height=34,
            corner_radius=RADIUS_BUTTON,
            fg_color="transparent",
            hover_color=COLOR_MIST,
            text_color=COLOR_STEEL,
            border_width=1,
            border_color=COLOR_FROST,
            command=lambda tid=tool_id: self._on_locate_click(tid)
        )
        btn_locate.pack(side="left", padx=(0, 8))

        # Recheck Button: Tertiary Outline
        btn_recheck = ctk.CTkButton(
            btn_row,
            text="Recheck",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            width=85,
            height=34,
            corner_radius=RADIUS_BUTTON,
            fg_color="transparent",
            hover_color=COLOR_MIST,
            text_color=COLOR_STEEL,
            border_width=1,
            border_color=COLOR_FROST,
            command=lambda tid=tool_id: self._on_recheck_click(tid)
        )
        btn_recheck.pack(side="left")

        # Feedback label
        action_msg_lbl = ctk.CTkLabel(
            card,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=11, slant="italic")
        )
        action_msg_lbl.grid(row=5, column=0, sticky="w", padx=24, pady=(0, 6))

        self.card_widgets[tool_id] = {
            "btn_install": btn_install,
            "msg_lbl": action_msg_lbl
        }

    def _on_install_click(self, tool_id: str):
        """Opens official verified download page directly in browser or runs automated installer."""
        tool_data = self.detector.config_mgr.get_tools_definition().get(tool_id, {})
        pkg_win = tool_data.get("packages", {}).get("windows", {})
        official_page = pkg_win.get("official_page") or pkg_win.get("fallback_download_url")

        if official_page:
            webbrowser.open(official_page)
            widgets = self.card_widgets.get(tool_id, {})
            msg_lbl = widgets.get("msg_lbl")
            if msg_lbl:
                msg_lbl.configure(
                    text=f"✓ Opened official download page in browser. Once downloaded and installed/extracted, click 'Configure Path...' or 'Recheck'.",
                    text_color=COLOR_INDIGO_INK
                )
            mb.showinfo(
                "Opening Download Page",
                f"Opening the official download page for {tool_data.get('name', tool_id)} in your browser:\n\n"
                f"{official_page}\n\n"
                f"Next Steps:\n"
                f"1. Download and install/extract the package.\n"
                f"   (e.g., extract Ngspice to C:\\Spice64)\n"
                f"2. Return here and click 'Recheck' (or 'Configure Path...' if custom location)."
            )
        else:
            widgets = self.card_widgets.get(tool_id, {})
            btn = widgets.get("btn_install")
            msg_lbl = widgets.get("msg_lbl")

            if btn:
                btn.configure(state="disabled", text="Installing...")
            if msg_lbl:
                msg_lbl.configure(text="Executing safe package installer in background...", text_color=COLOR_SLATE)

            def task():
                def progress(pct, msg):
                    if msg_lbl:
                        self.after(0, lambda: msg_lbl.configure(text=f"[{pct}%] {msg}"))

                res = self.install_mgr.install_tool(tool_id, progress_callback=progress)
                self.after(0, lambda: self._on_install_finished(tool_id, res))

            threading.Thread(target=task, daemon=True).start()

    def _on_install_finished(self, tool_id: str, res):
        self.refresh_tools()
        widgets = self.card_widgets.get(tool_id, {})
        msg_lbl = widgets.get("msg_lbl")

        if msg_lbl:
            if res.success:
                msg_lbl.configure(text=f"✓ {res.message}", text_color=STATUS_SUCCESS_TEXT)
            else:
                msg_lbl.configure(text=f"✕ {res.message}", text_color=STATUS_DANGER_TEXT)

        if not res.success:
            tool_data = self.detector.config_mgr.get_tools_definition().get(tool_id, {})
            pkg_win = tool_data.get("packages", {}).get("windows", {})
            official_page = pkg_win.get("official_page")
            
            prompt_msg = (
                f"{res.message}\n\n"
                f"Would you like to open the official download page in your browser now?"
            )
            if official_page and mb.askyesno("Open Download Website", prompt_msg):
                webbrowser.open(official_page)
            else:
                mb.showwarning("Installation Notice", res.message)
        else:
            mb.showinfo("Installation Complete", res.message)

        if self.on_status_change:
            self.on_status_change()

    def _on_update_click(self, tool_id: str):
        tool_data = self.detector.config_mgr.get_tools_definition().get(tool_id, {})
        pkg_win = tool_data.get("packages", {}).get("windows", {})
        official_page = pkg_win.get("official_page") or pkg_win.get("fallback_download_url")

        if official_page:
            webbrowser.open(official_page)
            widgets = self.card_widgets.get(tool_id, {})
            msg_lbl = widgets.get("msg_lbl")
            if msg_lbl:
                msg_lbl.configure(
                    text=f"✓ Opened official download page in browser for updating {tool_data.get('name', tool_id)}.",
                    text_color=COLOR_INDIGO_INK
                )
            mb.showinfo(
                "Update in Browser",
                f"Opening the official release page for {tool_data.get('name', tool_id)} in your browser:\n\n"
                f"{official_page}\n\n"
                f"Download the update, run the installer, and then click 'Recheck' here."
            )
        else:
            widgets = self.card_widgets.get(tool_id, {})
            msg_lbl = widgets.get("msg_lbl")
            if msg_lbl:
                msg_lbl.configure(text="Updating engine in background...", text_color=COLOR_SLATE)

            def task():
                res = self.update_mgr.update_tool(tool_id)
                self.after(0, lambda: self._on_install_finished(tool_id, res))

            threading.Thread(target=task, daemon=True).start()

    def _on_locate_click(self, tool_id: str):
        file_path = fd.askopenfilename(
            title=f"Locate {tool_id} Executable",
            filetypes=[("Executables", "*.exe;*"), ("All Files", "*.*")]
        )
        if file_path:
            is_valid = self.detector.config_mgr.validate_executable_path(file_path)
            widgets = self.card_widgets.get(tool_id, {})
            msg_lbl = widgets.get("msg_lbl")

            if is_valid:
                self.detector.config_mgr.set_custom_tool_path(tool_id, file_path)
                if msg_lbl:
                    msg_lbl.configure(text=f"✓ Configured: {file_path}", text_color=STATUS_SUCCESS_TEXT)
                self.refresh_tools()
                if self.on_status_change:
                    self.on_status_change()
            else:
                if msg_lbl:
                    msg_lbl.configure(text="✕ Selected file is not a valid executable.", text_color=STATUS_DANGER_TEXT)

    def _on_recheck_click(self, tool_id: str):
        self.refresh_tools()
        if self.on_status_change:
            self.on_status_change()
