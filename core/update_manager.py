"""Update Manager ensuring compatibility protection before performing updates."""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable
from core.logger import get_logger
from core.configuration_manager import ConfigurationManager
from core.tool_detector import ToolDetector, ToolInfo
from core.compatibility_checker import CompatibilityChecker, CompatibilityStatus
from core.installation_manager import InstallationManager
from installers.base_installer import InstallResult
from utils.version_utils import compare_versions

logger = get_logger()


class UpdateManager:
    """Checks for tool updates and applies them with compatibility safeguards."""

    def __init__(
        self,
        config_manager: Optional[ConfigurationManager] = None,
        tool_detector: Optional[ToolDetector] = None,
        compat_checker: Optional[CompatibilityChecker] = None,
        install_manager: Optional[InstallationManager] = None
    ):
        self.config_mgr = config_manager or ConfigurationManager()
        self.compat_checker = compat_checker or CompatibilityChecker(self.config_mgr)
        self.tool_detector = tool_detector or ToolDetector(self.config_mgr, self.compat_checker)
        self.install_mgr = install_manager or InstallationManager(self.config_mgr, self.tool_detector, self.compat_checker)
        self.history_file = self.config_mgr.config_dir / "update_history.json"
        self._history: List[Dict[str, Any]] = self._load_history()

    def _load_history(self) -> List[Dict[str, Any]]:
        if not self.history_file.exists():
            return []
        try:
            with open(self.history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning("Could not read update history: %s", e)
            return []

    def _save_history(self) -> None:
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(self._history, f, indent=2)
        except Exception as e:
            logger.warning("Could not save update history: %s", e)

    def get_update_history(self) -> List[Dict[str, Any]]:
        return self._history

    def check_for_updates(self, target_release: Optional[str] = None) -> Dict[str, Dict[str, Any]]:
        """Checks which installed tools have newer recommended versions available."""
        release = target_release or self.config_mgr.get_selected_esim_release()
        compat_matrix = self.config_mgr.get_compatibility_for_release(release)
        tools = self.tool_detector.detect_all(target_release=release)
        update_status = {}

        for tool_id, info in tools.items():
            if not info.is_installed or not info.installed_version:
                continue

            tool_compat = compat_matrix.get(tool_id, {})
            rec_ver = tool_compat.get("recommended_version", "")
            can_update = False
            is_downgrade = False

            if rec_ver and rec_ver != "N/A":
                try:
                    cmp = compare_versions(info.installed_version, rec_ver)
                    if cmp < 0:
                        can_update = True
                    elif cmp > 0:
                        is_downgrade = True
                except ValueError:
                    pass

            update_status[tool_id] = {
                "tool_id": tool_id,
                "name": info.name,
                "current_version": info.installed_version,
                "recommended_version": rec_ver,
                "update_available": can_update,
                "is_newer_than_recommended": is_downgrade,
                "compatibility_status": info.compatibility_status,
                "notes": info.notes
            }

        return update_status

    def update_tool(
        self,
        tool_id: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        force_override: bool = False
    ) -> InstallResult:
        """Updates an individual tool with compatibility protection."""
        tools_def = self.config_mgr.get_tools_definition()
        tool_data = tools_def.get(tool_id, {})
        current = self.tool_detector.detect_tool(tool_id, tool_data)
        prev_ver = current.installed_version

        target_release = self.config_mgr.get_selected_esim_release()
        compat_matrix = self.config_mgr.get_compatibility_for_release(target_release)
        rec_ver = compat_matrix.get(tool_id, {}).get("recommended_version", "")

        # Compatibility check
        if rec_ver:
            compat_eval = self.compat_checker.check_tool_compatibility(tool_id, rec_ver, target_release)
            if compat_eval.status == CompatibilityStatus.INCOMPATIBLE and not force_override:
                return InstallResult(
                    success=False,
                    tool_id=tool_id,
                    installed_version=prev_ver,
                    message=f"Update blocked: Target version {rec_ver} is incompatible with {target_release}.",
                    duration_seconds=0.0,
                    error="Update blocked by compatibility protection"
                )

        logger.info("Executing update for %s (Previous: %s, Target: %s)", tool_id, prev_ver, rec_ver)
        res = self.install_mgr.installer.update(tool_id, tool_data, progress_callback)

        # Verification step
        rechecked = self.tool_detector.detect_tool(tool_id, tool_data)
        new_ver = rechecked.installed_version
        res.installed_version = new_ver
        res.verified = rechecked.is_installed and (new_ver != prev_ver or prev_ver == rec_ver)

        # Record in history
        self._history.insert(0, {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "tool_id": tool_id,
            "tool_name": tool_data.get("name", tool_id),
            "previous_version": prev_ver,
            "new_version": new_ver,
            "success": res.success,
            "message": res.message,
            "rollback_instructions": f"If simulation fails, re-download verified {tool_id} version {prev_ver}."
        })
        self._save_history()

        return res

    def update_all_eligible(
        self,
        progress_callback: Optional[Callable[[int, str], None]] = None
    ) -> Dict[str, InstallResult]:
        """Updates all tools that have verified updates available."""
        updates = self.check_for_updates()
        results = {}
        eligible = [tid for tid, data in updates.items() if data["update_available"]]

        total = len(eligible)
        if total == 0:
            logger.info("No tools require updating.")
            return {}

        for idx, tid in enumerate(eligible, start=1):
            if progress_callback:
                pct = int(((idx - 1) / total) * 100)
                progress_callback(pct, f"Updating {tid} ({idx}/{total})...")
            res = self.update_tool(tid)
            results[tid] = res

        if progress_callback:
            progress_callback(100, "All updates completed.")

        return results
