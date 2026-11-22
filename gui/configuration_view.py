"""Settings and Configuration GUI View styled with the Stripe Design System:
indigo-ink ledger on frosted glass, 4px geometry, hairline borders,
whisper-weight typography, and safe backup recovery actions.
"""

import tkinter.filedialog as fd
import tkinter.messagebox as mb
import customtkinter as ctk
from pathlib import Path
from typing import Optional, Callable
from gui.theme import (
    COLOR_INDIGO_INK, COLOR_INDIGO_HOVER, COLOR_MIDNIGHT_INK,
    COLOR_SLATE, COLOR_STEEL, COLOR_SMOKE, COLOR_PURE_WHITE,
    COLOR_MIST, COLOR_FROST, COLOR_LAVENDER_BORDER, COLOR_LILAC_BORDER,
    COLOR_PERIWINKLE_WASH, RADIUS_CARD, RADIUS_BUTTON, RADIUS_TAG,
    STATUS_DANGER_BG, STATUS_DANGER_TEXT, STATUS_SUCCESS_TEXT
)
from core.configuration_manager import ConfigurationManager


class ConfigurationView(ctk.CTkScrollableFrame):
    """View managing preferences, theme settings, custom tool paths, and configuration backups."""

    def __init__(
        self,
        master,
        config_manager: ConfigurationManager,
        on_theme_changed: Optional[Callable[[str], None]] = None,
        on_settings_saved: Optional[Callable[[], None]] = None,
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.config_mgr = config_manager
        self.on_theme_changed = on_theme_changed
        self.on_settings_saved = on_settings_saved

        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_general_settings()
        self._build_custom_paths_section()
        self._build_backups_section()

    def _build_header(self):
        """Header with whisper title."""
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=6, pady=(4, 16))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left")

        title = ctk.CTkLabel(
            title_col,
            text="Preferences & Path Configurations",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        )
        title.pack(anchor="w")

        sub = ctk.CTkLabel(
            title_col,
            text="Environment targets, appearance modes, dry-run simulations, and persistent overrides",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=COLOR_SLATE
        )
        sub.pack(anchor="w", pady=(2, 0))

    def _build_general_settings(self):
        card = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        card.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 16))
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            card,
            text="Global Manager Preferences",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=24, pady=(18, 12))

        # Target eSim release
        ctk.CTkLabel(
            card,
            text="Target eSim Release:",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=COLOR_MIDNIGHT_INK
        ).grid(row=1, column=0, sticky="w", padx=24, pady=6)

        releases = list(self.config_mgr.get_compatibility_releases().keys())
        self.combo_target_release = ctk.CTkOptionMenu(
            card,
            values=releases,
            command=self._on_change_target_release,
            height=34,
            corner_radius=RADIUS_BUTTON,
            fg_color=COLOR_PERIWINKLE_WASH,
            button_color=COLOR_FROST,
            button_hover_color=COLOR_LAVENDER_BORDER,
            text_color=COLOR_INDIGO_INK
        )
        self.combo_target_release.set(self.config_mgr.get_selected_esim_release())
        self.combo_target_release.grid(row=1, column=1, sticky="w", padx=16, pady=6)

        # Theme selector
        ctk.CTkLabel(
            card,
            text="Appearance Mode:",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=COLOR_MIDNIGHT_INK
        ).grid(row=2, column=0, sticky="w", padx=24, pady=6)

        self.combo_theme = ctk.CTkOptionMenu(
            card,
            values=["Light", "Dark", "System"],
            command=self._on_change_theme,
            height=34,
            corner_radius=RADIUS_BUTTON,
            fg_color=COLOR_MIST,
            button_color=COLOR_FROST,
            button_hover_color=COLOR_LILAC_BORDER,
            text_color=COLOR_MIDNIGHT_INK
        )
        self.combo_theme.set(self.config_mgr.get_setting("theme", "Light"))
        self.combo_theme.grid(row=2, column=1, sticky="w", padx=16, pady=6)

        # Dry Run Mode Switch
        ctk.CTkLabel(
            card,
            text="Dry Run Simulation Mode:",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=COLOR_MIDNIGHT_INK
        ).grid(row=3, column=0, sticky="w", padx=24, pady=6)

        self.switch_dry_run = ctk.CTkSwitch(
            card,
            text="Preview shell execution commands safely without modifying system files",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=COLOR_SLATE,
            progress_color=COLOR_INDIGO_INK,
            button_color=COLOR_MIDNIGHT_INK,
            button_hover_color=COLOR_INDIGO_HOVER,
            command=self._on_toggle_dry_run
        )
        if self.config_mgr.is_dry_run():
            self.switch_dry_run.select()
        self.switch_dry_run.grid(row=3, column=1, sticky="w", padx=16, pady=6)

        ctk.CTkLabel(card, text="").grid(row=4, column=0, pady=6)

    def _build_custom_paths_section(self):
        card = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        card.grid(row=2, column=0, sticky="ew", padx=6, pady=(0, 16))
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            card,
            text="Configured Executable Paths",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=24, pady=(18, 4))

        ctk.CTkLabel(
            card,
            text="Leave blank to use automatic system PATH detection, or manually select custom binary directories.",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=COLOR_SLATE
        ).grid(row=1, column=0, columnspan=3, sticky="w", padx=24, pady=(0, 14))

        tools_def = self.config_mgr.get_tools_definition()
        self.path_entries = {}

        row = 2
        for tool_id, tool_data in tools_def.items():
            name = tool_data.get("name", tool_id)
            current_path = self.config_mgr.get_custom_tool_path(tool_id) or ""

            ctk.CTkLabel(
                card,
                text=f"{name}:",
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                text_color=COLOR_MIDNIGHT_INK
            ).grid(row=row, column=0, sticky="w", padx=24, pady=5)

            entry = ctk.CTkEntry(
                card,
                placeholder_text="Auto-detected from system PATH",
                font=ctk.CTkFont(family="Segoe UI", size=11),
                corner_radius=RADIUS_BUTTON,
                border_color=COLOR_FROST,
                fg_color=COLOR_MIST,
                text_color=COLOR_MIDNIGHT_INK
            )
            entry.insert(0, current_path)
            entry.grid(row=row, column=1, sticky="ew", padx=10, pady=5)
            self.path_entries[tool_id] = entry

            btn_browse = ctk.CTkButton(
                card,
                text="Browse...",
                font=ctk.CTkFont(family="Segoe UI", size=11),
                width=85,
                height=32,
                corner_radius=RADIUS_BUTTON,
                fg_color="transparent",
                hover_color=COLOR_MIST,
                text_color=COLOR_STEEL,
                border_width=1,
                border_color=COLOR_FROST,
                command=lambda tid=tool_id: self._browse_path(tid)
            )
            btn_browse.grid(row=row, column=2, sticky="e", padx=(0, 24), pady=5)
            row += 1

        # Primary Indigo Ink CTA to save paths
        btn_save_paths = ctk.CTkButton(
            card,
            text="Save Custom Paths",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            height=34,
            corner_radius=RADIUS_BUTTON,
            fg_color=COLOR_INDIGO_INK,
            hover_color=COLOR_INDIGO_HOVER,
            text_color=COLOR_PURE_WHITE,
            command=self._save_paths
        )
        btn_save_paths.grid(row=row, column=1, sticky="w", padx=10, pady=(14, 18))

    def _build_backups_section(self):
        card = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=COLOR_PURE_WHITE,
            border_width=1,
            border_color=COLOR_FROST
        )
        card.grid(row=3, column=0, sticky="ew", padx=6, pady=(0, 20))

        ctk.CTkLabel(
            card,
            text="Configuration Backups & Safety Recovery",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=COLOR_MIDNIGHT_INK
        ).pack(anchor="w", padx=24, pady=(18, 4))

        desc = (
            "Automated timestamped backups are generated before any configuration change or repair. "
            "You can create an instant snapshot or reset configurations to factory defaults."
        )
        ctk.CTkLabel(
            card,
            text=desc,
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=COLOR_SLATE,
            wraplength=800,
            justify="left"
        ).pack(anchor="w", padx=24, pady=(0, 14))

        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(anchor="w", padx=24, pady=(0, 18))

        # Secondary Ghost Outline Button
        btn_create_backup = ctk.CTkButton(
            btn_row,
            text="Create Backup Snapshot",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            height=34,
            width=170,
            corner_radius=RADIUS_BUTTON,
            fg_color="transparent",
            hover_color=COLOR_MIST,
            text_color=COLOR_INDIGO_INK,
            border_width=1,
            border_color=COLOR_LAVENDER_BORDER,
            command=self._create_manual_backup
        )
        btn_create_backup.pack(side="left", padx=(0, 10))

        # Tertiary Outline Reset Button
        btn_reset_defaults = ctk.CTkButton(
            btn_row,
            text="Reset to Safe Defaults",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            height=34,
            width=160,
            corner_radius=RADIUS_BUTTON,
            fg_color="transparent",
            hover_color=STATUS_DANGER_BG,
            text_color=STATUS_DANGER_TEXT,
            border_width=1,
            border_color=COLOR_FROST,
            command=self._reset_defaults
        )
        btn_reset_defaults.pack(side="left")

    def _on_change_target_release(self, choice: str):
        self.config_mgr.set_selected_esim_release(choice)
        if self.on_settings_saved:
            self.on_settings_saved()

    def _on_change_theme(self, choice: str):
        self.config_mgr.set_setting("theme", choice)
        ctk.set_appearance_mode(choice.lower())
        if self.on_theme_changed:
            self.on_theme_changed(choice)

    def _on_toggle_dry_run(self):
        enabled = self.switch_dry_run.get() == 1
        self.config_mgr.set_dry_run(enabled)
        state_txt = "ENABLED" if enabled else "DISABLED"
        mb.showinfo("Dry Run Mode", f"Dry Run Mode has been {state_txt}.\nCommands will {'not execute live system changes' if enabled else 'execute live changes'}.")

    def _browse_path(self, tool_id: str):
        path = fd.askopenfilename(
            title=f"Locate {tool_id} Executable",
            filetypes=[("Executables", "*.exe;*"), ("All Files", "*.*")]
        )
        if path:
            entry = self.path_entries.get(tool_id)
            if entry:
                entry.delete(0, "end")
                entry.insert(0, path)

    def _save_paths(self):
        for tool_id, entry in self.path_entries.items():
            val = entry.get().strip()
            if val:
                if self.config_mgr.validate_executable_path(val):
                    self.config_mgr.set_custom_tool_path(tool_id, val)
                else:
                    mb.showwarning("Path Warning", f"Path for '{tool_id}' does not appear to be a valid executable.\nIt has been saved, but verify it works.")
                    self.config_mgr.set_custom_tool_path(tool_id, val)
            else:
                custom_paths = self.config_mgr.get_setting("custom_tool_paths", {})
                if tool_id in custom_paths:
                    del custom_paths[tool_id]
                    self.config_mgr.set_setting("custom_tool_paths", custom_paths)

        mb.showinfo("Settings Saved", "Custom tool paths have been updated and validated.")
        if self.on_settings_saved:
            self.on_settings_saved()

    def _create_manual_backup(self):
        self.config_mgr.create_backup(self.config_mgr.settings_file, prefix="manual")
        self.config_mgr.create_backup(self.config_mgr.tools_file, prefix="manual")
        mb.showinfo("Backup Created", f"Configurations backed up successfully in:\n{self.config_mgr.backup_dir}")

    def _reset_defaults(self):
        confirm = mb.askyesno(
            "Confirm Reset",
            "Are you sure you want to reset settings to default values?\nAn automated backup will be saved first."
        )
        if confirm:
            self.config_mgr.reset_to_defaults()
            self.combo_theme.set("Light")
            self.combo_target_release.set("eSim v2.4")
            self.switch_dry_run.deselect()
            for entry in self.path_entries.values():
                entry.delete(0, "end")
            mb.showinfo("Reset Complete", "Settings have been reset to factory defaults.")
            if self.on_settings_saved:
                self.on_settings_saved()
