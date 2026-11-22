"""External EDA tool detection, version extraction, and path resolution."""

import os
import platform
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, Optional, List
from core.logger import get_logger
from core.configuration_manager import ConfigurationManager
from core.compatibility_checker import CompatibilityChecker
from utils.command_runner import run_command
from utils.version_utils import extract_version_with_regex, clean_version_string

logger = get_logger()


@dataclass
class ToolInfo:
    """Represents the detection status and attributes of an external EDA tool."""
    tool_id: str
    name: str
    category: str
    description: str
    is_installed: bool
    installed_version: Optional[str]
    executable_path: Optional[str]
    is_in_path: bool
    status: str                         # 'Installed', 'Missing', 'Misconfigured', 'Error'
    recommended_version: str = "N/A"
    compatibility_status: str = "Unknown"
    notes: str = ""
    error_message: Optional[str] = None
    is_required: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tool_id": self.tool_id,
            "name": self.name,
            "category": self.category,
            "description": self.description,
            "is_installed": self.is_installed,
            "installed_version": self.installed_version,
            "path": self.executable_path,
            "is_in_path": self.is_in_path,
            "status": self.status,
            "recommended_version": self.recommended_version,
            "compatibility_status": self.compatibility_status,
            "notes": self.notes,
            "error_message": self.error_message,
            "is_required": self.is_required
        }


class ToolDetector:
    """Scans system environment to detect external tools required by eSim."""

    def __init__(
        self,
        config_manager: Optional[ConfigurationManager] = None,
        compat_checker: Optional[CompatibilityChecker] = None
    ):
        self.config_mgr = config_manager or ConfigurationManager()
        self.compat_checker = compat_checker or CompatibilityChecker(self.config_mgr)

    def detect_all(self, target_release: Optional[str] = None) -> Dict[str, ToolInfo]:
        """Detects all configured tools."""
        tools_def = self.config_mgr.get_tools_definition()
        results: Dict[str, ToolInfo] = {}

        for tool_id, tool_data in tools_def.items():
            results[tool_id] = self.detect_tool(tool_id, tool_data, target_release)

        return results

    def detect_tool(
        self,
        tool_id: str,
        tool_data: Optional[Dict[str, Any]] = None,
        target_release: Optional[str] = None
    ) -> ToolInfo:
        """Detects a specific tool by ID."""
        if tool_data is None:
            tools_def = self.config_mgr.get_tools_definition()
            tool_data = tools_def.get(tool_id, {})

        name = tool_data.get("name", tool_id)
        category = tool_data.get("category", "External Tool")
        description = tool_data.get("description", "")
        is_required = tool_data.get("required", True)

        os_name = "windows" if platform.system() == "Windows" else "linux"
        exe_names = tool_data.get("executable_name", {})
        if isinstance(exe_names, dict):
            exe_target = exe_names.get(os_name, tool_id)
        else:
            exe_target = str(exe_names)

        # 1. Check user custom configured path
        custom_path = self.config_mgr.get_custom_tool_path(tool_id)
        resolved_path: Optional[str] = None
        is_in_path = False

        if custom_path and os.path.isfile(custom_path):
            resolved_path = custom_path
            is_in_path = shutil.which(exe_target) == custom_path
        else:
            # 2. Check system PATH
            found_in_path = shutil.which(exe_target)
            if found_in_path:
                resolved_path = found_in_path
                is_in_path = True
            else:
                # 3. Search standard fallback paths
                resolved_path = self._search_standard_paths(tool_data, os_name)
                is_in_path = False

        # If executable is not located
        if not resolved_path or not os.path.isfile(resolved_path):
            compat_res = self.compat_checker.check_tool_compatibility(tool_id, None, target_release)
            return ToolInfo(
                tool_id=tool_id,
                name=name,
                category=category,
                description=description,
                is_installed=False,
                installed_version=None,
                executable_path=None,
                is_in_path=False,
                status="Missing",
                recommended_version=compat_res.recommended_version,
                compatibility_status=compat_res.status.value,
                notes=compat_res.notes,
                is_required=is_required
            )

        # 4. Probe executable for version
        version_str, err_msg = self._probe_version(resolved_path, tool_data)

        # Status determination
        if not is_in_path and not custom_path:
            status = "Misconfigured"
        elif version_str:
            status = "Installed"
        else:
            status = "Error"

        # Compatibility check
        compat_res = self.compat_checker.check_tool_compatibility(tool_id, version_str, target_release)

        return ToolInfo(
            tool_id=tool_id,
            name=name,
            category=category,
            description=description,
            is_installed=bool(resolved_path),
            installed_version=version_str,
            executable_path=resolved_path,
            is_in_path=is_in_path,
            status=status,
            recommended_version=compat_res.recommended_version,
            compatibility_status=compat_res.status.value,
            notes=compat_res.notes,
            error_message=err_msg,
            is_required=is_required
        )

    def _search_standard_paths(self, tool_data: Dict[str, Any], os_name: str) -> Optional[str]:
        """Searches platform-specific well-known directories for the executable."""
        key = "windows_search_paths" if os_name == "windows" else "linux_search_paths"
        search_paths: List[str] = tool_data.get(key, [])

        for candidate in search_paths:
            # Handle wildcards if any (e.g. OpenModelica*)
            if "*" in candidate:
                parent = Path(candidate).parent
                pattern = Path(candidate).name
                if parent.exists():
                    matches = list(parent.glob(pattern))
                    if matches:
                        return str(matches[0])
            elif os.path.isfile(candidate):
                return candidate

        return None

    def _probe_version(self, exe_path: str, tool_data: Dict[str, Any]) -> tuple:
        """Executes the tool version command safely and parses version output."""
        version_cmd_args = tool_data.get("version_command", ["--version"])
        cmd = [exe_path] + version_cmd_args
        regex_pat = tool_data.get("version_regex", r'([0-9]+(?:\.[0-9]+)+)')

        result = run_command(cmd, timeout=10)
        output = (result.stdout + "\n" + result.stderr).strip()

        if not output and not result.success:
            logger.warning("Version command failed for %s: %s", exe_path, result.error or result.stderr)
            return None, result.error or "Failed to run version command"

        ver = extract_version_with_regex(output, regex_pat)
        if not ver:
            # Fallback cleanup
            ver = clean_version_string(output.splitlines()[0] if output else "")

        return ver, None
