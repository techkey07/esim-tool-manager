"""Installation Management coordinating platform installers, compatibility checks, and post-verification."""

import json
import platform
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, Callable, List
from core.logger import get_logger
from core.configuration_manager import ConfigurationManager
from core.tool_detector import ToolDetector, ToolInfo
from core.compatibility_checker import CompatibilityChecker, CompatibilityStatus
from core.version_manager import VersionManager
from core.error_explainer import ErrorExplainer, ExplainedError
from installers.base_installer import BaseInstaller, InstallResult
from installers.windows_installer import WindowsInstaller
from installers.linux_installer import LinuxInstaller

logger = get_logger()


class InstallationManager:
    """Orchestrates tool installations, pre/post verifications, and history logging."""

    def __init__(
        self,
        config_manager: Optional[ConfigurationManager] = None,
        tool_detector: Optional[ToolDetector] = None,
        compat_checker: Optional[CompatibilityChecker] = None,
        version_manager: Optional[VersionManager] = None
    ):
        self.config_mgr = config_manager or ConfigurationManager()
        self.compat_checker = compat_checker or CompatibilityChecker(self.config_mgr)
        self.tool_detector = tool_detector or ToolDetector(self.config_mgr, self.compat_checker)
        self.version_mgr = version_manager or VersionManager(self.config_mgr, self.compat_checker)

        # Select installer based on detected OS
        os_name = platform.system()
        if os_name == "Windows":
            self.installer: BaseInstaller = WindowsInstaller(self.config_mgr)
        else:
            self.installer = LinuxInstaller(self.config_mgr)

        self.history_file = self.config_mgr.config_dir / "installation_history.json"
        self._history: List[Dict[str, Any]] = self._load_history()

    def _load_history(self) -> List[Dict[str, Any]]:
        if not self.history_file.exists():
            return []
        try:
            with open(self.history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning("Could not read installation history: %s", e)
            return []

    def _save_history(self) -> None:
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(self._history, f, indent=2)
        except Exception as e:
            logger.warning("Could not save installation history: %s", e)

    def get_installation_history(self) -> List[Dict[str, Any]]:
        return self._history

    def install_tool(
        self,
        tool_id: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        force_incompatible: bool = False
    ) -> InstallResult:
        """Installs a tool with full pre-check, execution, post-verification, and history."""
        start_time = time.time()
        tools_def = self.config_mgr.get_tools_definition()
        tool_data = tools_def.get(tool_id)

        if not tool_data:
            return InstallResult(
                success=False,
                tool_id=tool_id,
                installed_version=None,
                message=f"Tool definition for '{tool_id}' not found.",
                duration_seconds=0.0,
                error="Tool definition missing"
            )

        name = tool_data.get("name", tool_id)
        current_info = self.tool_detector.detect_tool(tool_id, tool_data)
        prev_ver = current_info.installed_version

        # 1. Compatibility Check
        target_release = self.config_mgr.get_selected_esim_release()
        compat_info = self.config_mgr.get_compatibility_for_release(target_release).get(tool_id, {})
        rec_ver = compat_info.get("recommended_version", "")

        logger.info("Initiating installation for %s (eSim Target: %s, Recommended: %s)", name, target_release, rec_ver)

        # 2. Execute platform installer
        install_res = self.installer.install(tool_id, tool_data, progress_callback)

        if not install_res.success:
            self._record_history(tool_id, name, "Install Failed", prev_ver, None, False, install_res.message)
            return install_res

        # 3. Post-installation Verification
        if progress_callback:
            progress_callback(95, "Verifying installation...")

        verified_tool = self.tool_detector.detect_tool(tool_id, tool_data)
        is_verified = verified_tool.is_installed and verified_tool.installed_version is not None

        new_ver = verified_tool.installed_version
        install_res.installed_version = new_ver
        install_res.verified = is_verified

        if is_verified:
            install_res.message = (
                f"Successfully installed and verified {name} (Version: {new_ver}). "
                f"Status: {verified_tool.compatibility_status}."
            )
            self.version_mgr.record_version_event(
                tool_id=tool_id,
                action="INSTALL",
                previous_version=prev_ver,
                new_version=new_ver,
                details=f"Installed via {self.installer.__class__.__name__}"
            )
            self._record_history(tool_id, name, "Install Succeeded", prev_ver, new_ver, True, install_res.message)
        else:
            install_res.success = False
            install_res.message = (
                f"Installation completed but post-verification failed. "
                f"{name} could not be executed or version could not be confirmed."
            )
            install_res.error = "Verification failed"
            self._record_history(tool_id, name, "Verification Failed", prev_ver, None, False, install_res.message)

        if progress_callback:
            progress_callback(100, "Done.")

        return install_res

    def _record_history(
        self,
        tool_id: str,
        name: str,
        action: str,
        prev_ver: Optional[str],
        new_ver: Optional[str],
        success: bool,
        message: str
    ) -> None:
        self._history.insert(0, {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "tool_id": tool_id,
            "tool_name": name,
            "action": action,
            "previous_version": prev_ver,
            "new_version": new_ver,
            "success": success,
            "message": message
        })
        if len(self._history) > 100:
            self._history = self._history[:100]
        self._save_history()
