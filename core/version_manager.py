"""Version Manager for semantic comparison, history tracking, and update qualification."""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List
from core.logger import get_logger
from core.configuration_manager import ConfigurationManager
from core.compatibility_checker import CompatibilityChecker, CompatibilityStatus
from utils.version_utils import parse_version, compare_versions, clean_version_string

logger = get_logger()


class VersionManager:
    """Manages version comparison, outdated checks, and version history."""

    def __init__(
        self,
        config_manager: Optional[ConfigurationManager] = None,
        compat_checker: Optional[CompatibilityChecker] = None
    ):
        self.config_mgr = config_manager or ConfigurationManager()
        self.compat_checker = compat_checker or CompatibilityChecker(self.config_mgr)
        self.history_file = self.config_mgr.config_dir / "version_history.json"
        self._history_data: List[Dict[str, Any]] = self._load_history()

    def _load_history(self) -> List[Dict[str, Any]]:
        """Loads version audit history from disk."""
        if not self.history_file.exists():
            return []
        try:
            with open(self.history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning("Could not read version history: %s", e)
            return []

    def _save_history(self) -> None:
        """Saves version history safely."""
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(self._history_data, f, indent=2)
        except Exception as e:
            logger.warning("Could not save version history: %s", e)

    def record_version_event(
        self,
        tool_id: str,
        action: str,
        previous_version: Optional[str],
        new_version: Optional[str],
        details: str = ""
    ) -> None:
        """Appends a new version change or audit event to history."""
        event = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "tool_id": tool_id,
            "action": action,
            "previous_version": previous_version,
            "new_version": new_version,
            "details": details
        }
        self._history_data.insert(0, event)
        # Keep maximum 200 events
        if len(self._history_data) > 200:
            self._history_data = self._history_data[:200]
        self._save_history()

    def get_version_history(self, tool_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Returns version history, optionally filtered by tool."""
        if not tool_id:
            return self._history_data
        return [e for e in self._history_data if e.get("tool_id") == tool_id]

    def is_outdated(self, installed_ver: str, target_ver: str) -> bool:
        """Semantically checks if installed_ver is strictly less than target_ver.
        Never compares strings alphabetically!
        """
        try:
            return compare_versions(installed_ver, target_ver) < 0
        except ValueError:
            logger.warning("Failed semantic comparison between '%s' and '%s'", installed_ver, target_ver)
            return False

    def is_newer_than(self, ver_a: str, ver_b: str) -> bool:
        """Returns True if ver_a > ver_b semantically."""
        try:
            return compare_versions(ver_a, ver_b) > 0
        except ValueError:
            return False

    def evaluate_tool_version(
        self,
        tool_id: str,
        installed_ver: Optional[str],
        target_release: Optional[str] = None
    ) -> Dict[str, Any]:
        """Provides a comprehensive version assessment of a tool against the eSim release."""
        compat_result = self.compat_checker.check_tool_compatibility(tool_id, installed_ver, target_release)
        is_old = False
        is_newer = False

        if installed_ver and compat_result.recommended_version not in ["N/A", ""]:
            try:
                cmp = compare_versions(installed_ver, compat_result.recommended_version)
                is_old = cmp < 0
                is_newer = cmp > 0
            except ValueError:
                pass

        return {
            "tool_id": tool_id,
            "installed_version": installed_ver,
            "recommended_version": compat_result.recommended_version,
            "minimum_version": compat_result.minimum_version,
            "maximum_version": compat_result.maximum_version,
            "is_outdated": is_old,
            "is_newer_than_recommended": is_newer,
            "compatibility_status": compat_result.status.value,
            "message": compat_result.message,
            "can_proceed": compat_result.can_proceed,
            "notes": compat_result.notes
        }
