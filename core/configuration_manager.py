"""Configuration Manager with automated backups, path validation, and defaults."""

import json
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List
from core.logger import get_logger

logger = get_logger()


def _get_default_settings() -> Dict[str, Any]:
    return {
        "selected_esim_release": "eSim v2.4",
        "theme": "Dark",
        "dry_run_mode": False,
        "log_level": "INFO",
        "custom_tool_paths": {},
        "auto_scan_on_startup": False,
        "backup_directory": "config/backups",
        "verify_after_install": True,
        "allow_incompatible_install": False
    }


class ConfigurationManager:
    """Manages application settings, tool specifications, compatibility databases, and backups."""

    DEFAULT_SETTINGS = _get_default_settings()

    @staticmethod
    def get_default_settings() -> Dict[str, Any]:
        return _get_default_settings()

    def __init__(self, config_dir: Optional[str] = None):
        if config_dir:
            self.config_dir = Path(config_dir).resolve()
        else:
            self.config_dir = Path(__file__).resolve().parent.parent / "config"

        self.tools_file = self.config_dir / "tools.json"
        self.compat_file = self.config_dir / "compatibility.json"
        self.settings_file = self.config_dir / "settings.json"
        self.backup_dir = self.config_dir / "backups"
        self.backup_dir.mkdir(parents=True, exist_ok=True)

        self._tools_data: Dict[str, Any] = {}
        self._compat_data: Dict[str, Any] = {}
        self._settings_data: Dict[str, Any] = {}
        self._runtime_dry_run: Optional[bool] = None

        self.load_all()

    def load_all(self) -> None:
        """Loads all configuration files from disk, initializing defaults if missing."""
        self._tools_data = self._load_json(self.tools_file, default={"tools": {}, "python_dependencies": {}})
        self._compat_data = self._load_json(self.compat_file, default={"releases": {}})
        self._settings_data = self._load_json(self.settings_file, default=self.get_default_settings())

    def _load_json(self, file_path: Path, default: Dict[str, Any]) -> Dict[str, Any]:
        """Loads a JSON file safely with fallback."""
        if not file_path.exists():
            logger.warning("Configuration file not found: %s. Creating with defaults.", file_path)
            self._save_json(file_path, default, backup=False)
            return default
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as exc:
            logger.error("Corrupted JSON configuration in %s: %s", file_path, exc)
            self.create_backup(file_path, prefix="corrupted")
            return default

    def _save_json(self, file_path: Path, data: Dict[str, Any], backup: bool = True) -> None:
        """Saves a JSON file, optionally creating a timestamped backup first."""
        if backup and file_path.exists():
            self.create_backup(file_path)

        file_path.parent.mkdir(parents=True, exist_ok=True)
        temp_file = file_path.with_suffix(".tmp")
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        shutil.move(temp_file, file_path)
        logger.debug("Successfully saved configuration: %s", file_path)

    def create_backup(self, file_path: Path, prefix: str = "backup") -> Optional[Path]:
        """Creates a timestamped backup copy of a configuration file."""
        if not file_path.exists():
            return None
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{file_path.stem}_{prefix}_{timestamp}{file_path.suffix}"
        backup_path = self.backup_dir / backup_name
        try:
            shutil.copy2(file_path, backup_path)
            logger.info("Created backup of %s at %s", file_path.name, backup_path)
            return backup_path
        except Exception as exc:
            logger.error("Failed to create backup of %s: %s", file_path, exc)
            return None

    def list_backups(self) -> List[Path]:
        """Lists available backup files sorted by creation time (newest first)."""
        if not self.backup_dir.exists():
            return []
        files = list(self.backup_dir.glob("*.json"))
        files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return files

    def restore_backup(self, backup_path: Path) -> bool:
        """Restores a configuration file from a specified backup."""
        if not backup_path.exists():
            logger.error("Backup file does not exist: %s", backup_path)
            return False

        filename = backup_path.name
        target_file = None
        if "settings" in filename:
            target_file = self.settings_file
        elif "tools" in filename:
            target_file = self.tools_file
        elif "compat" in filename:
            target_file = self.compat_file

        if not target_file:
            logger.error("Unrecognized backup target for: %s", backup_path)
            return False

        try:
            # Backup current target before restoring
            self.create_backup(target_file, prefix="pre_restore")
            shutil.copy2(backup_path, target_file)
            self.load_all()
            logger.info("Restored %s from %s", target_file.name, backup_path.name)
            return True
        except Exception as exc:
            logger.error("Failed restoring backup: %s", exc)
            return False

    def reset_to_defaults(self) -> None:
        """Resets user settings to default values with backup."""
        self.create_backup(self.settings_file, prefix="pre_reset")
        self._settings_data = self.get_default_settings()
        self._save_json(self.settings_file, self._settings_data, backup=False)
        logger.info("Settings reset to defaults.")

    # Property Accessors
    def get_setting(self, key: str, default: Any = None) -> Any:
        return self._settings_data.get(key, default)

    def set_setting(self, key: str, value: Any, save: bool = True) -> None:
        self._settings_data[key] = value
        if save:
            self._save_json(self.settings_file, self._settings_data, backup=True)

    def get_selected_esim_release(self) -> str:
        return self._settings_data.get("selected_esim_release", "eSim v2.4")

    def set_selected_esim_release(self, release_name: str) -> None:
        self.set_setting("selected_esim_release", release_name)

    def is_dry_run(self) -> bool:
        if self._runtime_dry_run is not None:
            return self._runtime_dry_run
        return bool(self._settings_data.get("dry_run_mode", False))

    def set_dry_run(self, enabled: bool) -> None:
        self.set_setting("dry_run_mode", enabled)

    def set_runtime_dry_run(self, enabled: bool) -> None:
        """Sets dry run mode in memory for this session without persisting to settings.json."""
        self._runtime_dry_run = enabled

    def get_custom_tool_path(self, tool_id: str) -> Optional[str]:
        custom_paths = self._settings_data.get("custom_tool_paths", {})
        return custom_paths.get(tool_id)

    def set_custom_tool_path(self, tool_id: str, path: str) -> None:
        custom_paths = self._settings_data.setdefault("custom_tool_paths", {})
        custom_paths[tool_id] = path
        self.set_setting("custom_tool_paths", custom_paths)

    def get_tools_definition(self) -> Dict[str, Any]:
        return self._tools_data.get("tools", {})

    def get_python_dependencies_definition(self) -> Dict[str, Any]:
        return self._tools_data.get("python_dependencies", {})

    def get_compatibility_releases(self) -> Dict[str, Any]:
        return self._compat_data.get("releases", {})

    def get_compatibility_for_release(self, release_name: str) -> Dict[str, Any]:
        releases = self.get_compatibility_releases()
        return releases.get(release_name, {}).get("tools", {})

    @staticmethod
    def validate_executable_path(file_path: str) -> bool:
        """Validates that a path points to an existing executable file."""
        if not file_path:
            return False
        p = Path(file_path)
        if not p.is_file():
            return False
        # On Windows, check extension or execute access
        if os.name == "nt":
            return p.suffix.lower() in [".exe", ".cmd", ".bat", ".com"] or os.access(file_path, os.X_OK)
        return os.access(file_path, os.X_OK)
